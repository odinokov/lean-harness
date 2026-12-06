# Changelog

All notable changes to this guide are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/).
This project does not use version numbers yet.

The history before 2026-11-25 is squashed into `0a31353`, the first public version.

## [Unreleased]

### Added

- `scripts/harness_metrics.py` measures harness tool use from Claude Code transcripts, with stable metric definitions for a baseline (28e9c46, bc02986).
- `scripts/xs`, a wrapper for XERJ search, and a scout first-grep hook: scout searches the index before it greps. The hook fails open with a timeout and covers Grep and Glob (4e828be, e187d03).
- The XERJ git hook retries once with `--fresh` after `reason=stale-resume-plan` and writes timestamped log lines (fbb46ba).
- XERJ runs as a systemd user service where available. Setup starts it by hand elsewhere (8c49fa9, a442d2f).
- A path for folders without git: the index is kept, the git hooks and commits are skipped, and git-only checks are marked `(git)` (8c49fa9, 76201b1).
- Part 2 checks an already onboarded project instead of running again (2dda8c5).
- The project instruction file is `CLAUDE.md` or `CLAUDE.local.md`. It applies to every Part 2 step (2dda8c5, da26064).
- Rule 7 approvals for `Bash(xs:*)` and `Bash(xs *)` (884d937).
- Run times for hooks and the quiet command forms, a bash version check, and a check of the loop exit code (7af6a3a, 3d83fbc).
- Setup-log gets a prerequisites row. The README gets a "Before you start" block (4958d02, 76201b1).

### Changed

- Onboarding stops on tracked changes. It commits only the Markdown files it changes, and plan approval is the instruction to commit (rule 9) (884d937).
- Rules 6, 7, 9, 10 and 12 are rewritten. The guide has an approval gate, phase checks, a service check and an index timeout with retry (e2a2286).
- The scout template searches the index first. The templates have follow-up, vault-write and prompt-improver lines, and the advisor is in web-researcher (4e828be, 320ce3e).
- Verify uses `bm project list --json`. Hook installation is safer: it was tested with a space in the path (2dda8c5, a442d2f).
- The README matches the guide. It no longer claims a token saving, because none is measured yet (4958d02, 884d937).

### Fixed

- Beads dependency direction: the PRIME.md template and E2 now say `bd dep add <blocked> <blocker>` (2dda8c5).
- `xs` without git exits correctly in a subfolder, and the scout hook behavior without git is stated (1dfa07d, 2dda8c5).
- The no-git path skips Beads, because `bd init` runs `git init` itself (3faf5f5).
- `harness_metrics.py` counts queued notifications and interrupted prompts correctly (47b5371).
- Scout restore step, XERJ service wording, `PATH` remedy and the hook-log wait in the tests (22e6d0d, 76201b1).

### Removed

- Graph query commands in the scout template (2d6cac9).
- Unsourced facts. Tool facts now carry a source and a read date in `references/sources.md` (2dda8c5, a442d2f).

[Unreleased]: https://github.com/odinokov/lean-harness/compare/0a31353...HEAD
