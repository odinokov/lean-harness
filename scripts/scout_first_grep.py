#!/usr/bin/env python3
"""PreToolUse hook for the scout agent: the first search grep is denied until the agent used the index.

Segment splitting is implemented here: scripts/harness_metrics.py does not exist on this branch.
shortcut: `$(...)` inside double quotes is not parsed, upgrade when scout needs it.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SEARCH = {"grep", "egrep", "fgrep", "rg", "ugrep", "find"}
SHELLS = {"bash", "sh", "zsh", "dash"}
XARGS_ARG = {"-I", "-n", "-P", "-L", "-s", "-d", "-E", "-a"}
DENY = (
    "Search the index first: xs \"<what you need>\" (XERJ prefix {p}). "
    "After one xs call, grep is allowed for exact text in the files it found."
)


def strip_heredocs(cmd):
    out, end = [], None
    for line in cmd.split("\n"):
        if end is not None:
            if line.strip() == end:
                end = None
            continue
        out.append(line)
        m = re.search(r"(?<!<)<<(?!<)-?\s*(['\"]?)(\w+)\1", line)
        if m and "((" not in line[: m.start()]:
            end = m.group(2)
    return "\n".join(out)


def segments(cmd):
    """Return [(words, piped)] for a shell command line. piped: right side of a pipe."""
    segs, words, word, piped, nxt = [], [], None, False, False
    q = None
    i = 0

    def end_word():
        nonlocal word
        if word is not None:
            words.append(word)
            word = None

    def end_seg(pipe=False):
        nonlocal words, piped, nxt
        end_word()
        if words:
            segs.append((words, piped))
        words = []
        nxt = pipe
        piped = nxt

    while i < len(cmd):
        c = cmd[i]
        if q:
            if c == q:
                q = None
            elif c == "\\" and q == '"' and i + 1 < len(cmd):
                i += 1
                word += cmd[i]
            else:
                word += c
        elif c in "'\"":
            q = c
            word = word or ""
        elif c == "\\" and i + 1 < len(cmd):
            i += 1
            word = (word or "") + cmd[i]
        elif c in " \t":
            end_word()
        elif c in ";\n":
            end_seg()
        elif c == "|":
            end_seg(pipe=True)
            if cmd[i + 1 : i + 2] in ("|", "&"):
                nxt = piped = cmd[i + 1] == "&"
                i += 1
        elif c == "&" and (cmd[i - 1 : i] in (">", "<") or cmd[i + 1 : i + 2] == ">"):
            word = (word or "") + c
        elif c == "&":
            end_seg()
            if cmd[i + 1 : i + 2] == "&":
                i += 1
        elif c in "()`":
            if c == "(" and word and word.endswith("$"):
                word = word[:-1] or None
            end_seg(pipe=piped)
        else:
            word = (word or "") + c
        i += 1
    end_seg()
    return segs


def unwrap(words):
    """Drop VAR=x, time, timeout N, nice, env, command and xargs [opts] from the front."""
    while words:
        w = words[0]
        base = os.path.basename(w)
        if re.match(r"[A-Za-z_]\w*=", w) or base in ("time", "command", "nice", "env"):
            words = words[1:]
            if base == "nice" and words[:1] == ["-n"]:
                words = words[2:]
        elif base == "timeout":
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[1:]
            words = words[1:]
        elif base == "xargs":
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[2:] if words[0] in XARGS_ARG else words[1:]
        else:
            break
    return words


def classify(cmd):
    """Return (used_index, search_grep) for a command string."""
    used = grep = False
    for words, piped in segments(strip_heredocs(cmd)):
        words = unwrap(words)
        if not words:
            continue
        name, rest = os.path.basename(words[0]), words[1:]
        if name == "xs" or (name == "xerj" and rest[:1] in (["search"], ["def"])):
            used = True
        elif name in SHELLS and "-c" in rest and rest.index("-c") + 1 < len(rest):
            u, g = classify(rest[rest.index("-c") + 1])
            used, grep = used or u, grep or g
        elif not piped and (
            name in SEARCH or (name == "git" and [w for w in rest if not w.startswith("-")][:1] == ["grep"])
        ):
            grep = True
    return used, grep


def prefix_for(cwd):
    xs = shutil.which("xs")
    if not xs or not shutil.which("xerj"):
        return None
    try:
        r = subprocess.run([xs, "--prefix"], cwd=cwd or None, capture_output=True, text=True, timeout=10)
        if r.returncode != 0 or not r.stdout.strip():
            return None
        p = r.stdout.strip()
        s = subprocess.run(["xerj", "status", "--prefix", p], capture_output=True, timeout=10)
        return None if s.returncode == 2 else p
    except (OSError, subprocess.TimeoutExpired):
        return None


def main():
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name")
        # A Grep or Glob tool call is a search grep.
        cmd = "grep" if tool in ("Grep", "Glob") else data["tool_input"]["command"]
        agent = re.sub(r"\W", "_", str(data.get("agent_id") or ""))
    except (ValueError, KeyError, TypeError):
        return
    if not agent:
        return
    state = Path.home() / ".cache" / "scout-hook" / agent
    marks = state.read_text().split() if state.exists() else []

    def mark(m):
        state.parent.mkdir(parents=True, exist_ok=True)
        with state.open("a") as f:
            f.write(m + "\n")

    used, grep = classify(cmd)
    if used:
        mark("searched")
    elif grep and not marks:
        p = prefix_for(data.get("cwd"))
        if p:
            mark("denied")
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": DENY.format(p=p),
            }}))


if __name__ == "__main__":
    main()
