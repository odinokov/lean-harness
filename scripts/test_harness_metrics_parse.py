"""Pinned outputs of parse, bash_facts and strip_wrappers of harness_metrics.py, taken before the functions were split.
Run from the repo root: python3 scripts/test_harness_metrics_parse.py (exit 0 when all pass)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_metrics import bash_facts, collect, parse, strip_wrappers  # noqa: E402

PARSE = [
    ('echo "$(grep x f) y"', [(False, ['grep', 'x', 'f']), (False, ['echo', '$() y'])]),
    ("sh -c 'xs q' | grep z", [(False, ['sh', '-c', 'xs q']), (True, ['grep', 'z'])]),
    ('nice -n 5', [(False, ['nice', '-n', '5'])]),
    ("cat <<'EOF'\nbody\nEOF\ngrep a", [(False, ['cat', '<<EOF']), (False, ['grep', 'a'])]),
    ('echo `grep x f`', [(False, ['grep', 'x', 'f']), (False, ['echo', '$()'])]),
    ('git -C d grep x', [(False, ['git', '-C', 'd', 'grep', 'x'])]),
    ('echo $(', [(False, ['echo', '$()'])]),
    ('xs -k 3', [(False, ['xs', '-k', '3'])]),
    ('echo $((1+2', [(False, ['echo', '$ARITH'])]),
    ('echo a\\ b', [(False, ['echo', 'a b'])]),
    ('ls # comment\ngrep x', [(False, ['ls']), (False, ['grep', 'x'])]),
    ('cat f |& grep x', [(False, ['cat', 'f']), (True, ['grep', 'x'])]),
    ('echo "a \\" b" c', [(False, ['echo', 'a " b', 'c'])]),
    ('echo a\\\nb', [(False, ['echo', 'ab'])]),
    ('echo "`grep x f`"', [(False, ['grep', 'x', 'f']), (False, ['echo', '$()'])]),
    ('cmd 2>&1 | grep x', [(False, ['cmd', '2>&1']), (True, ['grep', 'x'])]),
    ('{ grep x f; }', [(False, ['{', 'grep', 'x', 'f']), (False, ['}'])]),
    ('timeout 5 grep -rn x .', [(False, ['timeout', '5', 'grep', '-rn', 'x', '.'])]),
    ('graphify query x', [(False, ['graphify', 'query', 'x'])]),
    ('ls -la', [(False, ['ls', '-la'])]),
    ("echo 'a; grep x'", [(False, ['echo', 'a; grep x'])]),
    ('echo $(grep x f)', [(False, ['grep', 'x', 'f']), (False, ['echo', '$()'])]),
    ('echo `unclosed', [(False, ['unclosed']), (False, ['echo', '$()'])]),
    ('cmd <&3', [(False, ['cmd', '<&3'])]),
    ('cat <<EOF\ngrep -r x .\nEOF', [(False, ['cat', '<<EOF'])]),
    ('find . -name x | xargs rg y', [(False, ['find', '.', '-name', 'x']), (True, ['xargs', 'rg', 'y'])]),
    ('zsh -c "grep x"', [(False, ['zsh', '-c', 'grep x'])]),
    ('git', [(False, ['git'])]),
    ('xerj search foo --prefix ax', [(False, ['xerj', 'search', 'foo', '--prefix', 'ax'])]),
    ('xerj search', [(False, ['xerj', 'search'])]),
    ('command grep x', [(False, ['command', 'grep', 'x'])]),
    ('! grep x', [(False, ['!', 'grep', 'x'])]),
    ("echo 'unterminated", [(False, ['echo', 'unterminated'])]),
    ('echo $', [(False, ['echo', '$'])]),
    ('timeout 5s', [(False, ['timeout', '5s'])]),
    ('timeout', [(False, ['timeout'])]),
    ('env -u', [(False, ['env', '-u'])]),
    ('FOO=1', [(False, ['FOO=1'])]),
    ("bash -c 'a; grep b'", [(False, ['bash', '-c', 'a; grep b'])]),
    ('git -C d -c a=b status', [(False, ['git', '-C', 'd', '-c', 'a=b', 'status'])]),
    ('fgrep x', [(False, ['fgrep', 'x'])]),
    ('graphify -v query x', [(False, ['graphify', '-v', 'query', 'x'])]),
]

FACTS = [
    ('echo "$(grep x f) y"', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ("sh -c 'xs q' | grep z", {'greps': 0, 'index_search': True, 'graphify': False, 'graph_report': False}),
    ('nice -n 5', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ("cat <<'EOF'\nbody\nEOF\ngrep a", {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo `grep x f`', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('git -C d grep x', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo $(', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('xs -k 3', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo $((1+2', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo a\\ b', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('ls # comment\ngrep x', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('cat f |& grep x', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo "a \\" b" c', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo a\\\nb', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo "`grep x f`"', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('cmd 2>&1 | grep x', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('{ grep x f; }', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('timeout 5 grep -rn x .', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('graphify query x', {'greps': 0, 'index_search': False, 'graphify': True, 'graph_report': False}),
    ('ls -la', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ("echo 'a; grep x'", {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo $(grep x f)', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo `unclosed', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('cmd <&3', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('cat <<EOF\ngrep -r x .\nEOF', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('find . -name x | xargs rg y', {'greps': 2, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('zsh -c "grep x"', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('git', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('xerj search foo --prefix ax', {'greps': 0, 'index_search': True, 'graphify': False, 'graph_report': False}),
    ('xerj search', {'greps': 0, 'index_search': True, 'graphify': False, 'graph_report': False}),
    ('command grep x', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('! grep x', {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ("echo 'unterminated", {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('echo $', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('timeout 5s', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('timeout', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('env -u', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('FOO=1', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ("bash -c 'a; grep b'", {'greps': 1, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('git -C d -c a=b status', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('fgrep x', {'greps': 0, 'index_search': False, 'graphify': False, 'graph_report': False}),
    ('graphify -v query x', {'greps': 0, 'index_search': False, 'graphify': True, 'graph_report': False}),
]

STRIP = [
    ((['FOO=1', 'nice', '-n', '5', 'rg', 'x'], False), (['rg', 'x'], False)),
    ((['timeout', '5s'], False), ([], False)),
]


def put(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n")


def use(uuid, name, inp):
    return {"type": "assistant", "uuid": uuid, "timestamp": "2026-12-01T10:00:00Z", "isSidechain": False,
            "message": {"content": [{"type": "tool_use", "id": "t" + uuid, "name": name, "input": inp}]}}


def attach(uuid, att):
    return {"type": "attachment", "uuid": uuid, "timestamp": "2026-12-01T10:00:00Z", "attachment": att}


class Branches(unittest.TestCase):
    def test_scout_run_tool_kinds(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p" / "s" / "subagents" / "agent-a.jsonl"
            put(f, [use("1", "Read", {"file_path": "/x/other.md"}), use("2", "Read", {"file_path": None}),
                    use("3", "Edit", {}), use("4", "Bash", {"command": None}), use("5", "Bash", {}),
                    use("6", "Glob", {}), use("7", "Bash", {"command": "ls GRAPH_REPORT.md; grep x"})])
            f.with_suffix(".meta.json").write_text(json.dumps({"agentType": "scout"}))
            runs = collect(d)["scout_runs"]
            self.assertEqual((runs["runs"], runs["greps_mean"], runs["runs_reading_graph_report"]), (1, 2, 1))

    def test_hook_attachments_that_do_not_count(self):
        hook_ok = {"type": "hook_additional_context", "hookEvent": "UserPromptSubmit"}
        with tempfile.TemporaryDirectory() as d:
            put(Path(d) / "p" / "s.jsonl", [
                attach("a1", {**hook_ok, "hookEvent": "Stop", "content": ["PROMPT EVALUATION"]}),
                attach("a2", {**hook_ok, "type": "other", "content": ["PROMPT EVALUATION"]}),
                attach("a3", {**hook_ok, "content": ["nothing"]}),
                attach("a4", {**hook_ok}),
                attach("a5", {"type": "queued_command", "prompt": "plain"}),
                attach("a6", None),
                attach("a7", {**hook_ok, "content": ["PROMPT EVALUATION", 'Original user request: "hi']}),
                attach("a8", {**hook_ok, "content": ["PROMPT EVALUATION"]}),
            ])
            m = collect(d)
        self.assertEqual((m["prompt_improver_injections"], m["hook_records_without_turn"]), (2, 2))
        self.assertEqual((m["injections_on_typed_prompts"], m["injections_on_notification_turns"]), (1, 0))


class Pins(unittest.TestCase):
    def test_parse(self):
        for cmd, want in PARSE:
            with self.subTest(cmd=cmd):
                self.assertEqual(parse(cmd), want)

    def test_bash_facts(self):
        for cmd, want in FACTS:
            with self.subTest(cmd=cmd):
                self.assertEqual(bash_facts(cmd), want)

    def test_strip_wrappers(self):
        for (words, is_filter), want in STRIP:
            with self.subTest(words=words, is_filter=is_filter):
                self.assertEqual(strip_wrappers(list(words), is_filter), want)


if __name__ == "__main__":
    unittest.main()
