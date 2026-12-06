"""Baseline metrics of the harness, read from Claude Code transcripts (stdlib only, Python 3.10+).

Usage: python3 scripts/harness_metrics.py [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--tz NAME]
       [--projects-dir DIR] [--json] [--xerj --tools-dir DIR]
--since and --until are inclusive. A record is in range by the date of its `timestamp` in the time zone
--tz (an IANA name; default: the machine's local zone). A bad date or since > until exits with code 2.
Without a date filter every record counts, also one without a timestamp. A scout run is in range when
its first record that has a timestamp is, and then all its tool calls count (a run that crosses midnight lands on its start
day); the main-session metrics use the timestamp of each record, so the records of one turn can fall
on both sides of a boundary.

Files (Claude Code 2.1.x, read from real transcripts):
- Main session: <projects-dir>/<project>/<session>.jsonl, one JSON object per line. Some lines are blank
  or not JSON: skip them.
- Subagent: <projects-dir>/<project>/<session>/subagents/agent-<id>.jsonl, with a sibling
  agent-<id>.meta.json that holds "agentType" (for example "scout"). A file with the same agent id in
  two sessions counts once.

Records and fields used:
- type "user": uuid, parentUuid, promptId, timestamp, isSidechain, isMeta, isCompactSummary,
  message.content. content is a string (a typed prompt, a task notification, a command caveat) or a list
  of blocks (tool_result blocks have tool_use_id and content; text blocks have text). A resumed session
  copies old records into a new file, so dedupe user records by uuid over all files.
- type "api-request-blob": a copy of a user message for the API. Never count it.
- type "assistant": message.content is a list of blocks. A tool_use block has id, name, input
  (Bash: input.command; Skill: input.skill; Agent or Task: input.subagent_type, input.prompt).
- type "attachment": uuid, parentUuid, attachment.type. The UserPromptSubmit hook context is an attachment
  with attachment.type "hook_additional_context", attachment.hookEvent "UserPromptSubmit" and
  attachment.content (a list of strings). A task notification can also arrive as an attachment with
  attachment.type "queued_command" and attachment.prompt.
- isSidechain true in a main file: a subagent turn. Skip it for every main-session metric.

Metrics (all main-session, deduped by uuid or tool_use id):
1. typed_prompts: user records that are not isMeta and not isCompactSummary and whose content is
   - a string that does not start with "<", or starts with "<pasted_content", or
   - a non-empty list of text blocks only (a tool_result or image block makes it no prompt),
   and the text does not start with "[Request interrupted".
   Command caveats and command outputs (start with "<local-command", "<command-") and task
   notifications are not typed prompts.
2. notification_turns: notifications that start with "<task-notification>", as a user record or as a
   queued_command attachment, once per exact notification text (task ids repeat, so not the id).
3. prompt_improver_injections: UserPromptSubmit hook contexts that contain "PROMPT EVALUATION", counted
   once per turn. The hook also fires after tool results, so the turn is found by walking the parentUuid
   chain up to the first user record that is a real prompt (not a tool_result, not isMeta, not a
   compact summary) or the first queued_command notification attachment. The key of a turn is its
   uuid; a notification, as user record or attachment, is keyed by its exact text. A hook with no
   such turn counts once per hook record and is also counted in hook_records_without_turn. The kind comes from the hook text
   `Original user request: "...`: starting with <task-notification> is a notification turn, else a
   typed prompt; without that text the turn decides.
4. improver_skill_runs: tool_use blocks named Skill whose input.skill contains "prompt-improver".
5. scout_runs: subagent files with agentType "scout". Per run:
   - index search: a command whose first word (after wrappers) is xerj, with search or def as its first
     argument that is not a flag or the value of --prefix, --host, --url, --port or --index, or is xs with a
     query (`xs [-d] [-k N] "q"`, not `xs --prefix`). The path of xerj or xs may be absolute.
   - search grep: a command that is grep, rg, ugrep or find, or `git grep`, and is not the right side of
     a pipe (`|` or `|&`), plus every Grep or Glob tool call.
   - graphify: `graphify query|path|explain`.
   - GRAPH_REPORT.md read: a Read of a path with GRAPH_REPORT.md, or a Bash command that names it.
   Bash parsing: heredoc bodies are dropped; quotes keep a multi-line string in one word; commands split
   on ; && || & | |& newline and ( ); $(...), backticks and `bash|sh|zsh -c '...'` are parsed as
   commands of their own (also `bash -lc`); leading VAR=x, shell keywords (do, then, else, elif, if,
   while, until, !, {, }), time, timeout N, nice, env, command, sudo, nohup, exec and xargs are stripped (a command after xargs is a search, also on the right of a pipe).
6. scout_messages: Agent or Task tool_use with subagent_type "scout": total, share whose prompt names a
   prefix (`--prefix`, or the word prefix followed by a code-quoted word), share whose prompt asks for
   grep: the word grep, rg or ugrep anywhere (also a forbidding mention), or `find` as a command (a
   path, a dash option or backticks after it; the plain verb "find" does not count).
7. implementer_launch_failures: tool_result blocks with the text "Failed to resolve base branch" that
   have is_error true and answer an Agent or Task tool_use with subagent_type implementer (by
   tool_use_id), once per tool_use_id.
8. stale indexes (--xerj, --tools-dir): `xerj status --prefix P` for each prefix named in
   <tools-dir>/*/CLAUDE.md and CLAUDE.local.md; reports the `verdict:` line. Skipped without xerj.
"""

