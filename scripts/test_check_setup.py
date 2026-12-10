"""Cases of check_setup.py: each check has a clean fixture and a deliberate violation.
Temp dirs only. The expected state is read from the guide, so a clean fixture is built from its files.
Run from the repo root: python3 scripts/test_check_setup.py (exit 0 when all cases pass)."""

import contextlib
import functools
import io
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_setup as cs  # noqa: E402

GUIDE = cs.GUIDE
ASSET = (GUIDE / "assets" / "xerj-hook-block.sh").read_text()


def render(prefix="zz", xerj="/opt/my bin/xerj", text=ASSET):
    return text.replace("<prefix>", prefix).replace("<xerj>", xerj)


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cs.main(list(argv))
    return code, out.getvalue()


def make_home(root: Path) -> Path:
    """A home whose installed copies equal the guide files."""
    home = root / "home"
    for sub in (".local/bin", ".claude/hooks", ".claude/agents", ".claude/lean-harness"):
        (home / sub).mkdir(parents=True)
    shutil.copy(GUIDE / "scripts" / "xs", home / ".local/bin/xs")
    shutil.copy(GUIDE / "scripts" / "scout_first_grep.py", home / ".claude/hooks/scout-first-grep.py")
    for agent in (GUIDE / "assets" / "agents").glob("*.md"):
        shutil.copy(agent, home / ".claude/agents" / agent.name)
    shutil.copy(GUIDE / "assets" / "claude-md.user.md", home / ".claude/CLAUDE.md")
    return home


def make_project(root: Path, name="proj", block=None, prefix="zz", shebang="#!/bin/sh\n", beads=False) -> Path:
    project = root / name
    project.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    (project / "CLAUDE.local.md").write_text(f"- XERJ prefix: `{prefix}`\n")
    for hook in cs.HOOKS:
        (project / ".git/hooks" / hook).write_text(shebang + (block if block is not None else render(prefix)))
    if beads:
        (project / ".beads").mkdir()
        (project / ".beads/PRIME.md").write_text(cs.prime_text(GUIDE) + "\n")
    return project


def status_of(out: str, needle: str) -> list[str]:
    """The statuses of the output lines that hold needle."""
    return [line.split(" ", 1)[0] if not line.startswith("not checked") else "not checked"
            for line in out.splitlines() if needle in line]


def fixture(fn):
    @functools.wraps(fn)
    def wrapped():
        with tempfile.TemporaryDirectory() as tmp:
            return fn(Path(tmp))
    return wrapped


@fixture
def clean_everything(root):
    home = make_home(root)
    project = make_project(root, beads=True)
    code, out = run("--home", str(home), "--project", str(project))
    return code == 0 and "FAIL" not in out and status_of(out, "hook-block").count("ok") == 4


@fixture
def hook_without_timeout_fails(root):
    home = make_home(root)
    project = make_project(root, block=render().replace("timeout 60 ", ""))
    code, out = run("--home", str(home), "--project", str(project))
    return code == 1 and status_of(out, "hook-block").count("FAIL") == 4


@fixture
def any_prefix_and_xerj_pass(root):
    home = make_home(root)
    project = make_project(root, prefix="a-b.9", block=render("a-b.9", "/x y/z/xerj"))
    return run("--home", str(home), "--project", str(project))[0] == 0


@fixture
def inconsistent_prefix_fails(root):
    block = render().replace("status --prefix zz", "status --prefix other", 1)
    project = make_project(root, block=block)
    code, out = run("--home", str(make_home(root)), "--project", str(project))
    return code == 1 and "FAIL" in out


@fixture
def prefix_differs_from_instruction_file(root):
    project = make_project(root, prefix="zz", block=render("qq"))
    (project / "CLAUDE.local.md").write_text("- XERJ prefix: `zz`\n")
    code, out = run("--home", str(make_home(root)), "--project", str(project))
    return code == 1 and "differs from the instruction file" in out


@fixture
def node_hook_is_not_checked(root):
    project = make_project(root)
    (project / ".git/hooks/post-merge").write_text("#!/usr/bin/env node\nconsole.log(1)\n")
    code, out = run("--home", str(make_home(root)), "--project", str(project))
    return code == 0 and status_of(out, "post-merge") == ["not checked"]


@fixture
def missing_or_blockless_hook_fails(root):
    project = make_project(root)
    (project / ".git/hooks/post-merge").unlink()
    (project / ".git/hooks/post-commit").write_text("#!/bin/sh\necho hi\n")
    code, out = run("--home", str(make_home(root)), "--project", str(project))
    return code == 1 and status_of(out, "post-merge") == ["FAIL"] and status_of(out, "post-commit") == ["FAIL"]


@fixture
def double_block_fails(root):
    project = make_project(root, block=render() + render())
    return run("--home", str(make_home(root)), "--project", str(project))[0] == 1


@fixture
def no_git_and_missing_folder_not_checked(root):
    (root / "plain").mkdir()
    code, out = run("--home", str(make_home(root)), "--project", str(root / "plain"), "--project", str(root / "gone"))
    return code == 0 and status_of(out, f"hook-block {root}/plain") == ["not checked"] * 4 and status_of(out, "gone") == ["not checked"]


