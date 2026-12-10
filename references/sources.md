# Sources

Claude Code documentation, read on 2026-11-21:

- [Advisor](https://code.claude.com/docs/en/advisor)
- [Subagents](https://code.claude.com/docs/en/sub-agents)
- [Memory and CLAUDE.md](https://code.claude.com/docs/en/memory)
- [Skills](https://code.claude.com/docs/en/skills)
- [Manage costs](https://code.claude.com/docs/en/costs)
- [Preload skills into subagents](https://code.claude.com/docs/en/sub-agents.md) (a skill with `disable-model-invocation: true` cannot be preloaded)

Tool sources, read on 2026-11-21:

- RTK: https://github.com/rtk-ai/rtk
- Context Mode: https://github.com/mksglu/context-mode
- MarkItDown: https://github.com/microsoft/markitdown
- Graphify: https://pypi.org/project/graphifyy/
- XERJ: https://github.com/xerj-org/xerj, https://xerj.org/get
- XERJ licenses, read on 2026-11-24: https://github.com/xerj-org/xerj/blob/main/README.md and https://github.com/xerj-org/xerj/releases/tag/v1.0.0-rc.101 (the engine source is Apache-2.0; the Query-1 crates in release binaries since rc.101 are proprietary)
- handoff, read on 2026-12-07: https://github.com/odinokov/handoff (the installed skill folder has only README.md and SKILL.md, with no version or commit; `SKILL.md` lines 26-30 list the five sections of `HANDOFF.md`)
- Beads: https://github.com/steveyegge/beads
- prompt-improver: https://github.com/severity1/claude-code-prompt-improver
- obsidian-second-brain: https://github.com/eugeniughelbur/obsidian-second-brain
- Basic Memory, read on 2026-11-23: https://docs.basicmemory.com/reference/configuration, https://docs.basicmemory.com/reference/migrating-to-1-0, https://docs.basicmemory.com/integrations/claude-code, https://docs.basicmemory.com/reference/cli-reference, https://github.com/basicmachines-co/basic-memory, https://pypi.org/pypi/basic-memory/json, https://docs.basicmemory.com/reference/mcp-tools-reference

Tests run on 2026-11-22 (Graphify 0.9.114, XERJ 1.0.0-rc.104 with a stub `xerj` binary, Beads 1.3.4):

- `graphify hook install` and `uninstall`: the four hook blocks, the `.gitattributes` line, the detached rebuild with its log, the skip in linked worktrees, the build at the first commit that changes a code file, and the nodes that survive a rebuild.
- `xerj autoindex --help` and `xerj status --help`: the default prefix `ax`, `autoindex remove`, and no hook installer. Two real `autoindex` runs on this repository: 85.6 s and 76.1 s, 144 records live, 0 records submitted (the log says "already indexed; nothing new to send"). The `verdict:` line has padded spaces (observed in a review run, not a test of the freshness logic).
- The XERJ hook block of C2 in scratch repositories with a stub `xerj`: a fast commit, the lock, the skip on `verdict: fresh`, the skip in a worktree and on a file checkout, and a hook that stays after `graphify hook uninstall`.
- `bd hooks install` uses marker blocks, like Graphify.
- `claude mcp remove --help`, Claude Code 2.1.330, read on 2026-11-22: the option `-s, --scope <scope>` takes `local`, `user` or `project`.
- `xerj --help`, XERJ 1.0.0-rc.104, and the install script `https://xerj.org/get`, read on 2026-11-22: the options `--insecure` and `--data-dir`, the node start `xerj --insecure --data-dir ~/xerj-data`, and `XERJ_DISABLE_FEEDBACK=true` (same as `--disable-feedback`).
- `graphify install --project` in an empty git repository, Graphify 0.9.114, 2026-11-22: it wrote `.claude/skills/graphify/`, `CLAUDE.md`, `.claude/CLAUDE.md` and `.claude/settings.json`. `~/.claude/CLAUDE.md` did not change.

Tests run on 2026-12-07 (GNU coreutils timeout 9.4, util-linux flock 2.39.3, `/bin/sh` is dash, a stub `xerj`, a scratch repository), for the `timeout 60` before `xerj status` in the C2 hook block:

- Status fresh: no `autoindex` call, the lock is free.
- Status hangs with a child process: `autoindex` runs 61.8 s after the status call, no process is left, the lock is free.
- Control, the block without the timeout: at 93 s the lock is still held and `autoindex` did not run.

Tests run on 2026-11-24:

- `claude --help`, Claude Code 2.1.331, read on 2026-11-24: the option `--effort <level>` ("Effort level for the current session") takes `low`, `medium`, `high`, `xhigh` or `max`.

Tested on the setup machine, 2026-11-21: the vault validator result.

Claude Code docs, read on 2026-12-07 (Claude Code 2.1.337; the pages name no version), for SETUP.md, "Part 1": [Settings](https://code.claude.com/docs/en/settings.md) ("Claude Code watches your settings files and reloads them when they change, so it applies most edits to the running session without a restart, including edits to `permissions`, `hooks`, and credential helpers such as `apiKeyHelper`."), [Hooks](https://code.claude.com/docs/en/hooks.md) ("Direct edits to hooks in settings files are normally picked up automatically by the file watcher."), [Plugins loading](https://code.claude.com/docs/en/plugins/loading.md) ("After you install, update, enable, or disable a plugin outside the `/plugin` panel, run `/reload-plugins` in the session or start a new session"; "Monitors require a session restart."; "Run `/reload-plugins` to switch hooks, MCP servers, and LSP servers to the new path."), [Environment variables](https://code.claude.com/docs/en/env-vars.md) ("Claude Code reads shell environment variables at startup, so changes to them take effect the next time you launch `claude`.").

Claude Code docs, [Tools reference](https://code.claude.com/docs/en/tools-reference.md), section "Bash tool output", read on 2026-12-07 (Claude Code 2.1.337): "A command that exits 1 counts as a valid result for the Bash tool only when Claude Code recognizes exit code 1 as a benign outcome for that command: `grep`, `rg`, `egrep`, `fgrep`, `find`, `diff`, `test`, and `[`, plus `git diff` and `git grep`. Every other command that exits 1 counts as a failure, even when exit 1 is a benign informational outcome: no matches for `pgrep` and `jq -e`, files that differ for `cmp`." This is the source of the list in B1.

GNU coreutils seq 9.4, 2026-12-07 (test): `seq 1 20000 | wc -c` printed `108894` (exit 0). This is the source of the check in B1.

MarkItDown, [README](https://github.com/microsoft/markitdown), and [markitdown-mcp README](https://raw.githubusercontent.com/microsoft/markitdown/main/packages/markitdown-mcp/README.md), read on 2026-12-07 (the pages name no version): the README lists the `markitdown` command-line interface and the `markitdown-mcp` package as separate items; the MCP server "exposes one tool: `convert_to_markdown(uri)`". The CLI has no tool schema. The README does not state the context effect; that follows from the two facts. This is the source of the B3 sentence.

obsidian-second-brain 0.20.0, read on 2026-12-07 (static count of the installed plugin, paths relative to the plugin root): `hooks/load_vault_context.py` lines 22-31 (`skill_root_block`) print a block of 483 characters with the default install path, about 120 tokens by the 4-characters rule; `CONTEXT_CAP = 10_000` at line 60, and `pointer_block` (lines 80-98) says the manual is not loaded above the cap; `hooks/hooks.json:16` has the PostToolUse matcher `Write|Edit|MultiEdit|NotebookEdit|create_file`; the recall hook is not in `hooks/hooks.json` and needs `OBSIDIAN_RECALL_ENABLED=1` (`hooks/obsidian-recall.py:68`, `hooks/recall.hook.example.json:20`); `hooks/hooks.json:26-28` registers PostCompact, and `hooks/obsidian-bg-agent.sh:44` exits unless `OBSIDIAN_BG_AGENT_ENABLED=1`. This is the source of the SessionStart, validator, recall and PostCompact lines of F1. The 120 tokens are not measured in a session.

obsidian-second-brain 0.20.0, read on 2026-12-07 (paths relative to the plugin root): `README.md:405` says "With no `PERPLEXITY_API_KEY` set they automatically fall back to free, key-less sources (Wikipedia, HackerNews, arXiv" and "plus Tavily/Brave when keyed and Keenable when `RESEARCH_KEENABLE=1`"; `README.md:407` says "Set `RESEARCH_KEENABLE=1` to add Keenable web search to the free pool" and "your query text is sent to Keenable". The key table (`README.md:904-909`) lists `XAI_API_KEY`, `PERPLEXITY_API_KEY`, `GEMINI_API_KEY`, `YOUTUBE_API_KEY` ("transcripts free without"), `OPENAI_API_KEY` ("falls back to show-notes if unset") and `FIRECRAWL_API_KEY` ("the cited page URLs are sent to it"). This is the source of the research-commands line of F1. The code sends the query text to the key-less sources: `scripts/research/lib/sources/wikipedia.py:31-37` (`srsearch: query`), `hackernews.py:28-30` (`query`) and `arxiv.py:34` (`all:{query}`). `README.md:405` says `/youtube` still needs its keys, while the key table (line 907) says transcripts are free without one; the guide follows the table. The code agrees: `scripts/research/youtube_extract.py:9-10` says "Without YOUTUBE_API_KEY: transcript-only mode", and `scripts/research/lib/youtube.py:67-70` uses `youtube_transcript_api`.

Basic Memory 1.0.0, 2026-12-07: isolated probe 2026-11-23 (task lean-harness-cac): `tools/list` is 32,801 characters and the server instructions are 1,905 characters. The tokens in A2 and F3 are estimates at 4 characters per token. Claude Code can defer the schemas (see the MCP page below). The user reads the real size with `/context`.

Beads 1.3.4 (7ef2fd05e), 2026-12-07 (test, scratch git repository): `bd init --stealth` and then `bd setup claude --stealth` (both exit 0) created `CLAUDE.md` with a Beads block of 54 lines between the BEGIN and END markers, and `.claude/settings.json` with the SessionStart hook `bd prime --stealth --hook-json`. Nothing was written to `~/.claude`. This is the source of the second bullet of E2.

Graphify 0.9.114, 2026-12-07 (test, scratch git repository; source read in the installed package): `graphify claude install` (exit 0) wrote `CLAUDE.md` (10 lines, heading `## graphify`), and `.claude/settings.json` with PreToolUse hooks (matchers `Bash|Grep` and `Read|Glob`) and a SessionStart hook (matcher `compact`). Nothing was written to `~/.claude`. In `install.py` (`install`, lines 1113-1117), `graphify install` without `--project` registers the skill in `~/.claude/CLAUDE.md` (or in `CLAUDE_CONFIG_DIR`), and with `--project` in `.claude/CLAUDE.md`. This is the source of the C1 sentences.

XERJ v1.0.0-rc.105, 2026-12-07 (test, `XERJ_NO_AUTOSTART=1`, `xerj mcp --no-autostart` with `initialize` and `tools/list` on stdin): the server listed 25 tools. This is the source of the tool count in C1.

XERJ README, [Supported agents](https://raw.githubusercontent.com/xerj-org/xerj/main/README.md) (latest README commit e28c96a, 2026-11-28), read on 2026-12-07: "Claude Code 2.1.311 on Kali Linux against `xerj` v1.0.0-rc.100 registered `xerj mcp` with `claude mcp add` in the local, project and user scopes; `xerj_search` appeared in `/mcp` among that binary's 22 tools". The Claude Code row has the status `tested`. This is the source of the client sentence in C1.

Basic Memory 1.0.0 tests, 2026-11-21 and 2026-11-22 (setup log): the first-run race of the new database and the MCP registration command of section F3.

Basic Memory 1.0.0 tests, 2026-11-23 (uv 0.11.8, Python 3.12, a copy of 34 vault notes): the index and the search commands of section F3, the writes into notes with and without `permalink:`, the filter and the invalid YAML result, the sizes and times, the MCP server (12 tools, the read-only tools, the size of its text, the watcher, `bm_search` and `bm_read`), `bm project remove`, and the checksum check.

Claude Code 2.1.330, 2026-11-23: `claude plugin disable --help` (the form `claude plugin disable [plugin]` and the option `-s, --scope <scope>` with `user`, `project` or `local`), and `claude plugin list` (the version and the scope of each plugin). The plugin cache on the setup machine: `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/` with `hooks/hooks.json`, `skills/` (superpowers 7.0.2, codex 1.0.6) and `commands/` (obsidian-second-brain 0.20.0, codex 1.0.6), and two versions of one plugin in the cache. Context Mode 2.2.1 has no `hooks/hooks.json`: the `hooks` key of its `.claude-plugin/plugin.json` names `./hooks/claude-code.json`.

Claude Code documentation, read on 2026-11-23: the page [Subagents](https://code.claude.com/docs/en/sub-agents), section "Scope MCP servers to a subagent" (an entry of `mcpServers` is an inline definition or the name of a server of the session, and a name shares the connection of the parent session), and the page [MCP](https://code.claude.com/docs/en/mcp) (environment variable expansion in `.mcp.json` and in the server entries of `~/.claude.json`). A search of both pages found no statement that the expansion applies to a subagent file.

prompt-improver 0.6.1, 2026-11-23: `scripts/engine.py UserPromptSubmit` with three test events (prompts of 13, 500 and 1,507 characters). The added text had 1,118 characters and a copy of the prompt. In a session of Claude Code 2.1.330, each notification of a finished background subagent came with the evaluation text.

Earlier versions of this guide used Context Mode. Context Mode 2.2.1, 2026-11-23: one line at the start of a session of Claude Code 2.1.330 (it tells Claude to call `ctx_resume`), and the file `hooks/claude-code.json` with the events PostToolUse, PreToolUse, SessionStart and UserPromptSubmit. The README of the plugin (its tools table) and the tool list of a session of Claude Code 2.1.330 name the batch tool `ctx_batch`. The file `server.mjs` of the plugin has no `ctx_batch_execute`. In the main session, its hooks redirected WebFetch, curl and large reads, and a full Read of a 7.5 KB file came back cut (observed once). In subagents, long Bash output came back cut.

XERJ 1.0.0-rc.104, 2026-11-24, two indexed projects: `xerj status` with no `--prefix`, run in the folder of the second project, printed `prefix: ax` and the root of the first project. `xerj status --prefix <prefix>` printed the `root:` of that prefix. A search with no prefix, run in the folder of the second project, returned paths of the first project, and the search with the prefix of the second project returned paths of the second project.

Claude Code documentation, read on 2026-11-24: the page [Memory](https://code.claude.com/docs/en/memory), sections "Path-specific rules" and "Rule frontmatter reference". `paths` accepts a YAML list or a comma-separated string. If the header does not parse, Claude Code loads the rule as if it had no `paths`. The page does not say what a missing closing `---` or an empty `paths` does. The cases of the `paths` check are in `scripts/test_md_budget.py`. PyYAML 6.0.2 raised a `ScannerError` (while scanning an alias) for `paths: **/*.ts` on 2026-11-24.

Basic Memory 1.0.0, the installed package, read on 2026-11-24: python-frontmatter 1.3.0 and PyYAML 6.0.4; the header loader is a subclass of `yaml.SafeLoader` that also rejects aliases and merge keys. The note check of section F3 was tested on 2026-11-24 (uv 0.11.8, PyYAML 6.0.2, Python 3.10.16) with scratch notes for each case that its sentence names. A reviewer compared the command with the header parser of Basic Memory 1.0.0 on 28 notes: they agreed on all 28. `bm project remove --help` (1.0.0), read on 2026-11-24: removing a local project stops tracking it, and its files stay on disk unless `--delete-notes` is passed.

Tests run on 2026-11-25 (uv 0.11.8), for rule 5 of SETUP.md:

- `uv run python -c 'print(1)'` in an empty folder writes no file. In a folder with a `pyproject.toml`, the same command writes `.venv` and `uv.lock`. So uv without `--no-project` writes these files only in a project.

Read on 2026-11-25, for B1 and B2:

- Claude Code documentation: [Tools reference](https://code.claude.com/docs/en/tools-reference), section "Output limits" (about 30,000 characters inline for a success, then a file and a preview of up to 2,000 characters; about 10,000 characters of head and tail for a failure, with no file; the exit code 1 list), [All settings](https://code.claude.com/docs/en/settings-reference) (`bashOutputMaxChars`, clamped to 4,000 to 128,000, Claude Code 2.1.261 or later; when it is set, Claude Code ignores `BASH_MAX_OUTPUT_LENGTH`) and [Environment variables](https://code.claude.com/docs/en/env-vars) (`BASH_MAX_OUTPUT_LENGTH`, default 30,000, up to 150,000; when `bashOutputMaxChars` is set, it is ignored). The Tools reference says that `BASH_MAX_OUTPUT_LENGTH` enlarges only the read-back window: "It doesn't raise the inline ceilings".
- Anthropic, [Maximizing the value of your Claude Code sessions](https://claude.com/resources/articles/maximizing-the-value-of-your-claude-code-sessions): each turn reads the history from the cache; quiet flags or `tail`, and quiet commands in CLAUDE.md; subagents for output that you do not need to keep, and their cost on small jobs.
- Claude Code 2.1.331: `claude plugin --help` and `claude plugin details --help`. `details` shows the components of a plugin and its projected token cost (A2, step 5).
- RTK (https://github.com/rtk-ai/rtk, commit e87da19): `INSTALL.md`, section "Uninstalling" (read, not run). SETUP.md, phase 1, step 3, says to get the removal steps from the README of such a tool.
- RTK, +13% total cost on 100 SWE-bench Verified tasks: [Dasein, code-compression-bench](https://github.com/daseinlabs/code-compression-bench).
- RTK, +7.6% median cost at low effort and +0.1% at high effort (p=0.99), 80 clean pairs of 86 SkillsBench tasks: [JetBrains](https://blog.jetbrains.com/ai/2026/07/rtk-claude-code-token-savings/).
- RTK, about 0.5% of spend saved: [Codepointer](https://codepointer.dev/p/cutting-llm-token-costs-with-rtk). An estimate, not a measurement. It is a counterfactual replay of 500 sessions of its author, computed from the published per-command rates of RTK (60 to 99 percent, depending on the command). It did not measure task success.
- Context Mode, workload tokens +94% and +46% on the tasks of Stet (Codex CLI; tokens, not cost): [Stet](https://www.stet.sh/blog/gpt-56-token-saving-modes).
- Marmelab, [Cutting the Coding Agent Bill](https://marmelab.com/blog/2026/08/27/which-agent-based-plugin-should-you-use-in-2026.html): cache reads drive the cost; Bash was 6.4% of the tool-result tokens.
- An overview of these measurements, not the source of a number: [Context Engineering: Tools and Ecosystem](https://cc.bruniaux.com/guide/context-engineering-tools/).
- The race of two `updatedInput` hooks: [Claude Code issue 83353](https://github.com/anthropics/claude-code/issues/83353) (the hook that finishes last wins; reported on Claude Code 2.1.220, closed).
- Exit code of a pipe, bash, tested on 2026-11-25: `false 2>&1 | tail -n 80` gives 0, and with `set -o pipefail;` first it gives 1.

Read on 2026-11-25, for D2 (ponytail):

- Repository [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail), release v5.3.3 (tag commit 7801d06), license MIT ([LICENSE](https://github.com/DietrichGebert/ponytail/blob/v5.3.3/LICENSE)).
- File `skills/ponytail/SKILL.md`, [raw at v5.3.3](https://raw.githubusercontent.com/DietrichGebert/ponytail/v5.3.3/skills/ponytail/SKILL.md): 3,496 bytes, sha256 `9badd22a32e19cb884e46dfa8d3aae82bb81dfa5484105b8b4f0262df823a509`. It is byte-identical at v5.3.3 and at commit 96608e0, which was installed on 2026-11-21 on this machine. Its frontmatter has `name`, `description`, `argument-hint` and `license`, and no `disable-model-invocation`.
- The download command of D2 was tested on 2026-11-25 (Claude Code 2.1.332): exit 0, 3,496 bytes, the hash above.
- [INSTALL.md](https://github.com/DietrichGebert/ponytail/blob/v5.3.3/INSTALL.md) (read, not run): install `skills/ponytail/SKILL.md` as a skill by hand. Its `npx skills add DietrichGebert/ponytail` installs six skills and has no documented pin.
- [Subagents](https://code.claude.com/docs/en/sub-agents): for a skill in the `skills` field, "The full skill content is injected, not only the description." Finding of 2026-11-21 on this machine, from the same page: `disable-model-invocation: true` blocks the preload.
- [JetBrains, Ponytail skill tested](https://blog.jetbrains.com/ai/2026/07/ponytail-skill-claude-tested/): ponytail 4.8.4, 80 paired SkillsBench tasks, Claude Code 2.1.201, claude-sonnet-5. The median task cost was 10.3% lower (p=0.004), the code 15.4% shorter and the time 11% shorter. 9 tasks were worse, 6 better and 65 the same. The test injected the ruleset into a main session that wrote the code. A copy of SKILL.md in a skills folder did not start by itself in ten sessions. The preload into a subagent was not measured.
- The Ponytail plugin was rejected on 2026-11-25: its SessionStart hook adds the ruleset (about 2,900 characters) to every main session, and no setting was found that keeps it out (partial read of the repository).
- The implementer quote test of SETUP.md (phase 2, "After restart"), tested on 2026-11-25 on this machine (Claude Code 2.1.332, `implementer` with `skills: [ub-mode, ponytail]`): the reply quoted rule 2 of `SKILL.md` word for word, with 0 tool calls.

Read on 2026-11-25, for the opening paragraph of README.md (cost of a long session):

- [Prompt caching](https://code.claude.com/docs/en/prompt-caching), section "How the cache is organized": "Claude Code re-sends the full context: the system prompt, your project context, every prior message and tool result, and your new message." Tool definitions are in the system prompt layer; CLAUDE.md, auto memory and rules without `paths` are the project context layer. The page names no Claude Code version for this.
- Same page: caching is on by default and is turned off with `DISABLE_PROMPT_CACHING=1`. A change anywhere in the prefix recomputes everything after it. Breaks: a model change ("Each model has its own cache"), a change of effort on most models, adding or removing tool definitions, compaction, the first session after a Claude Code upgrade. Not breaks: an edit of CLAUDE.md in a running session (Claude Code reads it at the start), a skill call, a permission mode change.
- Same page, section "Cache lifetime": the main conversation has a 1 hour lifetime on a Claude subscription within the included usage, and 5 minutes on an API key, a cloud provider or usage credits. Subagents and compaction use 5 minutes. `promptCacheTtl` and `CLAUDE_CODE_PROMPT_CACHE_TTL` need Claude Code 2.1.242 or later.
- [Pricing](https://platform.claude.com/docs/en/about-claude/pricing), section "Prompt caching": a cache read costs a fraction of the base input price (0.1x on most models; lower on some). A cache write costs more than base input (1.25x for 5 minutes, 2x for 1 hour). The README gives no price or multiplier.
- [Manage costs](https://code.claude.com/docs/en/costs), section "Why usage climbs in a long session": each use of a tool sends another request with its results; Claude Code sends the full conversation with every request; `/compact` reads the conversation that it summarizes, so compaction of a large context is a large request. `/usage` shows a "Prompt cache (main)" line from Claude Code 2.1.251 (the cause text from 2.1.260).
- [MCP](https://code.claude.com/docs/en/mcp), section "Scale with MCP tool search": tool search is on by default; "Only tool names and server instructions load at session start". With `ENABLE_TOOL_SEARCH=auto`, tools load up front while their definitions total under 10% of the context window. The page names no version for the default. This is the source of A2, step 4.
- [Skills](https://code.claude.com/docs/en/skills) (partial read: the first 100,000 characters of the page): the descriptions load at the start, and the full content loads when the skill is used. The description and `when_to_use` together are cut at 1,536 characters for each skill. `disable-model-invocation: true` keeps the description out of the context. A subagent with a preloaded skill gets the full content at the start.
- [Context window](https://code.claude.com/docs/en/context-window): "Before you type anything: CLAUDE.md, auto memory, MCP tool names, and skill descriptions all load into context", with the system prompt and environment info. [How Claude Code works](https://code.claude.com/docs/en/how-claude-code-works): the first 200 lines or 25 KB of `MEMORY.md` load at the start while auto memory is on. [Hooks guide](https://code.claude.com/docs/en/hooks-guide): the output of a SessionStart hook is added to the context (the context-window page does not list it among the items before the first message).
- The Claude Code version in force when these pages were read is not stated on them. The guide's own tests used 2.1.332 on 2026-11-25.

The links to the repositories and pages of the tools are in sections A to F. The ponytail links for D2 are above. This guide does not include the saving values from the README files of the tools, because they are statements of the authors. Section B gives third-party measurements, with the sources above.

XERJ 1.0.0-rc.105, 2026-12-06 (observed on a 33-file repository): `xerj autoindex <root> --prefix <prefix>` can stop with a last line `xerj-done ok=false exit=3 reason=stale-resume-plan` and `skipped_appeared=3`. The normal stop `reason=completed-with-junk` also has exit code 3, so the exit code does not tell them apart. After the stale stop, `xerj status --prefix <prefix>` can still print `verdict: fresh`. A run with `--fresh` indexed the new files in 10 s. This is the source of the retry in C2.

Claude Code 2.1.332, 2026-12-06 (headless test with a unique token): a PreToolUse hook in the frontmatter of a user-level agent ran only inside that agent. The hook input carried `agent_type`, and the hook keys its state on `agent_id`, which was present too. The `permissionDecisionReason` of a deny reached the model verbatim. This is the source of the scout hook in C2.

Graphify 0.9.114, 2026-12-06 (5 structure questions on 2 repositories, expected answers written first, blind scoring by a separate agent): scout with `GRAPH_REPORT.md` plus grep scored 10 of 10. Scout with `graphify query`, `path` and `explain` scored 8 of 10. Caveat: the expected answers were in the same file as the questions, and some arms saw parts of them. This is the source for dropping the query commands from scout (C1). Re-test only with the answers in a separate file. The same day, in a temporary repository: the `graphify hook install` post-commit hook built no graph on the root commit and built one on a second commit and on `git commit --amend` of a commit with a parent.

XERJ 1.0.0-rc.105, 2026-12-06 (the test machine runs the node): `xerj autoindex map .` in a scratch folder with one normal file, one file named in `.gitignore` and one hidden folder reported `files=1` and ignored the other two, and wrote nothing. The install script `https://xerj.org/get`, read (not run): the default install folder is `~/.local/bin`, else `./` (`XERJ_INSTALL_DIR`), the model bundle goes to `~/.local/share/xerj/model` (`XERJ_MODEL_DIR`), it prints an `export PATH` hint, it refuses to install without a matching `.sha256`, and it names no rc file or PATH edit. A node that runs, asked about a prefix with no index (`xerj status --prefix <unused>`), printed `no autoindex run is recorded` and exited 1 (a stopped node exits 2).

Beads 1.3.4, 2026-12-06 (scratch folder with no git repository): `bd init --stealth` printed "failed to update git exclude: not a git repository", then "Initialized git repository", exit 0. It ran `git init` itself and made `.git/` and `.beads/`. This is the source of the non-git path of SETUP.md, Part 2.

Claude Code settings reference, [All settings](https://code.claude.com/docs/en/settings-reference.md), read on 2026-12-06 (index table only; the value format was not read): the keys `deniedMcpServers` ("Block specific MCP servers by URL, command, or name") and `disabledMcpjsonServers` ("Reject specific servers from a project's `.mcp.json`") are valid in any settings file. This is the source of Part 2, step 6.

XERJ 1.0.0-rc.105, 2026-12-06 (read from the unit file that `xerj service install` wrote, on a systemd user session): `Restart=on-failure`, `RestartSec=5`, `TimeoutStopSec=60`, `WantedBy=default.target`, `ExecStart` with `--insecure --port 9200 --data-dir`. `xerj service status` and `systemctl --user` reported a false "not answering" without `XDG_RUNTIME_DIR` and `DBUS_SESSION_BUS_ADDRESS`. This is the source of the service model in C2.

Basic Memory 1.0.0, 2026-12-06 (test): `bm project list --json` lists each project, so `<project>-brain` is found in any terminal width. The table form of `bm project list` is cut in a narrow terminal. This is the source of the Verify item of Part 2 and of `references/acceptance-check.md`.

Beads 1.3.4, 2026-12-06 (`bd dep add --help`): `bd dep add A B` means A depends on (is blocked by) B. The form is `bd dep add <blocked> <blocker>`. This is the source of the text in E2 and of the `.beads/PRIME.md` template.

No git, 2026-12-06 (scratch folder with `CLAUDE.local.md` and no git): `xs --prefix` printed the prefix, because `scripts/xs` uses `$PWD` as the root when git fails. `prefix_for` of `scripts/scout_first_grep.py` called it and returned the prefix, so the scout hook denies the first grep with no git. Run from a subfolder without git, `xs` finds no `CLAUDE.local.md` or `CLAUDE.md` there and exits 4 at the prefix lookup.

Beads 1.3.4, 2026-12-06 (measured): with the `.beads/PRIME.md` text of E2, `bd prime --stealth --hook-json | wc -c` gives 514 bytes. The file itself is 379 bytes. This is the source of the size in E2.

XERJ 1.0.0-rc.105, 2026-12-06 (measured): an incremental run after one changed file ended with `xerj-done ok=true exit=0 reason=completed wall=2.2s files=1`. A full run takes about 80 s. This is the source of the run times in the hook log check of SETUP.md Part 2.

GNU bash 5.2.21, 2026-12-06 (tested): `(set -o pipefail; for t in <tests>; do <cmd> "$t" 2>&1 | tail -n 1 || exit 1; done)` exited 1 when a test failed. The same loop without `pipefail` exited 0. This is the source of the loop form in B1.

Claude Code docs, [Memory](https://code.claude.com/docs/en/memory#agents-md), read on 2026-12-06 (Claude Code 2.1.337; reading `AGENTS.md` needs 2.1.277 or later): under the default setting "Project instructions", Claude reads `AGENTS.md` only when there is no `CLAUDE.md` or `CLAUDE.local.md` in the working directory or above it. `.claude/CLAUDE.md` counts as a `CLAUDE.md`. This is the source of the `AGENTS.md` rule in SETUP.md Part 2.

Claude Code docs, [Subagents](https://code.claude.com/docs/en/sub-agents) and [Worktrees](https://code.claude.com/docs/en/worktrees#choose-the-base-branch), read on 2026-12-06 (Claude Code 2.1.337, Git 2.43.0): a subagent worktree branches from the default branch of the repository, not from the `HEAD` of the parent session, unless `worktree.baseRef` is `"head"` (default `"fresh"`: `origin/<default-branch>`). So a branch that was cut before the default branch moved is not fast-forwardable (git fixture, 2026-12-06: `git merge --ff-only` exits 128). This is the source of the follow-up line in `assets/claude-md.user.md`. The fallback `git reset --hard <branch>` ran only when the worktree had no change, no ignored file and no commit of its own (fixture: branch ahead, branches diverged, own commit, dirty file, untracked file, ignored file at a path that the branch tracks). Without `--ignored` the reset overwrote that ignored file. A new linked worktree of this repository printed nothing for `git status --porcelain --ignored`, because the hooks skip linked worktrees.

XERJ 1.0.0-rc.105, 2026-12-06 (fixtures and `~/.cache/xerj-autoindex.log`): a finished hook run writes a timestamped line `xerj-done ok=true exit=0 reason=completed ...` with no prefix. With a node down, the hook run wrote an error line with a timestamp and released the lock, so the lock and the timestamp do not show a good run. This is the source of the hook log check in SETUP.md Part 2 (the search for the edited word is the proof).

Git 2.43 fixture, 2026-12-06 (`HOME` and the global config empty): in a copy of the `.gitignore` of this guide, `git check-ignore -v .agent-out/x HANDOFF.md .beads/x` matches all three paths from `.gitignore`, and in an empty repository it matches none. This is the source of the Phase 1 check of the global ignore.

Python 3.12.3 and 3.10.16 (2026-12-06, test): `datetime.date.fromisoformat` accepts `20261206` and `2026-W49-7` in 3.12.3 and rejects them in 3.10.16. The Python documentation (https://docs.python.org/3/library/datetime.html#datetime.date.fromisoformat, read 2026-12-06) says that the change came in 3.11 (3.11 itself was not run). `harness_metrics.py` therefore compares `isoformat()` with the input.

Basic Memory 1.0.0 (`bm --version`), 2026-12-06 (test, scratch `HOME`): `config.json` stores the project name in lower case, with `_` as `-`, so names that differ only in case or `_`/`-` give one project; a second `bm project add` with such a name prints "already exists with different path" and exits with 1.

Claude Code docs, [Memory](https://code.claude.com/docs/en/memory), read on 2026-12-06 (Claude Code 2.1.337): "Claude Code loads `CLAUDE.md` and `CLAUDE.local.md` from your current working directory and every directory above it", and "content is ordered from the filesystem root down to your working directory". The page does not name the root `/` explicitly. This is the source of the root directory in the parent walk of `scripts/md_budget.py` (82d76dd). The script does not count `.claude/CLAUDE.md` in parent directories: the page does not prove that Claude Code loads it there.

Write and Read tools, 2026-12-06 (incident): `brain-writer` wrote a note to a literal folder named `$OBSIDIAN_VAULT_PATH` inside a repo, so the Write tool does not expand environment variables. The incident does not show Read: the Read tool description says "file_path must be an absolute path". The Claude Code version of the incident was not recorded. 2.1.337 (`claude --version`) is the version at the read date, 2026-12-06. Agents run `printenv OBSIDIAN_VAULT_PATH` in Bash and give the tools the absolute path.

Beads 1.3.4 (7ef2fd05e), 2026-12-07 (test, scratch folder with git): a second `bd init --stealth` on an existing `.beads/` printed "already initialized ... Aborting" and exited with 1. No file changed and the issue stayed. This is the source of the re-init clause in E2.

Graphify 0.9.114, git 2.43.0, 2026-12-07 (test, scratch repository with `core.hooksPath` set to a folder outside the repository): `graphify hook install` refused that path, wrote the four hooks to `.git/hooks`, which git does not run, and left the other folder empty. `graphify hook uninstall` removed them and left no file. A review test (same versions, 2026-12-07) with `core.hooksPath=.githooks` inside the repository: the hooks installed there and git ran them. This is the source of the `core.hooksPath` sentence in C1.

`bm project remove --help` (Basic Memory 1.0.0), read 2026-12-07: "Removing a cloud project always deletes its files from cloud storage. They can be recovered only from a cloud snapshot (`bm cloud snapshot list`)." This is the source of the cloud caveat in F3.

Claude Code 2.1.337, 2026-12-06 (test, headless `claude -p` in a fresh git folder with no `$OBSIDIAN_VAULT_PATH/Projects/<project>/` folder, Agent tool blocked): the session wrote the settled decision to auto memory, a file in `~/.claude/projects/<encoded path>/memory/`, and created nothing in the vault. This is the source of the auto memory sentence in F2 (decisions in auto memory only when the project has no vault folder). It does not test the other half: with a vault folder, the decision goes to `brain-writer`.

XERJ release v1.0.0-rc.104, 2026-12-07 (read from the GitHub releases API): the release has `xerj-1.0.0-rc.104-x86_64-unknown-linux-musl.tar.gz` and `xerj-1.0.0-rc.104-aarch64-unknown-linux-musl.tar.gz`, each with a `.sha256` file of the same name. This is the source of the asset names in C2.

[Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) (Lance Martin, 2026-12-08), read 2026-12-10: "Tell Claude when sub-agent delegation is worthwhile." "Avoid mandatory delegation." "Send specific verification failures back to Claude, and limit retries." This is the source of the orchestrator rules in D1 and of the stop in E1, step 10. The article names no number of retries: three is the choice of this guide. The cost figures of the article come from its own benchmark, and this guide did not measure them.

C2 hook installer with `assets/xerj-hook-block.sh`, 2026-12-10 (test, scratch git repository, stub `xerj` on the PATH, dash as `sh`, GNU sed 4.9): each of the four hooks got the block once, `<prefix>` and `<xerj>` were replaced, `sh -n` passed on each hook, a second run added nothing, and a hook with a node first line was skipped with a message. This is the source of the asset path in C2.
