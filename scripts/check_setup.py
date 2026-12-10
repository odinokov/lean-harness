#!/usr/bin/env python3
"""Check that the installed copies still match the guide (read-only).

The expected state comes from the guide's own files (assets/, scripts/, references/e-process.md).
Checks:
  hook-block  per project and hook: the XERJ block of the git hook matches assets/xerj-hook-block.sh
              (with <prefix> and <xerj> filled in, each as one consistent value) and the project prefix
  script      ~/.local/bin/xs and ~/.claude/hooks/scout-first-grep.py equal scripts/xs, scripts/scout_first_grep.py
  agents      each line of assets/agents/<name>.md is in ~/.claude/agents/<name>.md
  user-md     each bullet of assets/claude-md.user.md is a bullet of ~/.claude/CLAUDE.md
  size        the two CLAUDE.md templates fit the md_budget limits
  prime       .beads/PRIME.md equals the PRIME.md text of section E2 (references/e-process.md)
Projects: the paths in column 2 of "Onboarded projects" in <home>/.claude/lean-harness/setup-log.md,
plus each --project.

Usage:
  python3 check_setup.py [--home DIR] [--project DIR ...] [--exceptions FILE] [--json]

Each output line starts with ok, FAIL, excepted or "not checked", then the key of the finding.
The key of a template line is cut at 80 characters. Put a key on a line of the exceptions file
(default <home>/.claude/lean-harness/check-exceptions.txt, `#` starts a comment) to accept that FAIL.

Exit code: 0 if nothing fails, 1 if one item fails, 2 on a usage error.
Standard library only. The script reads files and runs read-only git calls. It does not run `claude`,
read settings.json files or use the network, and it changes nothing.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from md_budget import LIMIT_PROJECT, LIMIT_USER, read_lines  # noqa: E402

GUIDE = Path(__file__).resolve().parent.parent
HOOKS = ("post-commit", "post-merge", "post-checkout", "post-rewrite")
START, END = "# xerj-hook-start", "# xerj-hook-end"
# A prefix is one token. The path of xerj may hold anything but a double quote.
PLACEHOLDERS = {"<prefix>": ("p", r"[\w.\-]+"), "<xerj>": ("x", r'[^"\n]+')}
SHEBANGS = ("#!/bin/sh", "#!/bin/bash", "")
KEY_MAX = 80


def finding(status: str, key: str, detail: str = "") -> dict:
    return {"status": status, "key": key, "detail": detail}


def read(path: Path) -> str | None:
    try:  # newline="" keeps a CR visible: a CRLF hook breaks sh
        with open(path, encoding="utf-8", errors="replace", newline="") as handle:
            return handle.read()
    except OSError:
        return None


def short(text: str) -> str:
    return text[:KEY_MAX]


def norm(text: str) -> str:
    return " ".join(text.split())


def block_regex(asset: str) -> re.Pattern:
    """The asset as a regex: a placeholder is one group, and its later uses must repeat that value."""
    parts, seen = [], set()
    for tok in re.split("(<prefix>|<xerj>)", asset.rstrip("\n")):
        if tok not in PLACEHOLDERS:
            parts.append(re.escape(tok))
            continue
        name, pattern = PLACEHOLDERS[tok]
        parts.append(f"(?P={name})" if name in seen else f"(?P<{name}>{pattern})")
        seen.add(name)
    return re.compile("".join(parts))


def hooks_dir(project: Path) -> tuple[Path | None, str]:
    try:
        run = subprocess.run(["git", "-C", str(project), "rev-parse", "--git-path", "hooks"],
                             capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None, "git did not run"
    if run.returncode != 0:
        return None, "no git repository, or git refused"
    path = Path(run.stdout.strip())
    return (path if path.is_absolute() else project / path), ""


def instruction_prefix(project: Path) -> str | None:
    for name in ("CLAUDE.local.md", "CLAUDE.md"):  # the line form of assets/claude-md.project.md
        match = re.search(r"^- XERJ prefix:\s*`([\w.\-]+)`", read(project / name) or "", re.M)
        if match:
            return match.group(1)
    return None


def check_hook(text: str | None, rx: re.Pattern, want: str | None) -> tuple[str, str]:
    """Return (status, detail) of one hook file."""
    if text is None:
        return "FAIL", "hook file is missing"
    starts = list(re.finditer("^" + START, text, re.M))
    ends = list(re.finditer("^" + END, text, re.M))
    if not starts:
        if text.split("\n", 1)[0] not in SHEBANGS:
            return "not checked", "first line is not #!/bin/sh or #!/bin/bash; the installer skips this hook"
        return "FAIL", "no block"
    if len(starts) != 1 or len(ends) != 1 or starts[0].start() > ends[0].start():
        return "FAIL", f"markers: {len(starts)} start, {len(ends)} end (want one of each)"
    stop = text.find("\n", ends[0].start())
    match = rx.fullmatch(text[starts[0].start():len(text) if stop < 0 else stop])
    if not match:
        return "FAIL", "block differs from assets/xerj-hook-block.sh"
    if want and match.group("p") != want:
        return "FAIL", f"prefix {match.group('p')!r} differs from the instruction file ({want!r})"
    return "ok", ""


def check_project(project: Path, guide: Path, prime: str | None) -> list[dict]:
    if not project.is_dir():
        return [finding("not checked", f"hook-block {project}", "project folder is missing")]
    hdir, why = hooks_dir(project)
    asset = read(guide / "assets" / "xerj-hook-block.sh")
    if asset is None:
        return [finding("not checked", f"hook-block {project}", "assets/xerj-hook-block.sh is missing")]
    rx = block_regex(asset)
    want = instruction_prefix(project)
    out = []
    if want is None:
        out.append(finding("not checked", f"hook-prefix {project}", "no XERJ prefix line in the project instruction file"))
    for hook in HOOKS:
        key = f"hook-block {project}: {hook}"
        if hdir is None:
            out.append(finding("not checked", key, why))
        else:
            status, detail = check_hook(read(hdir / hook), rx, want)
            out.append(finding(status, key, detail))
    if (project / ".beads").is_dir():
        out.append(check_prime(project, prime))
    return out


def prime_text(guide: Path) -> str | None:
    """The one indented, bare fenced block in section E2, or None unless there is exactly one."""
    text = read(guide / "references" / "e-process.md")
    section = re.search(r"^## E2\..*?(?=^## |\Z)", text or "", re.M | re.S)
    blocks = re.findall(r"^( +)```[ \t]*\n(.*?)^\1```[ \t]*$", section.group(0), re.M | re.S) if section else []
    if len(blocks) != 1:
        return None
    indent, body = blocks[0]
    return "\n".join(line[len(indent):].rstrip() for line in body.splitlines()).strip()


def check_prime(project: Path, prime: str | None) -> dict:
    key = f"prime {project}"
    if prime is None:
        return finding("not checked", key, "no single PRIME.md block in section E2")
    text = read(project / ".beads" / "PRIME.md")
    if text is None:
        return finding("FAIL", key, ".beads/PRIME.md is missing")
    same = "\n".join(line.rstrip() for line in text.splitlines()).strip() == prime
    return finding("ok" if same else "FAIL", key, "" if same else ".beads/PRIME.md differs from E2")


def check_scripts(guide: Path, home: Path) -> list[dict]:
    pairs = [("scripts/xs", home / ".local" / "bin" / "xs"),
             ("scripts/scout_first_grep.py", home / ".claude" / "hooks" / "scout-first-grep.py")]
    out = []
    for source, target in pairs:
        key = f"script {target.name}"
        if not target.is_file():
            out.append(finding("not checked", key, "not installed"))
        elif target.read_bytes() == (guide / source).read_bytes():
            out.append(finding("ok", key))
        else:
            out.append(finding("FAIL", key, f"differs from {source}"))
    return out


def agent_parts(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    """(frontmatter fields as whole values, body paragraphs), all whitespace-collapsed."""
    fields: dict[str, str] = {}
    body = lines
    if lines and lines[0].strip() == "---" and "---" in [x.strip() for x in lines[1:]]:
        end = [x.strip() for x in lines[1:]].index("---") + 1
        key = None
        for line in lines[1:end]:
            top = re.match(r"([\w-]+):", line)
            key = top.group(1) if top else key
            if key:
                fields[key] = norm(fields.get(key, "") + " " + line)
        body = lines[end + 1:]
    paragraphs = [norm(p) for p in "\n".join(body).split("\n\n")]
    return fields, [p for p in paragraphs if p]


def check_agents(guide: Path, home: Path) -> list[dict]:
    """Fields must match as whole values. A body paragraph must occur in the installed body; order and extras pass."""
    templates = sorted((guide / "assets" / "agents").glob("*.md"))
    installed = home / ".claude" / "agents"
    out = []
    for template in templates:
        target = installed / template.name
        if not target.is_file():
            out.append(finding("not checked", f"agents/{template.name}", "not installed"))
            continue
        want_fields, want_body = agent_parts(read_lines(template))
        have_fields, have_body = agent_parts(read_lines(target))
        have_text = " ".join(have_body)
        missing = [v for k, v in want_fields.items() if have_fields.get(k) != v]
        missing += [p for p in want_body if p not in have_text]
        out += [finding("FAIL", f"agents/{template.name}: {short(m)}", "field or paragraph missing or changed")
                for m in missing]
        if not missing:
            out.append(finding("ok", f"agents/{template.name}"))
    names = {t.name for t in templates}
    out += [finding("not checked", f"agents/{p.name}", "no template file")
            for p in sorted(installed.glob("*.md")) if p.name not in names]
    return out


def bullets(lines: list[str]) -> list[str]:
    """Bullets of a markdown file; indented lines after a bullet join it. Whitespace collapses."""
    found, open_ = [], False
    for line in lines:
        if line.startswith("- "):
            found.append(line[2:])
            open_ = True
        elif open_ and line.strip() and line[0] in " \t":
            found[-1] += " " + line
        else:
            open_ = False  # a blank line, a heading or other text ends the bullet
    return [norm(b) for b in found]


def check_user_md(guide: Path, home: Path) -> list[dict]:
    target = home / ".claude" / "CLAUDE.md"
    if not target.is_file():
        return [finding("not checked", "claude-md.user.md", "~/.claude/CLAUDE.md is missing")]
    have = set(bullets(read_lines(target)))
    missing = [b for b in bullets(read_lines(guide / "assets" / "claude-md.user.md")) if b not in have]
    out = [finding("FAIL", f"claude-md.user.md: {short(b)}", "bullet missing or changed") for b in missing]
    return out or [finding("ok", "claude-md.user.md")]


def check_sizes(guide: Path) -> list[dict]:
    out = []
    for name, limit in (("claude-md.user.md", LIMIT_USER), ("claude-md.project.md", LIMIT_PROJECT)):
        count = len(read_lines(guide / "assets" / name))
        out.append(finding("ok" if count <= limit else "FAIL", f"size {name}", f"{count} of {limit} lines"))
    return out


def log_projects(home: Path) -> list[str]:
    """Column 2 of the table under `## Onboarded projects`."""
    paths, inside = [], False
    for line in read_lines(home / ".claude" / "lean-harness" / "setup-log.md"):
        if line.startswith("## "):
            inside = line.strip() == "## Onboarded projects"
        elif inside and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) > 1 and cells[1] and cells[1] != "Project path" and not set(cells[1]) <= set("-: "):
                paths.append(cells[1])
    return paths


def collect(guide: Path, home: Path, projects: list[str]) -> list[dict]:
    prime = prime_text(guide)
    out = check_sizes(guide) + check_scripts(guide, home) + check_agents(guide, home) + check_user_md(guide, home)
    for project in dict.fromkeys(log_projects(home) + projects):
        out += check_project(Path(project), guide, prime)
    return out


def apply_exceptions(findings: list[dict], exceptions: Path) -> None:
    text = read(exceptions) or ""
    keys = {line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")}
    for f in findings:
        if f["status"] == "FAIL" and f["key"] in keys:
            f["status"] = "excepted"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--home", default=str(Path.home()), help="home directory (default: your home)")
    parser.add_argument("--project", action="append", default=[], help="project root (repeatable)")
    parser.add_argument("--exceptions", help="exceptions file (default: <home>/.claude/lean-harness/check-exceptions.txt)")
    parser.add_argument("--json", action="store_true", help="print the findings as JSON")
    args = parser.parse_args(argv)

    home = Path(args.home)
    if not home.is_dir():
        print(f"error: {home} is not a directory", file=sys.stderr)
        return 2
    findings = collect(GUIDE, home, args.project)
    apply_exceptions(findings, Path(args.exceptions) if args.exceptions
                     else home / ".claude" / "lean-harness" / "check-exceptions.txt")
    failed = any(f["status"] == "FAIL" for f in findings)
    if args.json:
        print(json.dumps({"ok": not failed, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"{f['status']:<11} {f['key']}" + (f" ({f['detail']})" if f["detail"] else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
