"""Baseline metrics of the harness, read from Claude Code transcripts (stdlib only, Python 3.10+).

Usage: python3 scripts/harness_metrics.py [--since YYYY-MM-DD] [--until YYYY-MM-DD]
       [--projects-dir DIR] [--json] [--xerj --tools-dir DIR]
--since and --until are inclusive and compare with the `timestamp` of a record.

Files (Claude Code 2.1.x, read from real transcripts):
- Main session: <projects-dir>/<project>/<session>.jsonl, one JSON object per line. Some lines are blank
  or not JSON: skip them.
- Subagent: <projects-dir>/<project>/<session>/subagents/agent-<id>.jsonl, with a sibling
  agent-<id>.meta.json that holds "agentType" (for example "scout").

Records and fields used:
- type "user": uuid, timestamp, isSidechain, message.content. content is a string (a typed prompt, a task
  notification or a command caveat) or a list of blocks (tool_result blocks have tool_use_id and content).
  A resumed session copies old records into a new file, so dedupe user records by uuid over all files.
- type "api-request-blob": a copy of a user message for the API. Never count it.
- type "assistant": message.content is a list of blocks. A tool_use block has id, name, input
  (Bash: input.command; Skill: input.skill; Agent or Task: input.subagent_type, input.prompt).
- type "attachment": uuid, parentUuid, attachment.type. The UserPromptSubmit hook context is an attachment
  with attachment.type "hook_additional_context", attachment.hookEvent "UserPromptSubmit" and
  attachment.content (a list of strings). The attachments of one turn form a chain by parentUuid that
  ends at the user record of the turn.
- isSidechain true in a main file: a subagent turn. Skip it for every main-session metric.

Metrics (all main-session, deduped by uuid or tool_use id):
1. typed_prompts: user records whose content is a string that does not start with "<".
2. notification_turns: user records whose content starts with "<task-notification>".
3. prompt_improver_injections: UserPromptSubmit hook contexts that contain "PROMPT EVALUATION", counted
   once per turn. The hook also fires after tool results, so the turn is the promptId of the first user
   record on the parentUuid chain of the attachment (its uuid when it has no promptId; the attachment
   itself when the chain has no user record). The kind comes from the hook text `Original user request:
   "...`: starting with <task-notification> is a notification turn, else a typed prompt; without that
   text the kind of the user record decides. Report the split notification vs typed.
4. improver_skill_runs: tool_use blocks named Skill whose input.skill contains "prompt-improver".
5. scout_runs: subagent files with agentType "scout", included when the first record is in the date
   range. Per run:
   - index search: a Bash segment whose first word is xerj and second word is search or def.
   - search grep: a Bash segment whose first word is grep, rg, ugrep or find and that is not the right
     side of a pipe, plus every Grep or Glob tool call. Segments split on ; && || and newlines.
   - graphify: a segment `graphify query|path|explain`.
   - GRAPH_REPORT.md read: a Read of a path with GRAPH_REPORT.md, or a Bash command that names it.
6. scout_messages: Agent or Task tool_use with subagent_type "scout": total, share whose prompt names a
   prefix (`--prefix`, or the word prefix followed by a code-quoted word), share whose prompt mentions
   grep, find, rg or ugrep (a mention, even a forbidding one).
7. implementer_launch_failures: tool_result blocks with the text "Failed to resolve base branch", once
   per tool_use_id.
8. stale indexes (--xerj, --tools-dir): `xerj status --prefix P` for each prefix named in
   <tools-dir>/*/CLAUDE.md and CLAUDE.local.md; reports the `verdict:` line. Skipped without xerj.
"""

import argparse
import json
import re
import shutil
import statistics
import subprocess
from pathlib import Path