import argparse
import datetime as dt
import json
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

NOTIFICATION = "<task-notification>"
GREP_WORDS = {"grep", "rg", "ugrep", "find"}
SHELLS = {"bash", "sh", "zsh"}
XERJ_VALUE_FLAGS = ("--prefix", "--host", "--url", "--port", "--index")
# wrapper -> options that take a value
WRAPPERS = {"time": (), "command": (), "nohup": (), "exec": (), "env": ("-u",), "sudo": ("-u", "-g"),
            "nice": ("-n",), "timeout": ("-s", "-k"), "xargs": ("-I", "-n", "-P", "-L", "-d", "-E", "-s")}
PREFIX_NAMED = re.compile(r"--prefix|\bprefix\b[^`\n]{0,30}`[\w.-]+`", re.I)
ORIGINAL_REQUEST = re.compile(r'Original user request: "(<task-notification>)?')
ASKS_GREP = re.compile(r"\b(grep|rg|ugrep)\b|`find\b|\bfind\s+(?:[./~]|-\w|[\w.-]+/)", re.I)
HEREDOC = re.compile(r"<<-?\s*(?:(['\"])([^'\"]+)\1|([A-Za-z_][\w.-]*))")
ARITHMETIC = re.compile(r"\$\(\([^)]*\)\)")
KEYWORDS = {"do", "then", "else", "elif", "if", "while", "until", "!", "{", "}"}
SHELL_C = re.compile(r"^-[a-z]*c[a-z]*$")
DURATION = re.compile(r"^\d+(\.\d+)?[smhd]?$")
PREFIX_DECL = re.compile(r"XERJ prefix:\s*`([\w.-]+)`|index prefix is\s*`([\w.-]+)`", re.I)
FAIL_TEXT = "Failed to resolve base branch"
COUNTERS = ("typed_prompts", "notification_turns", "prompt_improver_injections",
            "injections_on_notification_turns", "injections_on_typed_prompts", "hook_records_without_turn",
            "improver_skill_runs", "scout_messages", "scout_messages_with_prefix",
            "scout_messages_asking_grep", "implementer_launch_failures")


