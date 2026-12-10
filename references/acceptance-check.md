# Check

If the user refused a tool, or if you removed it (rule 10), write "not applicable: <status>" for the item. Such an item is complete. If the log says that the user refused the project instruction file, write the same for these Part 2 items: `xs --prefix`, the quiet commands, the prefix in the project CLAUDE.md, the scout hook, and the project instruction file.

Each group of items starts with the name of a list in SETUP.md. That list has the test of each item in the group. Do the test again. An item under "No list in SETUP.md" is its own test.

An item marked "(log)" needs a record in the setup log, not a new test. If the setup log has no record for it, the item is open. Report it. Write it in the setup log. Do not run the test in the check. Name the "After restart" or "Verify" list in SETUP.md that has the test.

## Part 1: environment

Phase 1, "After restart":

- [ ] `/mcp`
- [ ] `claude plugin list`
- [ ] `/model` and `/advisor`
- [ ] `CLAUDE_CODE_SUBAGENT_MODEL`
- [ ] `git check-ignore` in a new repository outside `<guide>`, each match names the file of `core.excludesFile`
- [ ] (log) `/agents` lists the six subagents with no error, and the test call of `scout`

Phase 2, "After restart":

- [ ] `seq 1 20000` gives a file path and a preview (B2); not applicable while a plugin or a hook that changes Bash output is enabled, or while the user keeps a higher `bashOutputMaxChars` on purpose; write that in the log
- [ ] `bd --version`, `graphify --help` and `xerj --version`
- [ ] `command -v xs xerj`, `xerj status --prefix <unused prefix>` (not exit 2), the service (`is-enabled`, and linger if the user agreed) and the `xs` rules in `permissions.allow`
- [ ] (log) prompt-improver
- [ ] (log) `markitdown`
- [ ] (log) `/agents` lists `doc-converter` with no error
- [ ] (log) `/handoff`
- [ ] (log) the implementer quote test: in a git repository, `implementer` gets the task of SETUP.md (phase 2, "After restart"): no Read, no Skill, no file change, no commit, quote rule 2 of its preloaded ponytail skill word for word, or reply none. The quote matches rule 2 of `~/.claude/skills/ponytail/SKILL.md`, and the reply or the transcript shows no Read or Skill tool call

Phase 3, "After restart":

- [ ] the vault MCP server in `claude mcp list`
- [ ] check 1 of Basic Memory
- [ ] (log) a brain-writer test passed, as in Phase 3 (a note in a test folder of the vault, validator without warning, folder deleted)
- [ ] (log) a search check passed, as in Phase 3 (checksum of a note unchanged after `bm project add`, `scout` found the note with `bm_search` and not with the grep fallback (with `project` and the status filter), a test project removed), and the `/context` weight of `basic-memory`

No list in SETUP.md:

- [ ] `~/.claude/settings.json` has no top-level `bashOutputMaxChars` and no `BASH_MAX_OUTPUT_LENGTH` in `env` that the user did not keep on purpose (the setup log has the decision, B2)
- [ ] `~/.claude/CLAUDE.md` has a maximum of 40 lines and no `@import`, and `~/.claude/rules/` has no rules without `paths`
- [ ] Each line in `~/.claude/CLAUDE.md` and in the subagents names only installed tools, with the exception of rule 12
- [ ] The ponytail skill: `sha256sum ~/.claude/skills/ponytail/SKILL.md` gives the pinned hash of D2, the file has no `disable-model-invocation`, `~/.claude/agents/implementer.md` has `skills` with `ponytail`, and `~/.claude/CLAUDE.md` has the ponytail line
- [ ] (log) The user has the report: for each tool, its status and the open questions

## Part 2: one project

Part 2, "Verify":

In these items "the project CLAUDE.md" means the project instruction file of SETUP.md Part 2 (`CLAUDE.md` or `CLAUDE.local.md`).

- [ ] `md_budget.py`
- [ ] `xs --prefix` prints the prefix
- [ ] the quiet commands in the project CLAUDE.md, each keeps the exit code (B1)
- [ ] (git) `bd ready` and `.beads/`
- [ ] (git) `graphify hook status`
- [ ] `GRAPH_REPORT.md`
- [ ] (git) the block `# xerj-hook-start` of `assets/xerj-hook-block.sh` in the four hooks
- [ ] (git) (log) the hook log test passed (a new `xerj-done ok=true` line and a search that finds the edited word), or the log says "pending" or "not testable now" (the check reads that recorded result: there is no reindex verdict), otherwise the log has the verdict of the reindex after the undo (`fresh`)
- [ ] `xerj status`, `xerj search`, and the last `xerj-done` line of the index run has no `stale-resume-plan`
- [ ] the prefix in the project CLAUDE.md
- [ ] the vault folder, `permissions.additionalDirectories` and `bm project list --json` (find the lower-case `<project>-brain`)

Part 2, "After restart":

- [ ] (git) the start text and `.beads/PRIME.md`
- [ ] `/hooks` and the kept hooks in the setup log
- [ ] (log) the scout hook: the first grep of `scout` is denied, the second is allowed

No list in SETUP.md:

- [ ] The project instruction file has the commands and the invariants, and the procedures are in skills or docs
- [ ] (git) `graphify-out/` is in `.gitignore`