NOTIFICATION = "<task-notification>"
GREP_WORDS = {"grep", "rg", "ugrep", "find"}
SEGMENT_SPLIT = re.compile(r";|&&|\|\||\n")
PREFIX_NAMED = re.compile(r"--prefix|\bprefix\b[^`\n]{0,30}`[\w.-]+`", re.I)
ORIGINAL_REQUEST = re.compile(r'Original user request: "(<task-notification>)?')
ASKS_GREP = re.compile(r"\b(grep|rg|find|ugrep)\b", re.I)
PREFIX_DECL = re.compile(r"XERJ prefix:\s*`([\w.-]+)`|index prefix is\s*`([\w.-]+)`", re.I)


def read_jsonl(path):
    for line in path.read_text(errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            yield rec


def in_range(rec, since, until):
    day = str(rec.get("timestamp", ""))[:10]  # ISO timestamps compare as text
    return bool(day) and (since is None or day >= since) and (until is None or day <= until)


def tool_uses(rec):
    content = rec.get("message", {}).get("content") if rec.get("type") == "assistant" else None
    return [b for b in content or [] if isinstance(b, dict) and b.get("type") == "tool_use"]


def bash_facts(cmd):
    """Facts of one Bash command: search greps, index search, graphify, GRAPH_REPORT.md."""
    facts = {"greps": 0, "index_search": False, "graphify": False, "graph_report": "GRAPH_REPORT.md" in cmd}
    for segment in SEGMENT_SPLIT.split(cmd):
        pieces = segment.split("|")  # only the left piece is the first command of a pipe
        words = pieces[0].split()
        if words and Path(words[0]).name in GREP_WORDS:
            facts["greps"] += 1
        for piece in pieces:
            w = piece.split()
            if w[:1] == ["xerj"] and w[1:2] and w[1] in ("search", "def"):
                facts["index_search"] = True
            if w[:1] == ["graphify"] and w[1:2] and w[1] in ("query", "path", "explain"):
                facts["graphify"] = True
    return facts


def scout_run(path, since, until):
    """Facts of one subagent transcript, or None when its first record is out of range."""
    recs = list(read_jsonl(path))
    if not recs or not in_range(recs[0], since, until):
        return None
    run = {"greps": 0, "index_search": False, "graphify": False, "graph_report": False}
    for rec in recs:
        for block in tool_uses(rec):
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


def hook_turn(att, by_uuid):
    """The user record of the turn of an attachment, or None when its parent chain has none."""
    cur = att
    for _ in range(50):
        cur = by_uuid.get(cur.get("parentUuid"))
        if cur is None:
            return None
        if cur.get("type") == "user":
            return cur
    return None


def text_kind(content):
    if isinstance(content, str):
        s = content.lstrip()
        return "notification" if s.startswith(NOTIFICATION) else "typed" if not s.startswith("<") else "other"
    return "other"


def collect(projects_dir, since=None, until=None):
    projects_dir = Path(projects_dir)
    seen_users, seen_hooks, seen_tools, seen_fail = set(), set(), set(), set()
    m = {k: 0 for k in ("typed_prompts", "notification_turns", "prompt_improver_injections",
                        "injections_on_notification_turns", "injections_on_typed_prompts",
                        "improver_skill_runs", "scout_messages", "scout_messages_with_prefix",
                        "scout_messages_asking_grep", "implementer_launch_failures")}
    for path in sorted(projects_dir.glob("*/*.jsonl")):
        recs = [r for r in read_jsonl(path) if r.get("type") in ("user", "assistant", "attachment")]
        by_uuid = {r["uuid"]: r for r in recs if r.get("uuid")}
        for rec in recs:
            if rec.get("isSidechain") or not in_range(rec, since, until):
                continue
            count_record(rec, by_uuid, m, seen_users, seen_hooks, seen_tools, seen_fail)
    runs = [r for p in sorted(projects_dir.glob("*/*/subagents/agent-*.jsonl"))
            if is_scout(p.with_suffix(".meta.json")) and (r := scout_run(p, since, until))]
    m["scout_runs"] = summarize_scouts(runs)
    total = m["scout_messages"]
    m["scout_messages_with_prefix"] = share(m["scout_messages_with_prefix"], total)
    m["scout_messages_asking_grep"] = share(m["scout_messages_asking_grep"], total)
    return m


def count_record(rec, by_uuid, m, seen_users, seen_hooks, seen_tools, seen_fail):
    kind = rec["type"]
    if kind == "user":
        count_user(rec, m, seen_users, seen_fail)
    elif kind == "attachment":
        count_hook(rec, by_uuid, m, seen_users, seen_hooks)
    else:
        for block in tool_uses(rec):
            if block.get("id") in seen_tools:
                continue
            seen_tools.add(block.get("id"))
            count_tool_use(block, m)


def count_user(rec, m, seen_users, seen_fail):
    if rec.get("uuid") in seen_users:
        return
    seen_users.add(rec.get("uuid"))
    content = rec.get("message", {}).get("content")
    kind = text_kind(content)
    if kind == "typed":
        m["typed_prompts"] += 1
    elif kind == "notification":
        m["notification_turns"] += 1
    for block in content if isinstance(content, list) else []:
        if (isinstance(block, dict) and block.get("type") == "tool_result"
                and "Failed to resolve base branch" in json.dumps(block.get("content"))
                and block.get("tool_use_id") not in seen_fail):
            seen_fail.add(block.get("tool_use_id"))
            m["implementer_launch_failures"] += 1


def count_hook(rec, by_uuid, m, seen_users, seen_hooks):
    att = rec.get("attachment") or {}
    text = "\n".join(str(x) for x in att.get("content") or [])
    if (att.get("type") != "hook_additional_context" or att.get("hookEvent") != "UserPromptSubmit"
            or "PROMPT EVALUATION" not in text):
        return
    turn = hook_turn(rec, by_uuid)
    # The hook also fires after tool results of a turn: the promptId names the turn.
    key = (turn.get("promptId") or turn.get("uuid")) if turn else rec.get("uuid")
    if key in seen_hooks:
        return
    seen_hooks.add(key)
    original = ORIGINAL_REQUEST.search(text)
    if original:
        kind = "notification" if original.group(1) else "typed"
    else:
        kind = text_kind(turn.get("message", {}).get("content")) if turn else "other"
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


def stale_indexes(tools_dir):
    """Map prefix to the `verdict:` of `xerj status`. Empty when xerj is missing."""
    if not shutil.which("xerj"):
        return {}
    prefixes = set()
    for name in ("CLAUDE.md", "CLAUDE.local.md"):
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


def render(m):
    rows = []
    for key, value in m.items():
        if isinstance(value, dict) and "n" not in value:
            rows += [("%s.%s" % (key, k), v) for k, v in value.items()]
        else:
            rows.append((key, value))
    width = max(len(k) for k, _ in rows)
    fmt = lambda v: "%d (%.1f%%)" % (v["n"], v["pct"]) if isinstance(v, dict) else str(v)  # noqa: E731
    return "\n".join("%-*s  %s" % (width, k, fmt(v)) for k, v in rows)


def main():
    ap = argparse.ArgumentParser(description="Harness metrics from Claude Code transcripts.")
    ap.add_argument("--since", help="YYYY-MM-DD, inclusive")
    ap.add_argument("--until", help="YYYY-MM-DD, inclusive")
    ap.add_argument("--projects-dir", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--xerj", action="store_true", help="report the index verdicts; needs --tools-dir")
    ap.add_argument("--tools-dir", help="directory with project folders that hold CLAUDE.md files")
    args = ap.parse_args()
    m = collect(args.projects_dir, args.since, args.until)
    if args.xerj and args.tools_dir:
        m["stale_indexes"] = stale_indexes(args.tools_dir)
    print(json.dumps(m, indent=2) if args.json else render(m))


if __name__ == "__main__":
    main()
