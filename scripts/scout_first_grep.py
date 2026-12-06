#!/usr/bin/env python3
"""PreToolUse hook for the scout agent: the first search grep is denied until the agent used the index.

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


class Splitter:
    """Split a shell command line into [(words, piped)]. piped: right side of a pipe."""

    def __init__(self, cmd):
        self.cmd, self.segs, self.words, self.word = cmd, [], [], None
        self.piped, self.q = False, None

    def end_word(self):
        if self.word is not None:
            self.words.append(self.word)
            self.word = None

    def end_seg(self, pipe=False):
        self.end_word()
        if self.words:
            self.segs.append((self.words, self.piped))
        self.words = []
        self.piped = pipe

    def add(self, text):
        self.word = (self.word or "") + text

    def run(self):
        i = 0
        while i < len(self.cmd):
            i = self.step(i) + 1
        self.end_seg()
        return self.segs

    def step(self, i):
        """Read the character at i; return the index of the last character used."""
        c = self.cmd[i]
        if self.q:
            return self.quoted(i)
        if c in "'\"":
            self.q = c
            self.word = self.word or ""
        elif c == "\\" and i + 1 < len(self.cmd):
            self.add(self.cmd[i + 1])
            i += 1
        else:
            i = self.operator(i)
        return i

    def quoted(self, i):
        c = self.cmd[i]
        if c == self.q:
            self.q = None
        elif c == "\\" and self.q == '"' and i + 1 < len(self.cmd):
            i += 1
            self.word += self.cmd[i]
        else:
            self.word += c
        return i

    def operator(self, i):
        c = self.cmd[i]
        if c in " \t":
            self.end_word()
        elif c in ";\n":
            self.end_seg()
        elif c == "|":
            return self.pipe(i)
        elif c == "&":
            return self.amp(i)
        elif c in "()`":
            if c == "(" and self.word and self.word.endswith("$"):
                self.word = self.word[:-1] or None
            self.end_seg(pipe=self.piped)
        else:
            self.add(c)
        return i

    def pipe(self, i):
        self.end_seg(pipe=True)
        if self.cmd[i + 1 : i + 2] in ("|", "&"):
            self.piped = self.cmd[i + 1] == "&"
            i += 1
        return i

    def amp(self, i):
        if self.cmd[i - 1 : i] in (">", "<") or self.cmd[i + 1 : i + 2] == ">":
            self.add("&")
            return i
        self.end_seg()
        return i + 1 if self.cmd[i + 1 : i + 2] == "&" else i


def segments(cmd):
    """Return [(words, piped)] for a shell command line. piped: right side of a pipe."""
    return Splitter(cmd).run()


def drop_wrapper(words):
    """Drop the VAR=x, time, timeout N, nice, env, command or xargs [opts] at the front; None when there is none."""
    w = words[0]
    base = os.path.basename(w)
    if re.match(r"[A-Za-z_]\w*=", w) or base in ("time", "command", "nice", "env"):
        return words[3:] if base == "nice" and words[1:2] == ["-n"] else words[1:]
    if base == "timeout":
        words = words[1:]
        while words and words[0].startswith("-"):
            words = words[1:]
        return words[1:]
    if base == "xargs":
        words = words[1:]
        while words and words[0].startswith("-"):
            words = words[2:] if words[0] in XARGS_ARG else words[1:]
        return words
    return None


def unwrap(words):
    """Drop VAR=x, time, timeout N, nice, env, command and xargs [opts] from the front."""
    while words:
        rest = drop_wrapper(words)
        if rest is None:
            break
        words = rest
    return words


def is_index_use(name, rest):
    return name == "xs" or (name == "xerj" and rest[:1] in (["search"], ["def"]))


def shell_script(name, rest):
    """The script of `bash -c script`, else None."""
    if name in SHELLS and "-c" in rest and rest.index("-c") + 1 < len(rest):
        return rest[rest.index("-c") + 1]
    return None


def is_search_grep(name, rest):
    return name in SEARCH or (name == "git" and [w for w in rest if not w.startswith("-")][:1] == ["grep"])


def classify(cmd):
    """Return (used_index, search_grep) for a command string."""
    used = grep = False
    for words, piped in segments(strip_heredocs(cmd)):
        words = unwrap(words)
        if not words:
            continue
        name, rest = os.path.basename(words[0]), words[1:]
        script = shell_script(name, rest)
        if is_index_use(name, rest):
            used = True
        elif script is not None:
            u, g = classify(script)
            used, grep = used or u, grep or g
        elif not piped and is_search_grep(name, rest):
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
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def main():
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name")
        # A Grep or Glob tool call is a search grep.
        cmd = "grep" if tool in ("Grep", "Glob") else data["tool_input"]["command"]
        agent = re.sub(r"\W", "_", str(data.get("agent_id") or ""))
    except (ValueError, KeyError, TypeError, AttributeError):
        return
    if not agent or not isinstance(cmd, str):  # a non-string command cannot be a search grep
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
        cwd = data.get("cwd")
        p = prefix_for(cwd if isinstance(cwd, str) else None)
        if p:
            mark("denied")
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": DENY.format(p=p),
            }}))


if __name__ == "__main__":
    main()
