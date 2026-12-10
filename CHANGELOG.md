# Changelog

All notable changes to this guide are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/).
This project does not use version numbers yet.

The history before 2026-11-25 is squashed into `0a31353`, the first public version.

## [Unreleased]

### Added

- Add `scripts/check_setup.py`, a read-only check of installed hooks, scripts, agents and the user instruction file against the guide, with an exceptions file (6cbff66).
- Add the auto memory test (Claude Code 2.1.337) to `references/sources.md` as the source of the F2 sentence; the vault-folder half is not tested (b10db27).
- Add `scripts/harness_metrics.py`, which measures harness tool use from Claude Code transcripts, with stable metric definitions for a baseline (28e9c46, bc02986).
- Add `scripts/xs`, a wrapper for XERJ search, and a scout first-grep hook: scout searches the index before it greps. The hook fails open with a timeout, covers Grep and Glob, and `xs` checks its usage (4e828be, e187d03).
- Add a `--fresh` retry to the XERJ git hook after `reason=stale-resume-plan`, with timestamped log lines (fbb46ba).
- Add the XERJ systemd user service model, with a manual start where systemd is missing (8c49fa9, a442d2f).
- Add a path for folders without git: the index is kept, the git hooks and commits are skipped, and git-only checks are marked `(git)` (8c49fa9, 76201b1, 9c10d99).
- Add checks for an already onboarded project in Part 2, instead of a re-run (2dda8c5).
- Add the project instruction file, `CLAUDE.md` or `CLAUDE.local.md`, to every Part 2 step (2dda8c5, da26064).
- Add the `Bash(xs:*)` and `Bash(xs *)` approvals to the rule 7 permissions (a442d2f, 884d937).
- Add run times for hooks and the quiet command forms, a bash version check and a loop exit code check (7af6a3a, 3d83fbc, 9c10d99).
- Add a prerequisites row to the setup log and a "Before you start" block to the README (4958d02, 76201b1).

### Changed

- Move the XERJ hook block of C2 to `assets/xerj-hook-block.sh`: the installer reads it from the guide, so a saved copy cannot drift (tested 2026-12-10; ea4b7cd).
- Offer delegation instead of a mandate: the orchestrator reads a known file and runs one short non-search command itself, and gives work to a subagent when it would fill the context or can run in parallel (`assets/claude-md.user.md`, D1). An installed `~/.claude/CLAUDE.md` keeps the old line until you change it.
- Stop the review loop of E1, step 10 after three rejections and ask the user. A merge conflict and a failed verification count as rejections.
- Cut duplicates in E1, the E1 nudge table and `assets/delegation-message.txt`: one brain-writer step, one one-writer reason, merged nudge rows, a pointer to D2 for the Explore ban (feb6526, 0aca9e0, c3f7d4c).
- Fix the guide for a declined project instruction file (`<project>` is read from the setup log), the "not testable now" check, the test files in the Scripts section and the source of the md_budget root directory (d36c518).
- Fix the memory folder rule in `references/f-memory.md`: with a declined project instruction file, `<project>` is read from the setup log, else it is the folder name of the project root, and a duplicate folder name needs a unique name (b441ad8, b0e815e).
- Run the `/memory` check of SETUP.md Part 2 only when the project instruction file was made or changed (197f701).
- Change onboarding to stop on tracked changes and commit only the Markdown files it changes. Plan approval is the instruction to commit (rule 9) (e2a2286, 884d937).
- Rewrite rules 6, 7, 9, 10 and 12. Add an approval gate, phase checks, a service check and an index timeout with retry (e2a2286).
- Change the scout template to search the index first. Add follow-up, vault-write and prompt-improver lines to the templates (4e828be, 320ce3e).
- Change the guide so that tool facts carry a source and a read date in `references/sources.md`, and drop unverified claims (a442d2f, 2dda8c5).
- Document that `xs` without git uses the current folder as the root, and in a subfolder exits 4 and allows grep (1dfa07d, 2dda8c5, 9c10d99).
- Change `xerj status` checks to pass `--prefix`, and replace the hook run time with measured values (9c10d99).
- Change the README to match the guide and drop the token saving claim, because none is measured yet (4958d02, 884d937).
- Split long functions in the scripts; behavior unchanged (4435af5, ed444d2, 8257aa0, ca0475d).
- Reword the README routing line in `assets/claude-md.user.md` and the README table: the task asks for the list of changes before the edit (4bce308).

### Fixed