@fixture
def scripts_check(root):
    home = make_home(root)
    (home / ".local/bin/xs").write_text("old\n")
    (home / ".claude/hooks/scout-first-grep.py").unlink()
    code, out = run("--home", str(home))
    return code == 1 and status_of(out, "script xs") == ["FAIL"] and status_of(out, "script scout") == ["not checked"]


@fixture
def agents_check(root):
    home = make_home(root)
    agent = home / ".claude/agents/scout.md"
    lines = agent.read_text().splitlines()
    changed = lines[1]
    agent.write_text("\n".join([lines[0], changed + " changed", *lines[2:]]) + "\n")
    (home / ".claude/agents/extra.md").write_text("x\n")
    code, out = run("--home", str(home))
    return (code == 1 and f"FAIL        agents/scout.md: {changed[:80]}" in out
            and status_of(out, "agents/extra.md") == ["not checked"])


@fixture
def user_md_check(root):
    home = make_home(root)
    target = home / ".claude/CLAUDE.md"
    text = target.read_text()
    code_ok = run("--home", str(home))[0] == 0
    first = [line for line in text.splitlines() if line.startswith("- ")][0]
    target.write_text(text.replace(first, "- an extra bullet", 1) + "- another extra\n")
    code, out = run("--home", str(home))
    return code_ok and code == 1 and f"claude-md.user.md: {first[2:82]}" in out


@fixture
def user_md_rewrapped_bullet_passes(root):
    home = make_home(root)
    target = home / ".claude/CLAUDE.md"
    joined = target.read_text().replace("\n  ", " ")
    target.write_text(joined)
    return joined != (GUIDE / "assets" / "claude-md.user.md").read_text() and run("--home", str(home))[0] == 0


@fixture
def size_check(root):
    guide = root / "guide"
    shutil.copytree(GUIDE / "assets", guide / "assets")
    ok = [f["status"] for f in cs.check_sizes(guide)] == ["ok", "ok"]
    (guide / "assets/claude-md.user.md").write_text("x\n" * (cs.LIMIT_USER + 1))
    return ok and cs.check_sizes(guide)[0]["status"] == "FAIL"


@fixture
def prime_check(root):
    home = make_home(root)
    project = make_project(root, beads=True)
    ok = status_of(run("--home", str(home), "--project", str(project))[1], "prime") == ["ok"]
    (project / ".beads/PRIME.md").write_text("old text\n")
    bad = status_of(run("--home", str(home), "--project", str(project))[1], "prime") == ["FAIL"]
    guide = root / "guide"
    (guide / "references").mkdir(parents=True)
    (guide / "references/e-process.md").write_text("## E2. x\n\n    ```\n    a\n    ```\n    ```\n    b\n    ```\n")
    return ok and bad and cs.prime_text(guide) is None and cs.prime_text(GUIDE) is not None


@fixture
def exception_turns_fail_into_excepted(root):
    home = make_home(root)
    (home / ".local/bin/xs").write_text("old\n")
    code, out = run("--home", str(home))
    exceptions = root / "ex.txt"
    exceptions.write_text("# comment\nscript xs\n")
    code2, out2 = run("--home", str(home), "--exceptions", str(exceptions))
    return code == 1 and code2 == 0 and status_of(out2, "script xs") == ["excepted"]


@fixture
def missing_log_and_log_projects(root):
    home = make_home(root)
    missing_ok = run("--home", str(home))[0] == 0  # no setup log: no crash
    project = make_project(root)
    (home / ".claude/lean-harness/setup-log.md").write_text(
        f"## Onboarded projects\n\n| Date | Project path | Done | Skipped |\n| --- | --- | --- | --- |\n"
        f"| 2026-12-10 | {project} | x | |\n| 2026-12-11 | {project} | y | |\n| 2026-12-11 | {root}/gone | y | |\n\n"
        "## Other\n\n| a | /not/a/project | b |\n")
    code, out = run("--home", str(home))
    return (missing_ok and code == 0 and status_of(out, "hook-block").count("ok") == 4
            and status_of(out, "gone") == ["not checked"] and "/not/a/project" not in out)


@fixture
def inconsistent_placeholders_fail(root):
    home = make_home(root)
    later_prefix = make_project(root, "a", prefix="zz", block=render().replace("autoindex --prefix zz", "autoindex --prefix yy", 1))
    xerj = make_project(root, "b", block=render().replace('timeout 1800 "/opt/my bin/xerj"', 'timeout 1800 "/other/xerj"'))
    return all(run("--home", str(home), "--project", str(p))[0] == 1 for p in (later_prefix, xerj))


@fixture
def crlf_hook_fails(root):
    project = make_project(root)
    for hook in cs.HOOKS:
        path = project / ".git/hooks" / hook
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    code, out = run("--home", str(make_home(root)), "--project", str(project))
    return code == 1 and "not checked" not in status_of(out, "hook-block")


