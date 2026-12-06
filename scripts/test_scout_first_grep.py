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

    def run_hook(self, cmd, agent="a1", **env):
        data = {"tool_input": {"command": cmd}, "agent_id": agent, "cwd": str(self.tmp)}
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


if __name__ == "__main__":
    unittest.main()
