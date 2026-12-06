"""Tests of harness_metrics.py on synthetic transcripts in a temp dir.
Run from the repo root: python3 scripts/test_harness_metrics.py (exit 0 when all pass)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_metrics import bash_facts, collect  # noqa: E402

DAY = "2026-12-01T10:00:00.000Z"


def user(uuid, content, ts=DAY, **kw):
    return {"type": "user", "uuid": uuid, "timestamp": ts, "isSidechain": False,
            "message": {"role": "user", "content": content}, **kw}


def tool_use(uuid, name, inp, tid=None, ts=DAY, **kw):
    block = {"type": "tool_use", "id": tid or "t" + uuid, "name": name, "input": inp}
    return {"type": "assistant", "uuid": uuid, "timestamp": ts, "isSidechain": False,
            "message": {"role": "assistant", "content": [block]}, **kw}


def hook(uuid, parent, text="PROMPT EVALUATION\n...", ts=DAY):
    return {"type": "attachment", "uuid": uuid, "parentUuid": parent, "timestamp": ts, "isSidechain": False,
            "attachment": {"type": "hook_additional_context", "hookEvent": "UserPromptSubmit",
                           "content": [text]}}


def write(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\nnot json\n\n")


def scout(proj, session, name, agent_type, commands, ts=DAY):
    recs = [tool_use("s%d" % i, "Bash", {"command": c}, ts=ts) for i, c in enumerate(commands)]
    f = proj / session / "subagents" / ("agent-%s.jsonl" % name)
    write(f, recs)
    f.with_suffix(".meta.json").write_text(json.dumps({"agentType": agent_type}))


class MetricsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.proj = self.root / "-proj"

    def run_collect(self, **kw):
        return collect(self.root, **kw)

    def test_user_records_counted_once(self):
        write(self.proj / "s1.jsonl", [
            user("u1", "hello"),
            user("u1", "hello"),  # same uuid twice
            {"type": "api-request-blob", "message": {"role": "user", "content": "hello"}},
            user("u2", "<task-notification>\n<task-id>x</task-id>"),
            user("u3", "<command-name>/x</command-name>"),
            user("u4", [{"type": "tool_result", "tool_use_id": "a", "content": "ok"}]),
            {**user("u5", "sidechain text"), "isSidechain": True},
        ])
        m = self.run_collect()
        self.assertEqual(m["typed_prompts"], 1)
        self.assertEqual(m["notification_turns"], 1)

    def test_improver_injection_split(self):
        write(self.proj / "s1.jsonl", [
            user("u1", "typed"), hook("h1", "u1"), hook("h1", "u1"),
            user("u2", "<task-notification>x"), hook("h2", "a2"),
            {"type": "attachment", "uuid": "a2", "parentUuid": "u2", "timestamp": DAY,
             "attachment": {"type": "queued_command"}},
            user("u3", "no hook"),
            hook("h3", "u3", text="something else"),
            # the hook fires again after a tool result of turn P4: one turn, one injection
            user("u4", "typed again", promptId="P4"),
            hook("h4", "u4"),
            user("r4", [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}], promptId="P4"),
            hook("h5", "r4"),
            # a hook on a tool result whose text names a notification as the original request
            user("r6", [{"type": "tool_result", "tool_use_id": "y", "content": "ok"}], promptId="P6"),
            hook("h6", "r6", text='PROMPT EVALUATION\nOriginal user request: "<task-notification>'),
        ])
        m = self.run_collect()
        self.assertEqual(m["prompt_improver_injections"], 4)
        self.assertEqual(m["injections_on_notification_turns"], 2)
        self.assertEqual(m["injections_on_typed_prompts"], 2)

    def test_skill_and_failures_and_scout_messages(self):
        write(self.proj / "s1.jsonl", [
            tool_use("a1", "Skill", {"skill": "prompt-improver:prompt-improver"}),
            tool_use("a2", "Skill", {"skill": "ponytail"}),
            tool_use("a3", "Agent", {"subagent_type": "scout", "prompt": "locate x, prefix `ax`"}, tid="T3"),
            tool_use("a4", "Task", {"subagent_type": "scout", "prompt": "grep for foo"}, tid="T4"),
            tool_use("a5", "Agent", {"subagent_type": "implementer", "prompt": "do"}, tid="T5"),
            user("r1", [{"type": "tool_result", "tool_use_id": "T5", "content": "Failed to resolve base branch"}]),
            user("r2", [{"type": "tool_result", "tool_use_id": "T5",
                         "content": [{"type": "text", "text": "Failed to resolve base branch"}]}]),
        ])
        m = self.run_collect()
        self.assertEqual(m["improver_skill_runs"], 1)
        self.assertEqual(m["scout_messages"], 2)
        self.assertEqual(m["scout_messages_with_prefix"]["n"], 1)
        self.assertEqual(m["scout_messages_asking_grep"]["n"], 1)
        self.assertEqual(m["implementer_launch_failures"], 1)

    def test_bash_segments(self):
        self.assertEqual(bash_facts("cat f | grep x")["greps"], 0)
        self.assertEqual(bash_facts("grep -rn x src")["greps"], 1)
        self.assertEqual(bash_facts("cd a && grep x f; find . -name y | head\nrg z")["greps"], 3)
        f = bash_facts("xerj search 'q' --prefix ax && graphify query foo")
        self.assertTrue(f["index_search"])
        self.assertTrue(f["graphify"])
        self.assertTrue(bash_facts("xerj def Foo --prefix ax")["index_search"])
        self.assertFalse(bash_facts("xerj status --prefix ax")["index_search"])

    def test_scout_runs_from_meta(self):
        scout(self.proj, "s1", "a", "scout",
              ["xerj search q --prefix ax", "grep -rn x .", "cat f | grep y", "cat GRAPH_REPORT.md"])
        scout(self.proj, "s1", "b", "scout", ["find . -name x", "graphify path a b"])
        scout(self.proj, "s1", "c", "implementer", ["grep x ."])
        write(self.proj / "s1.jsonl", [user("u1", "typed")])
        m = self.run_collect()["scout_runs"]
        self.assertEqual(m["runs"], 2)
        self.assertEqual(m["runs_with_index_search"]["n"], 1)
        self.assertEqual(m["greps_mean"], 1.0)
        self.assertEqual(m["greps_median"], 1.0)
        self.assertEqual(m["runs_with_graphify"], 1)
        self.assertEqual(m["runs_reading_graph_report"], 1)

    def test_grep_glob_tools_count(self):
        f = self.proj / "s1" / "subagents" / "agent-a.jsonl"
        write(f, [tool_use("g1", "Grep", {"pattern": "x"}), tool_use("g2", "Glob", {"pattern": "*"})])
        f.with_suffix(".meta.json").write_text(json.dumps({"agentType": "scout"}))
        self.assertEqual(self.run_collect()["scout_runs"]["greps_mean"], 2.0)

    def test_date_filter_inclusive(self):
        write(self.proj / "s1.jsonl", [
            user("u1", "a", ts="2026-11-30T23:59:59Z"),
            user("u2", "b", ts="2026-12-01T00:00:00Z"),
            user("u3", "c", ts="2026-12-02T23:59:59Z"),
            user("u4", "d", ts="2026-12-03T00:00:00Z"),
        ])
        scout(self.proj, "s1", "old", "scout", ["grep x ."], ts="2026-11-01T00:00:00Z")
        scout(self.proj, "s1", "new", "scout", ["grep x ."], ts="2026-12-02T12:00:00Z")
        m = self.run_collect(since="2026-12-01", until="2026-12-02")
        self.assertEqual(m["typed_prompts"], 2)
        self.assertEqual(m["scout_runs"]["runs"], 1)


if __name__ == "__main__":
    unittest.main()