@fixture
def midline_marker_does_not_pass(root):
    project = make_project(root, block=render().replace("# xerj-hook-start", "echo hi # xerj-hook-start", 1))
    tail = make_project(root, "t", block=render().replace("# xerj-hook-end", "# xerj-hook-end extra"))
    home = str(make_home(root))
    return all(run("--home", home, "--project", str(p))[0] == 1 for p in (project, tail))


@fixture
def prefix_line_lookup(root):
    home = str(make_home(root))
    both = make_project(root, "both", prefix="zz")
    (both / "CLAUDE.local.md").write_text("no prefix line here\n")
    (both / "CLAUDE.md").write_text("- XERJ prefix: `other`\n")
    prose = make_project(root, "prose")
    (prose / "CLAUDE.local.md").write_text("The XERJ prefix of this project is zz\n")
    none = make_project(root, "none")
    (none / "CLAUDE.local.md").unlink()
    c1, o1 = run("--home", home, "--project", str(both))
    c2, o2 = run("--home", home, "--project", str(prose))
    c3, o3 = run("--home", home, "--project", str(none))
    return (c1 == 1 and "differs from the instruction file" in o1
            and c2 == 0 and status_of(o2, "hook-prefix") == ["not checked"]
            and c3 == 0 and status_of(o3, "hook-prefix") == ["not checked"])


@fixture
def agent_rewrap_passes_and_field_change_fails(root):
    home = make_home(root)
    agent = home / ".claude/agents/reviewer.md"
    lines = agent.read_text().splitlines()
    body = "\n".join(lines).replace("Obey CLAUDE.md.\nThe task", "Obey CLAUDE.md. The task")
    agent.write_text(body + "\n")
    ok = run("--home", str(home))[0] == 0 and body != "\n".join(lines)
    agent.write_text(body.replace("tools: Read, Grep, Glob, Bash, Write", "tools: Read") + "\n")
    code, out = run("--home", str(home))
    return ok and code == 1 and out.count("FAIL        agents/reviewer.md: tools: Read, Grep") == 1


@fixture
def project_size_and_scout_script_fail(root):
    guide = root / "guide"
    shutil.copytree(GUIDE / "assets", guide / "assets")
    (guide / "assets/claude-md.project.md").write_text("x\n" * (cs.LIMIT_PROJECT + 1))
    home = make_home(root)
    (home / ".claude/hooks/scout-first-grep.py").write_text("old\n")
    code, out = run("--home", str(home))
    return (cs.check_sizes(guide)[1]["status"] == "FAIL" and code == 1
            and status_of(out, "script scout-first-grep.py") == ["FAIL"])


@fixture
def exception_matches_exact_key_and_only_fail(root):
    home = make_home(root)
    (home / ".local/bin/xs").write_text("old\n")
    (home / ".claude/agents/extra.md").write_text("x\n")
    exceptions = root / "ex.txt"
    exceptions.write_text("script\nscript scout-first-grep.py\nsize claude-md.user.md\nagents/extra.md\n")
    code, out = run("--home", str(home), "--exceptions", str(exceptions))
    return (code == 1 and status_of(out, "script xs") == ["FAIL"]
            and status_of(out, "script scout-first-grep.py") == ["ok"]
            and status_of(out, "size claude-md.user.md") == ["ok"]
            and status_of(out, "agents/extra.md") == ["not checked"])


@fixture
def agent_body_word_change_fails(root):
    home = make_home(root)
    agent = home / ".claude/agents/reviewer.md"
    text = agent.read_text()
    agent.write_text(text.replace("Review only the diff", "Review only the patch"))
    code, out = run("--home", str(home))
    return text != agent.read_text() and code == 1 and out.count("FAIL        agents/reviewer.md: Review only the diff") == 1


@fixture
def usage_error(root):
    return run("--home", str(root / "no-such-dir"))[0] == 2


CASES = [(fn.__name__.replace("_", " "), fn) for fn in [
    clean_everything, hook_without_timeout_fails, any_prefix_and_xerj_pass, inconsistent_prefix_fails,
    prefix_differs_from_instruction_file, node_hook_is_not_checked, missing_or_blockless_hook_fails,
    double_block_fails, no_git_and_missing_folder_not_checked, scripts_check, agents_check, user_md_check,
    user_md_rewrapped_bullet_passes, size_check, prime_check, exception_turns_fail_into_excepted, missing_log_and_log_projects, usage_error, inconsistent_placeholders_fail, crlf_hook_fails,
    midline_marker_does_not_pass, prefix_line_lookup, agent_rewrap_passes_and_field_change_fails,
    project_size_and_scout_script_fail, exception_matches_exact_key_and_only_fail,
    agent_body_word_change_fails]]


def main() -> int:
    failed = 0
    for name, case in CASES:
        try:
            ok = case()
        except Exception as error:  # a crash is a failed case
            ok = False
            print(f"error in {name}: {error!r}")
        if not ok:
            failed += 1
            print(f"FAIL {name}")
    print(f"{len(CASES) - failed} of {len(CASES)} cases passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
