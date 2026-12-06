#!/usr/bin/env python3
"""Tests for scout_first_grep.py: the hook runs as a process with stub xs and xerj on PATH."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("scout_first_grep.py")


def stub(path, body):
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(0o755)


class Hook(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        stub(self.bin / "xs", 'echo "$STUB_PREFIX"; [ -n "$STUB_PREFIX" ] || exit 4')
        stub(self.bin / "xerj", 'exit "${STUB_STATUS:-0}"')
        self.env = {**os.environ, "HOME": str(self.tmp), "PATH": f"{self.bin}:{os.environ['PATH']}", "STUB_PREFIX": "ax"}

    def run_hook(self, cmd, agent="a1", tool="Bash", **env):
        data = {"tool_name": tool, "tool_input": {"command": cmd} if tool == "Bash" else {"pattern": "x"},
                "agent_id": agent, "cwd": str(self.tmp)}
        r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(data), capture_output=True,
                           text=True, env={**self.env, **env})
        self.assertEqual(r.returncode, 0)
        return json.loads(r.stdout) if r.stdout else None

    def assertDenied(self, out):
        h = out["hookSpecificOutput"]
        self.assertEqual(h["permissionDecision"], "deny")
        self.assertIn('xs "<what you need>" (XERJ prefix ax)', h["permissionDecisionReason"])

    def test_first_denied_second_allowed(self):
        self.assertDenied(self.run_hook("grep -rn foo src"))
        self.assertIsNone(self.run_hook("grep -rn foo src"))

    def test_pipe_right_side_allowed(self):
        self.assertIsNone(self.run_hook("cat f | grep x"))
        self.assertDenied(self.run_hook("grep x f"))

    def test_xs_marks_searched(self):
        self.assertIsNone(self.run_hook('xs "where is foo"'))
        self.assertIsNone(self.run_hook("grep -rn foo ."))

    def test_xerj_search_marks_searched(self):
        self.assertIsNone(self.run_hook("xerj search foo --prefix ax"))
        self.assertIsNone(self.run_hook("rg foo"))

    def test_no_prefix_allowed(self):
        self.assertIsNone(self.run_hook("grep -r x .", STUB_PREFIX=""))

    def test_node_down_allowed(self):
        self.assertIsNone(self.run_hook("grep -r x .", STUB_STATUS="2"))

    def test_missing_xs_allowed(self):
        (self.bin / "xs").unlink()
        self.assertIsNone(self.run_hook("grep -r x ."))

    def test_bash_c_denied(self):
        self.assertDenied(self.run_hook("bash -c 'grep -r x .'"))

    def test_timeout_denied(self):
        self.assertDenied(self.run_hook("timeout 5 grep -rn x ."))

    def test_wrappers_and_subshell_denied(self):
        for i, cmd in enumerate(["FOO=1 nice -n 5 rg x", "echo $(find . -name x)", "ls && git grep x", "(grep x f)"]):
            self.assertDenied(self.run_hook(cmd, agent=f"w{i}"))

    def test_heredoc_body_ignored(self):
        self.assertIsNone(self.run_hook("cat <<EOF\ngrep -r x .\nEOF"))

    def test_quoted_separator_not_split(self):
        self.assertIsNone(self.run_hook("echo 'a; grep x'"))

    def test_other_command_allowed(self):
        self.assertIsNone(self.run_hook("ls -la"))

    def test_grep_and_glob_tools_denied_first(self):
        self.assertDenied(self.run_hook(None, tool="Grep"))
        self.assertIsNone(self.run_hook(None, tool="Glob"))

    def test_herestring_and_arithmetic_do_not_hide_grep(self):
        self.assertDenied(self.run_hook("cat <<<word\ngrep x f", agent="h1"))
        self.assertDenied(self.run_hook("echo $((1<<2))\ngrep x f", agent="h2"))

    def test_malformed_input_allowed_without_state(self):
        bad = [{"tool_name": "Bash", "tool_input": {"command": c}} for c in (None, 5, ["grep", "x"], {"a": 1})]
        bad += [{"tool_name": "Bash", "tool_input": t} for t in (None, "grep x", ["grep x"], 7)]
        bad += [[], "grep x", None, 3]
        for d in bad:
            if isinstance(d, dict):
                d = {**d, "agent_id": "m1", "cwd": str(self.tmp)}
            r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(d), capture_output=True, text=True, env=self.env)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""), d)
        self.assertFalse((self.tmp / ".cache").exists())
        self.assertDenied(self.run_hook("grep -rn foo src", agent="m1"))

    def test_non_string_fields_do_not_crash(self):
        for i, v in enumerate((None, 5, [1], {"a": 1}, True, "a\0b")):
            for field in ("agent_id", "tool_name", "cwd", "command"):
                d = {"tool_name": "Grep", "agent_id": f"f{i}{field}", "cwd": str(self.tmp)}
                if field == "command":
                    d.update(tool_name="Bash", tool_input={"command": v})
                else:
                    d[field] = v
                r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(d), capture_output=True, text=True, env=self.env)
                self.assertEqual((r.returncode, r.stderr), (0, ""), d)
        # a bad cwd counts as no cwd: the first grep is still denied
        d = {"tool_name": "Grep", "agent_id": "cw", "cwd": 5}
        r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(d), capture_output=True, text=True, env=self.env)
        self.assertDenied(json.loads(r.stdout))

    def test_agent_hook_fails_open_without_script(self):
        text = (Path(__file__).parent.parent / "assets" / "agents" / "scout.md").read_text()
        self.assertIn("Bash|Grep|Glob", text)
        self.assertIn("timeout:", text)
        cmd = [x for x in text.splitlines() if "command:" in x][0].split("command:", 1)[1].strip().strip('"')
        r = subprocess.run(["sh", "-c", cmd], input="{}", capture_output=True, text=True, env=self.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
