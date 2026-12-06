#!/usr/bin/env python3
"""Pinned behavior of collect, find_imports and the command line of md_budget.py, taken before collect was split.
Run from the repo root: python3 scripts/test_md_budget_collect.py (exit 0 when all pass)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from md_budget import collect, find_imports  # noqa: E402

SCRIPT = HERE / "md_budget.py"


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class Tree(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project, self.home = self.root / "proj", self.root / "home"
        self.project.mkdir()
        self.home.mkdir()

    def norm(self, value):
        return json.loads(json.dumps(value).replace(str(self.root), "T"))

    def build(self):
        put(self.project / "CLAUDE.md", "\n".join([
            "intro", "see @docs/a.md and @missing.md", "`@code.md` in a span", "```", "@fenced.md", "```",
            "mail me@x.org", "tilde @~/extra.md", "abs @" + str(self.root / "abs.md") + ".", ""]))
        put(self.project / "docs" / "a.md", "a\n@b.md\n")
        put(self.project / "docs" / "b.md", "b\n@a.md\n")  # a cycle: seen once
        put(self.project / "CLAUDE.local.md", "local\n")
        put(self.project / ".claude" / "CLAUDE.md", "dot\n")
        put(self.home / "extra.md", "extra\n")
        put(self.root / "abs.md", "abs\n")
        put(self.home / ".claude" / "CLAUDE.md", "user\n" * 3)
        put(self.project / ".claude" / "rules" / "always.md", "no header\n")
        put(self.project / ".claude" / "rules" / "scoped.md", '---\npaths: "src/**"\n---\nbody\n')
        put(self.home / ".claude" / "rules" / "sub" / "u.md", "user rule\n")
        put(self.root / "CLAUDE.md", "parent\n")

    def test_collect_full_tree(self):
        self.build()
        got = self.norm(collect(self.project, self.home))
        self.assertEqual([(f["path"], f["role"], f["lines"]) for f in got["files"]], [
            ("T/proj/CLAUDE.md", "project", 9), ("T/proj/docs/a.md", "imported", 2),
            ("T/proj/docs/b.md", "imported", 2), ("T/home/extra.md", "imported", 1), ("T/abs.md", "imported", 1),
            ("T/proj/.claude/CLAUDE.md", "project", 1), ("T/proj/CLAUDE.local.md", "project", 1),
            ("T/home/.claude/CLAUDE.md", "user", 3), ("T/CLAUDE.md", "parent directory", 1),
            ("T/proj/.claude/rules/always.md", "rule without paths", 1),
            ("T/home/.claude/rules/sub/u.md", "rule without paths", 1)])
        self.assertEqual([(i["file"], i["line"], i["token"]) for i in got["imports"]], [
            ("T/proj/CLAUDE.md", 2, "@docs/a.md"), ("T/proj/docs/a.md", 2, "@b.md"),
            ("T/proj/docs/b.md", 2, "@a.md"), ("T/proj/CLAUDE.md", 8, "@~/extra.md"),
            ("T/proj/CLAUDE.md", 9, "@T/abs.md")])
        self.assertEqual(got["rules_without_paths"], ["T/proj/.claude/rules/always.md", "T/home/.claude/rules/sub/u.md"])
        self.assertEqual(got["warnings"], ["T/proj/CLAUDE.md:2: '@missing.md' looks like an import, but the file was not found"])
        self.assertEqual([(c["name"], c["value"], c["ok"]) for c in got["checks"]], [
            ("project CLAUDE.md lines", 11, True), ("~/.claude/CLAUDE.md lines", 3, True),
            ("rules without paths", 2, False), ("@import lines", 5, False), ("all always-loaded lines", 23, True)])
        self.assertFalse(got["ok"])

    def test_limits_and_missing_project_file(self):
        put(self.project / "CLAUDE.md", "x\n" * 61)
        put(self.home / ".claude" / "CLAUDE.md", "y\n" * 41)
        got = self.norm(collect(self.project, self.home))
        self.assertEqual([(c["value"], c["ok"]) for c in got["checks"]],
                         [(61, False), (41, False), (0, True), (0, True), (102, False)])
        self.assertEqual(got["warnings"], [])
        (self.root / "empty").mkdir()
        empty = self.norm(collect(self.root / "empty", self.root / "nohome"))
        self.assertEqual(empty["warnings"], ["no CLAUDE.md found in T/empty"])
        self.assertEqual((empty["ok"], empty["files"]), (True, []))

    def test_import_depth_stops_at_five(self):
        put(self.project / "CLAUDE.md", "@n1.md\n")
        for i in range(1, 9):
            put(self.project / ("n%d.md" % i), "@n%d.md\n" % (i + 1))
        files = [Path(f["path"]).name for f in collect(self.project, self.home)["files"]]
        self.assertEqual(files, ["CLAUDE.md", "n1.md", "n2.md", "n3.md", "n4.md", "n5.md"])

    def test_find_imports(self):
        put(self.project / "CLAUDE.md", "@a.md, and (@b.md) @c.md.\n")
        put(self.project / "a.md", "x")
        real, unresolved = find_imports(self.project / "CLAUDE.md", self.home)
        self.assertEqual([(n, t) for n, t, _ in real], [(1, "a.md")])
        self.assertEqual(unresolved, [(1, "b.md"), (1, "c.md")])
        self.assertEqual(find_imports(self.project / "none.md", self.home), ([], []))

    def run_cli(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
        return r.returncode, r.stdout.replace(str(self.root), "T"), r.stderr.replace(str(self.root), "T")

    def test_cli_text_report(self):
        self.build()
        code, out, err = self.run_cli("--project", str(self.project), "--home", str(self.home))
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out, REPORT)

    def test_cli_json_and_exit_codes(self):
        put(self.project / "CLAUDE.md", "one\n")
        code, out, _ = self.run_cli("--project", str(self.project), "--home", str(self.home), "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["checks"][0], {"name": "project CLAUDE.md lines", "value": 1, "limit": 60, "ok": True})
        code, out, _ = self.run_cli("--project", str(self.project), "--home", str(self.home))
        self.assertEqual((code, out.splitlines()[-1]), (0, "Result: all limits are satisfied"))
        code, out, err = self.run_cli("--project", str(self.root / "nope"))
        self.assertEqual((code, out, err), (2, "", "error: T/nope is not a directory\n"))
        (self.root / "empty").mkdir()
        code, out, _ = self.run_cli("--project", str(self.root / "empty"), "--home", str(self.root / "nohome"))
        self.assertEqual((code, out), (0, NO_FILES))


REPORT = """Always-loaded md files
      9  project             T/proj/CLAUDE.md
      2  imported            T/proj/docs/a.md
      2  imported            T/proj/docs/b.md
      1  imported            T/home/extra.md
      1  imported            T/abs.md
      1  project             T/proj/.claude/CLAUDE.md
      1  project             T/proj/CLAUDE.local.md
      3  user                T/home/.claude/CLAUDE.md
      1  parent directory    T/CLAUDE.md
      1  rule without paths  T/proj/.claude/rules/always.md
      1  rule without paths  T/home/.claude/rules/sub/u.md

Limits
  ok    project CLAUDE.md lines      11 / 60
  ok    ~/.claude/CLAUDE.md lines     3 / 40
  OVER  rules without paths           2 / 0
  OVER  @import lines                 5 / 0
  ok    all always-loaded lines      23 / 100

@import lines (replace each with the path without '@')
  T/proj/CLAUDE.md:2  @docs/a.md
  T/proj/docs/a.md:2  @b.md
  T/proj/docs/b.md:2  @a.md
  T/proj/CLAUDE.md:8  @~/extra.md
  T/proj/CLAUDE.md:9  @T/abs.md

Warnings
  T/proj/CLAUDE.md:2: '@missing.md' looks like an import, but the file was not found

Result: one or more limits are not satisfied
"""

NO_FILES = """Always-loaded md files
  (none)

Limits
  ok    project CLAUDE.md lines       0 / 60
  ok    ~/.claude/CLAUDE.md lines     0 / 40
  ok    rules without paths           0 / 0
  ok    @import lines                 0 / 0
  ok    all always-loaded lines       0 / 100

Warnings
  no CLAUDE.md found in T/empty

Result: all limits are satisfied
"""

if __name__ == "__main__":
    unittest.main()