- Fix `references/c-navigation.md`: the XERJ release asset is picked by `uname -m`, the first-commit test claim is narrowed to a code file, and the unsourced rebuild time is removed (4bc75eb, 7881013, d37f525). Fix `references/d-delegation.md`: the Grep and Glob rule is conditional on the tool list (7330da6, 3384051). The XERJ release asset names are sourced in `references/sources.md` (6072d38).
- Fix the vault path in `brain-writer`, `scout` and F3: Write and Read do not expand `$OBSIDIAN_VAULT_PATH`, so the agents read it with `printenv` and give the tools the absolute path (2ddefd3, 9848656).
- Fix `scripts/scout_first_grep.py`: a `command` that is not a string, a payload that is not a JSON object, or a `cwd` that is not a string no longer crashes the hook (a9be484, f935c1d).
- Fix `md_budget.py`: it now counts `/CLAUDE.md` and `/CLAUDE.local.md` in the root directory (82d76dd).
- Fix conflicts in SETUP.md and `references/`: scratch folder rule, always-loaded rules, Basic Memory routing line, report as last Check item, refused instruction file, git for `implementer`, memory name folding with a source, prefix before the index run, and the hook test (run directly, attributed by the root line, reindex after the undo) (f4ce4b7). A later commit names the phase 3 test writes in rule 12, lists the steps that fall away when the instruction file is declined, narrows the Basic Memory source, and logs the reindex verdict (a77757b).
- Fix the Beads dependency direction: the PRIME.md template and E2 now say `bd dep add <blocked> <blocker>` (2dda8c5).
- Fix the no-git path to skip Beads, because `bd init` runs `git init` itself (3faf5f5).
- Fix `scripts/harness_metrics.py` to count queued notifications and interrupted prompts correctly (47b5371).
- Fix the scout restore step, the XERJ service wording, the `PATH` remedy and the hook-log wait in the tests (22e6d0d, 76201b1).
- Fix `scripts/harness_metrics.py` to accept only `YYYY-MM-DD` dates, count `xs` and `xs -d` (not `xs --prefix`) as index searches, and read `.claude/CLAUDE.md` for the index status. Fix `xs` to read `.claude/CLAUDE.md` (34b9a64).
- Fix the hook log check to search for the edited word with a bounded wait, and not to re-run in the check (632ad33).
- Fix Part 2 for `AGENTS.md`, for tools skipped at onboarding and for projects with the same folder name (632ad33, d5f2a0d).
- Fix one XERJ outage policy in C2, `scout`, the user template and the README: node down means stop and ask (632ad33, 9684fa3).
- Fix the branch follow-up line to reset a new worktree only when it holds no change, no ignored file and no commit (632ad33, d5f2a0d).
- Fix the checks of the global ignore, the output limit, the phase 3 restart test and the README first-grep wording (632ad33).
- Fix review notes: the trigger of rule 9, the `bd init` re-run, the `core.hooksPath` warning for Graphify, the Basic Memory config in the rule 10 backup, and the cloud caveat of `bm project remove` (946ee39, 16317f8, 0e6f29f, 8ac5df8, 45d81c8, cad847f, README ec2f439).
- Correct tool facts to tests and docs, each with a `references/sources.md` line: when Claude Code reloads plugins, hooks and `env` (c7cb6da); the exit code 1 list, the `seq` count and the MarkItDown sentence in B1 and B3 (ba86fbe); the obsidian-second-brain 0.20.0 hook facts, `bd setup claude --stealth` (bd 1.3.4) and the handoff source (086255d); `graphify claude install`, the `~/.claude/CLAUDE.md` entry of `graphify install`, 25 `xerj mcp` tools and the tested Claude Code client (f8e73cb); review fixes for the validator tools, the user-level graphify entry and the estimate marks (7f42631); the Basic Memory server instruction and tool schema sizes as estimates, with a source line (a36fa7f, 74369cf).
- Correct the research commands line in F1: the commands send query text to external services also without keys, and the key-less sources are named; add the source with its read date to `references/sources.md` (e96d73c).
- Fix a hung `xerj status` that held the lock of the C2 hook block: `timeout 60` ends it, and the job then runs `autoindex`; tested with a stub (c5df293).

### Removed

- Remove graph query commands from the scout template and the guide (e187d03, 8c49fa9).
- Remove the old-session cost paragraph from E3 (549a3bd).
- Remove the login and CAPTCHA line from the `web-researcher` template (fa66b5a).
- Remove rule 3 of `SETUP.md` (start and end each session with the setup log); rules 4 to 13 are now 3 to 12, and each reference to them is renumbered (3fd994f).

[Unreleased]: https://github.com/odinokov/lean-harness/compare/0a31353...HEAD