def read_jsonl(path):
    for line in path.read_text(errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            yield rec


def local_date(ts, tz):
    """Date (ISO text) of an ISO timestamp in the zone tz (None: the machine's local zone)."""
    try:
        when = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return ts[:10]  # not parseable: fall back to its own date text
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return when.astimezone(tz).date().isoformat()


def in_range(rec, since, until, tz=None):
    if since is None and until is None:
        return True
    ts = rec.get("timestamp")
    if not isinstance(ts, str) or not ts:
        return False
    day = local_date(ts, tz)
    return (since is None or day >= since) and (until is None or day <= until)


def tool_uses(rec):
    content = rec.get("message", {}).get("content") if rec.get("type") == "assistant" else None
    return [b for b in content or [] if isinstance(b, dict) and b.get("type") == "tool_use"]


# ---- Bash command parsing -------------------------------------------------------------------

def strip_heredocs(cmd):
    lines, out, ends = ARITHMETIC.sub("$ARITH", cmd).split("\n"), [], []
    for line in lines:
        if ends:
            if line.strip() == ends[0]:
                ends.pop(0)
            continue
        out.append(line)
        ends = [m.group(2) or m.group(3) for m in HEREDOC.finditer(line) if not line[:m.start()].endswith("<")]
    return "\n".join(out)


def find_close(text, i, closer):
    """Index of the closer for a $( at i-1 (balanced parens) or a backtick; len(text) when open."""
    if closer == "`":
        j = text.find("`", i)
        return len(text) if j < 0 else j
    depth = 1
    while i < len(text):
        depth += (text[i] == "(") - (text[i] == ")")
        if depth == 0:
            return i
        i += 1
    return i


class Parser:
    """Split a shell command into simple commands: a list of (is_pipe_filter, words)."""

    def __init__(self, text):
        self.text, self.out = strip_heredocs(text), []
        self.words, self.cur, self.filter = [], None, False

    def end_word(self):
        if self.cur is not None:
            self.words.append(self.cur)
        self.cur = None

    def end_command(self, pipe=False):
        self.end_word()
        if self.words:
            self.out.append((self.filter, self.words))
        self.words, self.filter = [], pipe  # the next command is a filter after a pipe

    def sub(self, i, closer):
        """Parse a substitution that starts at i; return the index after it."""
        end = find_close(self.text, i, closer)
        self.out.extend(parse(self.text[i:end]))
        self.cur = (self.cur or "") + "$()"
        return end + 1

    def quoted(self, i, quote):
        """Read a quoted string from i (after the opening quote); return the index after it."""
        text = self.text
        while i < len(text) and text[i] != quote:
            if quote == '"' and text[i] == "\\":
                i += 1
                self.cur += text[i:i + 1]
            elif quote == '"' and text.startswith("$(", i):
                i = self.sub(i + 2, ")") - 1
            elif quote == '"' and text[i] == "`":
                i = self.sub(i + 1, "`") - 1
            else:
                self.cur += text[i]
            i += 1
        return i + 1

    def run(self):
        i = 0
        while i < len(self.text):
            i = self.step(i)
        self.end_command()
        return self.out

    def step(self, i):
        """Read the token at i; return the index of the next one."""
        c = self.text[i]
        if c in "'\"":
            self.cur = self.cur or ""
            return self.quoted(i + 1, c)
        for read in (self.expansion, self.escape):
            nxt = read(i)
            if nxt is not None:
                return nxt
        return self.operator(i)

    def expansion(self, i):
        """Read $((...)), $(...) or a backtick substitution at i; None when there is none."""
        text = self.text
        if text.startswith("$((", i):  # arithmetic, not a command
            end = text.find("))", i)
            self.cur = (self.cur or "") + "$ARITH"
            return len(text) if end < 0 else end + 2
        if text.startswith("$(", i):
            return self.sub(i + 2, ")")
        if text[i] == "`":
            return self.sub(i + 1, "`")
        return None

    def escape(self, i):
        """Read a backslash escape or a comment at i; None when there is none."""
        text = self.text
        if text[i] == "\\" and i + 1 < len(text):
            if text[i + 1] != "\n":  # a backslash before a newline is a line continuation
                self.cur = (self.cur or "") + text[i + 1]
            return i + 2
        if text[i] == "#" and self.cur is None:
            end = text.find("\n", i)
            return len(text) if end < 0 else end
        return None

    def is_redirect_amp(self, i):
        """An & in 2>&1, >&, <& or &>: a redirect, not a separator."""
        text = self.text
        return text[i] == "&" and (text[i - 1:i] in "<>" and i > 0 or text[i + 1:i + 2] == ">")

    def operator(self, i):
        """Read a separator, a redirect or a plain character at i; return the next index."""
        text = self.text
        c, two = text[i], text[i:i + 2]
        if self.is_redirect_amp(i):
            self.cur = (self.cur or "") + c
        elif c in " \t":
            self.end_word()
        elif two in ("||", "&&", "|&"):
            self.end_command(pipe=two == "|&")
            i += 1
        elif c in ";\n&()":
            self.end_command()
        elif c == "|":
            self.end_command(pipe=True)
        else:
            self.cur = (self.cur or "") + c
        return i + 1


def parse(text):
    return Parser(text).run()


def skip_options(words, takes):
    """Drop leading options; an option in takes also drops its value."""
    while words and words[0].startswith("-"):
        words = words[2:] if words[0] in takes else words[1:]
    return words


def strip_wrappers(words, is_filter):
    """Drop leading VAR=x and wrapper commands. Returns (words, is_filter); xargs makes a search."""
    while words:
        name = Path(words[0]).name
        if re.match(r"^\w+=", words[0]) or words[0] in KEYWORDS:
            words = words[1:]
        elif name in WRAPPERS:
            words = skip_options(words[1:], WRAPPERS[name])
            if name == "timeout" and words and DURATION.match(words[0]):
                words = words[1:]
            is_filter = is_filter and name != "xargs"
        else:
            break
    return words, is_filter


def first_arg(words, value_flags=()):
    """First argument that is not a flag and not the value of a flag in value_flags."""
    skip = False
    for w in words[1:]:
        if skip:
            skip = False
        elif w.startswith("-"):
            skip = w in value_flags
        else:
            return w
    return None


def is_index_search(name, words):
    """`xerj search|def`, or `xs [-d] [-k N] <query>` (not `xs --prefix`)."""
    if name == "xs":
        return "--prefix" not in words and first_arg(words, ("-k",)) is not None
    return name == "xerj" and first_arg(words, XERJ_VALUE_FLAGS) in ("search", "def")


def shell_c_flag(words):
    """Index of the first `-c` style flag that has a script after it, else None."""
    return next((i for i, w in enumerate(words[1:-1], 1) if SHELL_C.match(w)), None)


def is_git_grep(words):
    """`git [-C dir] [-c k=v] [--opt] grep`."""
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in ("-C", "-c") else 1
    return words[i:i + 1] == ["grep"]


def command_facts(words, is_filter, facts):
    words, is_filter = strip_wrappers(words, is_filter)
    if not words:
        return
    name = Path(words[0]).name
    flag = shell_c_flag(words)
    if name in SHELLS and flag:
        for f, w in parse(words[flag + 1]):
            command_facts(w, f, facts)
    else:
        plain_command_facts(name, words, is_filter, facts)


def plain_command_facts(name, words, is_filter, facts):
    if name == "git":
        facts["greps"] += not is_filter and is_git_grep(words)
    elif name in GREP_WORDS:
        facts["greps"] += not is_filter
    elif is_index_search(name, words):
        facts["index_search"] = True
    elif name == "graphify" and first_arg(words) in ("query", "path", "explain"):
        facts["graphify"] = True


def bash_facts(cmd):
    """Facts of one Bash command: search greps, index search, graphify, GRAPH_REPORT.md."""
    facts = {"greps": 0, "index_search": False, "graphify": False, "graph_report": "GRAPH_REPORT.md" in cmd}
    for is_filter, words in parse(cmd):
        command_facts(words, is_filter, facts)
    return facts


# ---- scouts ---------------------------------------------------------------------------------

def add_tool_use(run, block):
    """Add the facts of one tool_use block of a scout transcript to run."""
    inp = block.get("input") or {}
    if block.get("name") == "Bash":
        f = bash_facts(str(inp.get("command", "")))
        run["greps"] += f.pop("greps")
        for key, value in f.items():
            run[key] = run[key] or value
    elif block.get("name") in ("Grep", "Glob"):
        run["greps"] += 1
    elif block.get("name") == "Read" and "GRAPH_REPORT.md" in str(inp.get("file_path", "")):
        run["graph_report"] = True


def scout_run(path, window):
    """Facts of one subagent transcript, or None when its first record is out of range."""
    recs = list(read_jsonl(path))
    start = next((r for r in recs if r.get("timestamp")), recs[0]) if recs else None
    if start is None or not in_range(start, *window):
        return None
    run = {"greps": 0, "index_search": False, "graphify": False, "graph_report": False}
    for rec in recs:
        for block in tool_uses(rec):
            add_tool_use(run, block)
    return run


def is_scout(meta_path):
    try:
        return json.loads(meta_path.read_text()).get("agentType") == "scout"
    except (OSError, ValueError):
        return False


def share(n, total):
    return {"n": n, "pct": round(100 * n / total, 1) if total else 0.0}


def summarize_scouts(runs):
    greps = [r["greps"] for r in runs]
    return {
        "runs": len(runs),
        "runs_with_index_search": share(sum(r["index_search"] for r in runs), len(runs)),
        "greps_mean": round(statistics.mean(greps), 2) if greps else 0.0,
        "greps_median": statistics.median(greps) if greps else 0.0,
        "runs_with_graphify": sum(r["graphify"] for r in runs),
        "runs_reading_graph_report": sum(r["graph_report"] for r in runs),
    }


def scout_runs(projects_dir, window):
    runs, seen = [], set()
    for p in sorted(projects_dir.glob("*/*/subagents/agent-*.jsonl")):
        if p.stem in seen or not is_scout(p.with_suffix(".meta.json")):
            continue
        seen.add(p.stem)
        run = scout_run(p, window)
        if run:
            runs.append(run)
    return summarize_scouts(runs)


# ---- main session ---------------------------------------------------------------------------

def prompt_text(rec):
    """Text of a user record that can be a prompt, else None (meta, summary, tool result, image)."""
    if rec.get("isMeta") or rec.get("isCompactSummary"):
        return None
    content = rec.get("message", {}).get("content")
    blocks = content if isinstance(content, list) else []
    if isinstance(content, str):
        text = content
    elif blocks and all(isinstance(b, dict) and b.get("type") == "text" for b in blocks):
        text = "\n".join(str(b.get("text", "")) for b in blocks)
    else:
        return None
    return None if text.lstrip().startswith("[Request interrupted") else text


def queued_notification(rec):
    """Text of a queued_command notification attachment, else None."""
    att = rec.get("attachment") if rec.get("type") == "attachment" else None
    prompt = str((att or {}).get("prompt", "")).strip() if (att or {}).get("type") == "queued_command" else ""
    return prompt if prompt.startswith(NOTIFICATION) else None


def turn_kind(rec):
    if queued_notification(rec):
        return "notification"
    text = prompt_text(rec)
    if text is None:
        return "other"
    s = text.lstrip()
    if s.startswith(NOTIFICATION):
        return "notification"
    return "typed" if not s.startswith("<") or s.startswith("<pasted_content") else "other"


def hook_turn(att, by_uuid):
    """The record that began the turn of an attachment (a prompt or a queued notification), or None."""
    cur, hops = att, 0
    while hops < 100000:
        cur = by_uuid.get(cur.get("parentUuid"))
        if cur is None:
            return None
        if queued_notification(cur) or (cur.get("type") == "user" and prompt_text(cur) is not None):
            return cur
        hops += 1
    return None


def turn_key(turn):
    """A notification is keyed by its exact text, whether a user record or a queued attachment."""
    if turn_kind(turn) == "notification":
        return ("n", queued_notification(turn) or prompt_text(turn).strip())
    return ("u", turn.get("uuid"))


def collect(projects_dir, since=None, until=None, tz=None):
    projects_dir = Path(projects_dir)
    window = (since, until, tz)
    st = {"users": set(), "hooks": set(), "tools": set(), "fails": set(), "notes": set()}
    m = dict.fromkeys(COUNTERS, 0)
    for path in sorted(projects_dir.glob("*/*.jsonl")):
        recs = [r for r in read_jsonl(path) if r.get("type") in ("user", "assistant", "attachment")]
        by_uuid = {r["uuid"]: r for r in recs if r.get("uuid")}
        agent_ids = {b.get("id"): (b.get("input") or {}).get("subagent_type")
                     for r in recs for b in tool_uses(r) if b.get("name") in ("Agent", "Task")}
        for rec in recs:
            if not rec.get("isSidechain") and in_range(rec, *window):
                count_record(rec, by_uuid, agent_ids, m, st)
    m["scout_runs"] = scout_runs(projects_dir, window)
    total = m["scout_messages"]
    m["scout_messages_with_prefix"] = share(m["scout_messages_with_prefix"], total)
    m["scout_messages_asking_grep"] = share(m["scout_messages_asking_grep"], total)
    return m


def count_record(rec, by_uuid, agent_ids, m, st):
    kind = rec["type"]
    if kind == "user":
        count_user(rec, agent_ids, m, st)
    elif kind == "attachment":
        count_attachment(rec, by_uuid, m, st)
    else:
        for block in tool_uses(rec):
            if block.get("id") not in st["tools"]:
                st["tools"].add(block.get("id"))
                count_tool_use(block, m)


def count_user(rec, agent_ids, m, st):
    if rec.get("uuid") in st["users"]:
        return
    st["users"].add(rec.get("uuid"))
    kind = turn_kind(rec)
    if kind == "typed":
        m["typed_prompts"] += 1
    elif kind == "notification":
        count_notification(prompt_text(rec).strip(), m, st)
    content = rec.get("message", {}).get("content")
    for block in content if isinstance(content, list) else []:
        tid = block.get("tool_use_id") if isinstance(block, dict) else None
        if (agent_ids.get(tid) == "implementer" and tid not in st["fails"] and block.get("is_error") is True
                and block.get("type") == "tool_result" and FAIL_TEXT in json.dumps(block.get("content"))):
            st["fails"].add(tid)
            m["implementer_launch_failures"] += 1


def count_notification(text, m, st):
    if text not in st["notes"]:
        st["notes"].add(text)
        m["notification_turns"] += 1


def injection_kind(text, turn):
    """notification or typed from the `Original user request` text, else from the turn."""
    original = ORIGINAL_REQUEST.search(text)
    if original:
        return "notification" if original.group(1) else "typed"
    return turn_kind(turn) if turn else "other"


def is_prompt_hook(att, text):
    return (att.get("type") == "hook_additional_context" and att.get("hookEvent") == "UserPromptSubmit"
            and "PROMPT EVALUATION" in text)


def count_attachment(rec, by_uuid, m, st):
    att = rec.get("attachment") or {}
    if att.get("type") == "queued_command":
        if queued_notification(rec):
            count_notification(queued_notification(rec), m, st)
        return
    text = "\n".join(str(x) for x in att.get("content") or [])
    if not is_prompt_hook(att, text):
        return
    turn = hook_turn(rec, by_uuid)
    key = turn_key(turn) if turn else ("h", rec.get("uuid"))
    m["hook_records_without_turn"] += turn is None
    if key in st["hooks"]:
        return
    st["hooks"].add(key)
    kind = injection_kind(text, turn)
    m["prompt_improver_injections"] += 1
    if kind == "notification":
        m["injections_on_notification_turns"] += 1
    elif kind == "typed":
        m["injections_on_typed_prompts"] += 1


def count_tool_use(block, m):
    inp = block.get("input") or {}
    name = block.get("name")
    if name == "Skill" and "prompt-improver" in str(inp.get("skill", "")):
        m["improver_skill_runs"] += 1
    elif name in ("Agent", "Task") and inp.get("subagent_type") == "scout":
        prompt = str(inp.get("prompt", ""))
        m["scout_messages"] += 1
        m["scout_messages_with_prefix"] += bool(PREFIX_NAMED.search(prompt))
        m["scout_messages_asking_grep"] += bool(ASKS_GREP.search(prompt))


# ---- index status and output ----------------------------------------------------------------

def stale_indexes(tools_dir):
    """Map prefix to the `verdict:` of `xerj status`. Empty when xerj is missing."""
    if not shutil.which("xerj"):
        return {}
    prefixes = set()
    for name in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"):  # as md_budget.py
        for f in Path(tools_dir).glob("*/" + name):
            prefixes.update(a or b for a, b in PREFIX_DECL.findall(f.read_text(errors="replace")))
    out = {}
    for p in sorted(prefixes):
        try:
            r = subprocess.run(["xerj", "status", "--prefix", p], capture_output=True, text=True, timeout=60)
            verdict = re.search(r"^verdict:\s*(.+)$", r.stdout, re.M)
            out[p] = verdict.group(1).strip() if verdict else "exit %d" % r.returncode
        except (OSError, subprocess.TimeoutExpired):
            out[p] = "error"
    return out


def fmt(v):
    return "%d (%.1f%%)" % (v["n"], v["pct"]) if isinstance(v, dict) else str(v)


def render(m):
    rows = []
    for key, value in m.items():
        if isinstance(value, dict) and "n" not in value:
            rows += [("%s.%s" % (key, k), v) for k, v in value.items()]
        else:
            rows.append((key, value))
    width = max(len(k) for k, _ in rows)
    return "\n".join("%-*s  %s" % (width, k, fmt(v)) for k, v in rows)


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Harness metrics from Claude Code transcripts.")
    ap.add_argument("--since", help="YYYY-MM-DD, inclusive, in the zone of --tz")
    ap.add_argument("--until", help="YYYY-MM-DD, inclusive, in the zone of --tz")
    ap.add_argument("--tz", help="IANA zone name for the dates (default: the machine's local zone)")
    ap.add_argument("--projects-dir", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--xerj", action="store_true", help="report the index verdicts; needs --tools-dir")
    ap.add_argument("--tools-dir", help="directory with project folders that hold CLAUDE.md files")
    args = ap.parse_args(argv)
    for name in ("since", "until"):
        try:
            value = getattr(args, name)
            if value and dt.date.fromisoformat(value).isoformat() != value:  # 3.11+ also accepts 20261206
                raise ValueError(value)
        except ValueError:
            ap.error("--%s must be YYYY-MM-DD, got %r" % (name, value))
    if args.since and args.until and args.since > args.until:
        ap.error("--since is after --until")
    try:
        args.tzinfo = ZoneInfo(args.tz) if args.tz else None
    except (KeyError, ValueError, OSError):
        ap.error("unknown time zone %r" % args.tz)
    return args


def main(argv=None):
    args = parse_args(argv)
    m = collect(args.projects_dir, args.since, args.until, args.tzinfo)
    if args.xerj and args.tools_dir:
        m["stale_indexes"] = stale_indexes(args.tools_dir)
    print(json.dumps(m, indent=2) if args.json else render(m))


if __name__ == "__main__":
    sys.exit(main())
