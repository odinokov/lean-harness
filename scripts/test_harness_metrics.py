"""Tests of harness_metrics.py on synthetic transcripts in a temp dir.
Run from the repo root: python3 scripts/test_harness_metrics.py (exit 0 when all pass)."""

import contextlib
import datetime as dt
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_metrics import ASKS_GREP, bash_facts, collect, main, parse_args, stale_indexes  # noqa: E402

DAY = "2026-12-01T10:00:00.000Z"
FAIL = "Failed to resolve base branch"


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
            # the hook fires again after a tool result of the same turn: one turn, one injection
            user("u4", "typed again", promptId="P4"),
            hook("h4", "u4"),
            user("r4", [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}], parentUuid="h4"),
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
            user("r1", [{"type": "tool_result", "tool_use_id": "T5", "is_error": True, "content": "Failed to resolve base branch"}]),
            user("r2", [{"type": "tool_result", "tool_use_id": "T5", "is_error": True,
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
        m = self.run_collect(since="2026-12-01", until="2026-12-02", tz=dt.timezone.utc)
        self.assertEqual(m["typed_prompts"], 2)
        self.assertEqual(m["scout_runs"]["runs"], 1)

    def test_date_uses_the_zone(self):
        write(self.proj / "s1.jsonl", [user("u1", "a", ts="2026-12-01T20:00:00Z")])  # 12-02 at +08:00
        plus8 = dt.timezone(dt.timedelta(hours=8))
        self.assertEqual(self.run_collect(since="2026-12-02", until="2026-12-02", tz=plus8)["typed_prompts"], 1)
        self.assertEqual(self.run_collect(since="2026-12-01", until="2026-12-01", tz=plus8)["typed_prompts"], 0)

    def test_no_timestamp_kept_without_filter(self):
        rec = user("u1", "a")
        del rec["timestamp"]
        write(self.proj / "s1.jsonl", [rec])
        self.assertEqual(self.run_collect()["typed_prompts"], 1)
        self.assertEqual(self.run_collect(since="2026-12-01", tz=dt.timezone.utc)["typed_prompts"], 0)

    def test_bad_dates_exit_2(self):
        for argv in (["--since", "2026-1-5"], ["--until", "x"],
                     ["--since", "20261206"], ["--until", "2026-W49-7"], ["--since", "2026-12-02", "--until", "2026-12-01"],
                     ["--tz", "Nowhere/City"]):
            with self.assertRaises(SystemExit) as cm, contextlib.redirect_stderr(io.StringIO()):
                parse_args(argv)
            self.assertEqual(cm.exception.code, 2)
        self.assertEqual(parse_args(["--since", "2026-12-01", "--tz", "UTC"]).since, "2026-12-01")

    def test_subagent_file_with_same_id_counts_once(self):
        scout(self.proj, "s1", "dup", "scout", ["grep x ."])
        scout(self.proj, "s2", "dup", "scout", ["grep x ."])
        self.assertEqual(self.run_collect()["scout_runs"]["runs"], 1)

    def test_typed_prompt_rules(self):
        write(self.proj / "s1.jsonl", [
            user("u1", "plain"),
            user("u2", '\n\n<pasted_content id="a">\ntext'),
            user("u3", [{"type": "text", "text": "hello"}]),
            user("u4", [{"type": "text", "text": "x"}, {"type": "image", "source": {}}]),
            user("u5", "meta text", isMeta=True),
            user("u6", "summary", isCompactSummary=True),
            user("u7", "<local-command-caveat>x</local-command-caveat>"),
            user("u8", "<command-name>/x</command-name>"),
            user("u9", "<local-command-stdout>x</local-command-stdout>"),
            user("u10", "<task-notification>x"),
            user("u11", [{"type": "tool_result", "tool_use_id": "a", "content": "ok"}]),
        ])
        m = self.run_collect()
        self.assertEqual(m["typed_prompts"], 3)
        self.assertEqual(m["notification_turns"], 1)

    def test_same_user_uuid_in_two_files_counts_once(self):
        write(self.proj / "s1.jsonl", [user("u1", "a")])
        write(self.proj / "s2.jsonl", [user("u1", "a"), user("u2", "b")])
        self.assertEqual(self.run_collect()["typed_prompts"], 2)

    def test_hooks_without_prompt_id_count_once_per_turn(self):
        tr = [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}]
        write(self.proj / "s1.jsonl", [
            user("u1", "typed"), hook("h1", "u1"),
            {**tool_use("a1", "Bash", {"command": "ls"}), "parentUuid": "h1"},
            {**user("r1", tr), "parentUuid": "a1"}, hook("h2", "r1"),
            hook("h3", "nowhere"),  # no resolvable turn
            {"type": "attachment", "uuid": "q1", "timestamp": DAY,
             "attachment": {"type": "queued_command", "prompt": "<task-notification>x"}},
        ])
        m = self.run_collect()
        self.assertEqual(m["prompt_improver_injections"], 2)
        self.assertEqual(m["hook_records_without_turn"], 1)
        self.assertEqual(m["notification_turns"], 1)

    def test_failure_only_for_agent_tool_results(self):
        def fail(uuid, tid, **kw):
            return user(uuid, [{"type": "tool_result", "tool_use_id": tid, "content": FAIL, **kw}])

        write(self.proj / "s1.jsonl", [
            tool_use("a1", "Agent", {"subagent_type": "implementer", "prompt": "x"}, tid="A"),
            tool_use("a2", "Read", {"file_path": "/x"}, tid="R"),
            tool_use("a3", "Agent", {"subagent_type": "scout", "prompt": "x"}, tid="S"),
            fail("r1", "R", is_error=True),  # not an Agent call
            fail("r2", "S", is_error=True),  # not an implementer
            fail("r3", "A"),  # a report that quotes the phrase, no error flag
            fail("r4", "A", is_error=True),
        ])
        self.assertEqual(self.run_collect()["implementer_launch_failures"], 1)

    def test_queued_notifications_are_their_own_turns(self):
        def queued(uuid, parent, text):
            return {"type": "attachment", "uuid": uuid, "parentUuid": parent, "timestamp": DAY,
                    "attachment": {"type": "queued_command", "prompt": text}}

        n1, n2 = "<task-notification>\n<task-id>t1</task-id>", "<task-notification>\n<task-id>t1</task-id> again"
        write(self.proj / "s1.jsonl", [
            user("u1", "typed"), hook("h1", "u1"),
            queued("q1", "h1", n1), hook("h2", "q1"), hook("h2b", "q1"),  # the same turn twice
            queued("q2", "h2", n2), hook("h3", "q2"),  # same task id, other text
            user("u2", n1, parentUuid="h3"),  # the user record of a notification already seen
        ])
        m = self.run_collect()
        self.assertEqual(m["prompt_improver_injections"], 3)
        self.assertEqual(m["injections_on_notification_turns"], 2)
        self.assertEqual(m["injections_on_typed_prompts"], 1)
        self.assertEqual(m["notification_turns"], 2)

    def test_interrupted_prompts_are_not_typed(self):
        write(self.proj / "s1.jsonl", [
            user("u1", "[Request interrupted by user]"),
            user("u2", [{"type": "text", "text": "[Request interrupted by user for tool use]"}]),
            user("u3", "real"),
        ])
        self.assertEqual(self.run_collect()["typed_prompts"], 1)

    def test_shell_keywords_and_shells(self):
        def n(cmd):
            return bash_facts(cmd)["greps"]

        self.assertEqual(n("for f in a b; do grep y $f; done"), 1)
        self.assertEqual(n("if grep -q x f; then rg y; else find . ; fi"), 3)
        self.assertEqual(n("while read l; do rg x; done"), 1)
        self.assertEqual(n("! grep x f"), 1)
        self.assertEqual(n("{ grep x f; }"), 1)
        self.assertEqual(n("bash -lc 'grep x .'"), 1)
        self.assertEqual(n("echo $((1 << 2)); grep x f"), 1)
        self.assertEqual(n("grep x <<< 'find me'"), 1)
        self.assertTrue(bash_facts("xerj --prefix ax search q")["index_search"])
        self.assertFalse(bash_facts("xerj --prefix search status")["index_search"])

    def test_scout_run_without_first_timestamp(self):
        f = self.proj / "s1" / "subagents" / "agent-a.jsonl"
        first = tool_use("g0", "Grep", {"pattern": "x"})
        del first["timestamp"]
        write(f, [first, tool_use("g1", "Read", {"file_path": "/r/GRAPH_REPORT.md"})])
        f.with_suffix(".meta.json").write_text(json.dumps({"agentType": "scout"}))
        m = self.run_collect(since="2026-12-01", until="2026-12-01", tz=dt.timezone.utc)["scout_runs"]
        self.assertEqual((m["runs"], m["greps_mean"], m["runs_reading_graph_report"]), (1, 1.0, 1))

    def test_main_json(self):
        write(self.proj / "s1.jsonl", [user("u1", "typed")])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["--projects-dir", str(self.root), "--json", "--tz", "UTC", "--since", "2026-12-01"])
        self.assertEqual(json.loads(out.getvalue())["typed_prompts"], 1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["--projects-dir", str(self.root), "--tz", "UTC"])
        self.assertRegex(out.getvalue(), r"typed_prompts\s+1\n")

    def test_asks_grep_regex(self):
        for text in ("use grep", "Do not grep", "run rg foo", "find . -name x", "run `find`", "find src/ for it"):
            self.assertTrue(ASKS_GREP.search(text), text)
        for text in ("find where Foo is defined", "Find the cause", "no search tools"):
            self.assertFalse(ASKS_GREP.search(text), text)

    def test_parser_pinned_behaviour(self):
        def n(cmd):
            return bash_facts(cmd)["greps"]

        self.assertEqual(n("cat <<EOF\nfind the cause\ngrep is slow\nEOF"), 0)
        self.assertEqual(n("git commit -m 'one\nfind two\ngrep three'"), 0)
        self.assertEqual(n('echo "done; grep x"'), 0)
        self.assertEqual(n("bash -c 'grep -rn x .'"), 1)
        self.assertEqual(n("git ls-files | xargs grep foo"), 1)
        self.assertEqual(n("xargs -I {} grep x {}"), 1)
        self.assertEqual(n("echo $(grep x f)"), 1)
        self.assertEqual(n("n=`grep -c x f`"), 1)
        self.assertEqual(n("(grep x f)"), 1)
        self.assertEqual(n("LC_ALL=C grep x f"), 1)
        self.assertEqual(n("timeout 60 grep x f"), 1)
        self.assertEqual(n("time nice -n 5 env A=1 sudo grep x f"), 1)
        self.assertEqual(n("foo |& grep x"), 0)
        self.assertEqual(n("git grep foo"), 1)
        self.assertEqual(n("git -C d grep foo"), 1)
        self.assertEqual(n("grep a f & grep b g"), 2)
        self.assertEqual(n("grep a f 2>&1 | head"), 1)
        self.assertEqual(n("ls | grep x; grep y z"), 1)
        self.assertEqual(n("find . -exec grep x {} +"), 1)

    def test_index_search_wrappers(self):
        for cmd in ("timeout 60 xerj search q", "XERJ_X=1 xerj def Foo", "/usr/local/bin/xerj search q",
                    "xerj --insecure search q --prefix ax", "bash -c 'xerj def A'"):
            self.assertTrue(bash_facts(cmd)["index_search"], cmd)

    def test_xs_counts_as_index_search_except_prefix(self):
        for cmd in ('xs "q"', "xs -d Foo", "xs -k 3 q", "cd d && xs q", "/home/u/.local/bin/xs q"):
            self.assertTrue(bash_facts(cmd)["index_search"], cmd)
        for cmd in ("xs --prefix", "cd d && xs --prefix", "xs", "xsltproc a b", "echo xs q"):
            self.assertFalse(bash_facts(cmd)["index_search"], cmd)

    def test_stale_indexes_reads_the_md_budget_files(self):
        with tempfile.TemporaryDirectory() as d:
            stub = Path(d, "bin", "xerj")
            stub.parent.mkdir()
            stub.write_text("#!/bin/sh\necho 'verdict: fresh'\n")
            stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
            Path(d, "p", ".claude").mkdir(parents=True)
            Path(d, "p", ".claude", "CLAUDE.md").write_text("- XERJ prefix: `zz`\n")
            old = os.environ["PATH"]
            os.environ["PATH"] = str(stub.parent) + os.pathsep + old
            try:
                self.assertEqual(stale_indexes(d), {"zz": "fresh"})
            finally:
                os.environ["PATH"] = old


if __name__ == "__main__":
    unittest.main()
