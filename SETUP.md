# Lean harness: setup guide

You are Claude Code. This guide sets up the Claude Code work environment of the user: the user-level configuration in `~/.claude/` and the CLI tools that all projects use. Follow it step by step. It has 16 methods in 6 classes (`references/ontology.md`).

The guide has two parts:

- Part 1, the environment: four phases, one phase in each session. The user starts Claude Code again between the phases, because a restart covers every case (Claude Code 2.1.337). A plugin, its hooks and its MCP servers load at the start, or when you run `/reload-plugins`. Hooks in the settings files reload during the session. Shell environment variables are read at the start, and `env` in the settings files is applied again when the file changes. Monitors need a restart. New skills and subagents can appear during a session, but test them after the restart.
- Part 2, project onboarding: one session for each project that the user wants to prepare.

## How the user starts a session

| Work | Directory | Prompt |
| --- | --- | --- |
| Part 1 | `<guide>` | `Read SETUP.md and do the next phase.` |
| Part 2 | the project root | `Read <guide>/SETUP.md and onboard this project.` |
| Check | any | `Read <guide>/SETUP.md and do the check.` |

`<guide>` is the absolute path of the directory that contains this file. Paths that start with `references/`, `assets/` or `scripts/` are relative to `<guide>`.

The setup keeps its own files outside all projects:

| Path | Content |
| --- | --- |
| `~/.claude/lean-harness/setup-log.md` | the inventory, the status of each tool, the onboarded projects, the approvals and the next action |
| `~/.claude/lean-harness/backup/` | copies of the user configuration (rule 9) and of the project files that a commit does not hold (rule 8) |

Do not copy this guide into a project, do not add it to a CLAUDE.md file and do not import it.

## Session procedure

1. Read `~/.claude/lean-harness/setup-log.md`. If it does not exist and the user asked for a phase, this is the first session: do phase 1. If it does not exist and the user asked for the check or for Part 2, stop. Do not create the log. Tell the user to do phase 1 first: the prompt of Part 1, in `<guide>`.
2. Do the open items in the "After restart" section of the log first: the items of Part 1 and of the current project. Leave the items of other projects to their own session. If a later change made an open item obsolete, write `obsolete: <cause>` with the evidence in the log. Close the item. If a check fails, fix it, or write the failure and tell the user. If the user asks for the check (section Check), skip this step. `references/acceptance-check.md` says what the check does with an open item.
3. Choose the next phase of Part 1, the onboarding of Part 2 or the check (section Check). Do the work of the phase only after the approval of step 5.
4. Before you change the user configuration, do rule 9.
5. Show the user the plan: the tools, the exact commands and the files that change. Get one approval for the plan. The actions in the list of rule 6 need their own approval.
6. If the setup log shows a tool as installed, do not install it again. Check its version and its configuration, and add only what is missing.
7. If an action needs the user (a built-in command, a key, a decision) and the user did not give it, stop. Tell the user exactly what is necessary. Write "waiting for the user" in the setup log. Do not guess values.
8. Update the setup log: the status of each tool, the approvals and refusals, the "After restart" checks and the next action.
9. Tell the user, in this sequence:
    - the built-in commands to run now;
    - to start Claude Code again, in a new terminal, with a new conversation, not `claude -c`;
    - the exact prompt for the next session.

## 0. Rules

Terms:

- Permanent context: the text that Claude Code loads into each session before the first message.
- Permanent weight: the text that one tool adds to the permanent context: MCP tool names, hook output at the start of a session, skill descriptions.
- Main session: the session in which the user gives you work. In this session you are the orchestrator.
- Subagent: an agent with its own context window that the orchestrator starts.
- Vault: the folder of markdown notes of the second brain.
- Setup log: the file `~/.claude/lean-harness/setup-log.md`.

Rules:

1. Do the phases of Part 1 in sequence. Do one phase in one session.
2. Part 2 needs phase 1. Skip the items of Part 2 for tools that are not installed.
3. Read only this file, the setup log, the reference sections of the current phase and the templates that its steps name.
4. You cannot run built-in slash commands. Examples are `/context`, `/memory`, `/mcp`, `/model`, `/advisor`, `/plugin`, `/hooks`, `/usage`, `/clear` and `/compact`. Ask the user to run the command and to give you the result. If a shell command does the same work, use it: `claude mcp list`, `claude plugin install`. You can start skills yourself, for example `/handoff` and `/graphify`. If a plugin command does not start, ask the user to run it.
5. Before you install a tool, use the install command or the checksum that its reference gives (D2 pins ponytail). Read the README of the tool only when the reference has no command, or when the command fails. From phase 2, give that work to the `web-researcher` subagent, because a README can be very long. For a Python tool, use `uv tool install` (CLI) or `uv run --no-project --with '<package>>=<version>'` (library). In a project with a `pyproject.toml`, uv without `--no-project` writes `.venv` and `uv.lock` into the project. Without a minimum version, uv can reuse an older cached release. Do not use `pip install` in the system Python.
6. Get a separate approval of the user before each of these actions:
    - the run of an install script of the type `curl … | sh`;
    - the addition, removal or deactivation of an MCP server or a plugin;
    - the entry of an API key or a license key, or the creation of an account;
    - the install of a tool from source or from a release binary, outside a package manager;
    - the setup of a tool that sends data to an external service (the usage metrics of Beads);
    - the start of a background service (the XERJ user unit, `loginctl enable-linger`);
    - a change to the md files that are in a project now.
7. Keep secrets out of md files, memory and the vault. Use environment variables, or the login or config command of the tool. The user enters each key in an own terminal. When you write an MCP server command or definition in the setup log, write a placeholder in place of each key or token. A server whose definition holds a key, or refers to one with `${VAR}`, stays where it is: do not move it into a subagent file. Tell the user.
8. Before you change the md files, hooks or config files of a project, protect the current state. In a git repository, if `git status --short` shows tracked changes, stop and ask the user to commit or stash them. Then commit only the md files that you will change (nothing to commit if git holds them), with a conventional commits message. The approval of the plan is the instruction to commit. Without git, copy each md file that you change to the backup folder below. Move content to a new location. Delete only the content that you can get from the code (section A1, step 3). The commit does not hold gitignored files, untracked files, the git hooks (their folder is `git rev-parse --git-path hooks`), `.git/config` and `.git/info/exclude`. Examples are `CLAUDE.local.md`, `.claude/settings.local.json`, `.mcp.json` and `.beads/PRIME.md`. Before you change one of them, copy it to `~/.claude/lean-harness/backup/<date>-part2-<project>/`. Rule 9 says what to do when the folder exists. If the folder holds the files of another project with the same name, use a folder with a number at the end.
9. Before each phase, back up the user configuration:
    - Copy each of these items that exists: `~/.claude/settings.json`, `~/.claude/CLAUDE.md`, `~/.claude/agents/`, `~/.claude/rules/`, the global ignore file (`git config --global core.excludesFile`; if it is empty, `~/.config/git/ignore`), `~/.basic-memory/config.json` (F3 changes it), and each skill folder that the phase changes.
    - Copy them to `~/.claude/lean-harness/backup/<date>-phase<N>/`. `<date>` has the form YYYY-MM-DD. Make the folder first (`mkdir -p`).
    - If the backup folder exists, it holds the original state: copy only the items that it does not hold, and do not replace an item that it holds.
    - Do not copy `~/.claude.json` (account data). Write the remove command of each MCP server that the phase adds in the setup log. Use the copies to find changes and to remove a tool.
    - The backup folder can hold keys. Keep it private: `chmod 700 ~/.claude/lean-harness/backup`. Do not commit it and do not share it.
10. A tool stays only if it operates and the user wants it (`references/overlaps.md` shows the overlaps and the licenses). If the user refuses a tool, skip it. If its verification fails and you cannot fix it, recommend its removal. Remove it after approval. Write the result and the cause in the setup log.
11. Install at user scope: plugins with `--scope user`, MCP servers with `-s user`, skills in `~/.claude/skills/`, subagents in `~/.claude/agents/`, settings in `~/.claude/settings.json`, CLIs with `uv tool install`, `npm install -g` or `brew install`, and the XERJ script or tarball (rule 6). Only Part 2 changes the files of a project. The tests of Part 1 write only gitignored files in `<guide>` (`.agent-out/`, `HANDOFF.md`), a scratch folder from `mktemp -d`, and the phase 3 test folder in the vault, `.sha` file and test project, each of which its test deletes. After each edit of `~/.claude/settings.json`, run `python3 -m json.tool ~/.claude/settings.json >/dev/null`. The one exception to the skill path: `graphify install --project` writes the Graphify skill into `.claude/skills/` of the project (C1, Part 2).
12. A line in `~/.claude/CLAUDE.md` or in a subagent can name only a tool that is installed. Add the line in the phase that installs the tool. If you remove the tool, remove the line. The exception: a sentence that only forbids the use of a tool can stay.

## Part 1. Environment

### Phase 1. Inventory and core configuration

No installs in this phase.

- Read: `references/a-permanent-context.md`, `references/d-delegation.md`, the section B2 and the section "Why this guide does not use RTK and Context Mode" of `references/b-input-compression.md`, and the section "XERJ node as a service" of `references/c-navigation.md` (C2).
- Separate approvals (rule 6): each removal or deactivation of an MCP server or a plugin (step 5), and each move of an MCP server into a subagent (step 7).
- Do:
    1. If `~/.claude/lean-harness/setup-log.md` does not exist, make its folder (`mkdir -p ~/.claude/lean-harness`) and copy `assets/setup-log.md` to it. Then write the guide path in "Settings". If the log exists, keep it. Continue this phase from the rows with the status "open".
    2. Run each check and write the result, as a version or "not found": `git --version`, `node --version`, `uv --version`, `python3 --version`, `curl --version`, `claude --version` (2.1.331 or later), `brew --version`. Homebrew and Node.js are optional: only Beads (E2) uses them, and one of the two is enough. If `npm prefix -g` is not writable, use `brew`, or ask the user to set a user prefix. Check that `~/.local/bin` is on the PATH (if it is not, tell the user to add it to the shell rc file, and stop until it is), and run `flock --version`, `setsid --version`, `timeout --version` and `sha256sum --version` (the XERJ hook and install need them, C2). Write whether systemd user services work: `systemctl --user --version` and `systemctl --user show-environment` (with the two `export` variables of C2) both exit 0. If a required tool is missing or too old, stop and tell the user what to install. If the operating system is not Linux, stop and tell the user.
    3. Take the inventory: `claude plugin list`, `claude mcp list`, `ls ~/.claude/skills ~/.claude/agents`, the hook names in `~/.claude/settings.json`, and `command -v bd markitdown graphify xerj`. Write the value of `bashOutputMaxChars` (a top-level setting) and of `BASH_MAX_OUTPUT_LENGTH` (in `env`) (B2), if they are set. Write the local MCP servers of other projects (`projects.*.mcpServers` in `~/.claude.json`) in the log. For each tool of the guide, write in the log what you found. If a hook or a plugin changes Bash commands or Bash output (for example RTK or Context Mode), write it in the log and tell the user that this guide does not use such a tool (B, "Why this guide does not use RTK and Context Mode"). The user decides. Get the removal steps from the README of the tool. Rule 6 applies.
    4. Do rule 9.
    5. A2 for the user-level MCP servers and the plugins. Show the table: server or plugin, decision. After approval, run `claude mcp remove <name> -s user` for a server in the user configuration. Add a claude.ai connector or a plugin server to `deniedMcpServers` (A2, step 3). Disable a plugin with the command of A2, step 5.
    6. A1 for the user level: make `~/.claude/CLAUDE.md` from `assets/claude-md.user.md` (rule 12). Write only the lines that name no tool of phase 2 or 3: the orchestrator line (without `doc-converter`), the 30-line, the advisor, Code changes, Follow-up, README, Commits and Web lines. Phase 2 and 3 add the other lines (rule 12). Add `disable-model-invocation: true` to the skills in `~/.claude/skills/` that only the user starts (A1, step 7). Ask the user for the `paths` of each file in `~/.claude/rules/`. If the user wants a rule always loaded, move its text into CLAUDE.md.
    7. D and the subagents:
        1. D1 and D2: ask the user to run `/model opus` and `/advisor fable` (D1). If the user chooses another model or no advisor, write the choice in the D row of the setup log. With no advisor, remove the advisor line from `~/.claude/CLAUDE.md`. Add `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` to `env` in `~/.claude/settings.json` (D2).
        2. Make the subagents `scout`, `log-digester`, `test-runner`, `web-researcher`, `implementer` and `reviewer` in `~/.claude/agents/`. Make `implementer` without the `skills` field and with the body sentence "Obey CLAUDE.md.": phase 2 adds the skill.
        3. Remove from `scout` what names a tool that is not installed: the `hooks` block, the sentence about `GRAPH_REPORT.md`, the two lines that start with "For names, symbols" and "If `xs` says", the tags `[xerj]` and `[graph]`, the tool `mcp__basic-memory__bm_search` in `tools` and the three lines about past decisions (Basic Memory, phase 3). Shorten the line "Use grep only for ..." to "Use grep for exact text in files."
        4. Move each MCP server that only one role uses into the `mcpServers` field of that subagent, unless rule 7 keeps it in place.
    8. Global gitignore: if `git config --global core.excludesFile` is empty, make the folder (`mkdir -p ~/.config/git`) and set it to `~/.config/git/ignore`. Add `.agent-out/`, `HANDOFF.md` and `.beads/` to the file that `core.excludesFile` names.
- Verify: `python3 scripts/md_budget.py --project .` gives exit code 0 and shows `~/.claude/CLAUDE.md` with a maximum of 40 lines.
- After restart: ask the user to run `/model`, `/advisor` and `/mcp` (rule 4). The main model is opus and the advisor is fable, or they are the choice of the user that the setup log records. Only the approved servers are listed. `claude plugin list` shows as enabled only the plugins that this guide installs and the plugins that the user approved. `CLAUDE_CODE_SUBAGENT_MODEL` is set in `~/.claude/settings.json`. In a new `git init` repository in a `mktemp -d` folder (not in `<guide>`, whose `.gitignore` matches these paths), `git check-ignore -v .agent-out/x HANDOFF.md .beads/x` matches all three, and each match names the file of `core.excludesFile`. Delete the folder. The user runs `/agents`: the six subagents are listed with no error. A test call of `scout` (message from `assets/delegation-message.txt`; goal "List every heading of `SETUP.md` with its line number."; output file `.agent-out/setup-test/headings.md`) returns a maximum of 10 lines and that path.

### Phase 2. Process, input compression and navigation

- Read: `references/a-permanent-context.md` (the A1 re-check and A2, step 3), `references/d-delegation.md`, `references/e-process.md`, `references/b-input-compression.md`, `references/c-navigation.md` and the licenses in `references/overlaps.md`.
- Separate approvals (rule 6): the handoff skill (git clone), the ponytail skill (download from GitHub), the plugin prompt-improver, the install script or the release binary of XERJ, the start of the XERJ user service and `loginctl enable-linger` (rule 6), and the first bd command (E2). Tell the user about the license of XERJ.
- Do, one tool after the other:
    1. handoff (E3). Add the "Compact instructions" section of `assets/claude-md.user.md` and the line about `/handoff` to `~/.claude/CLAUDE.md`.
    2. ponytail skill (D2). Do the install, the preload and the CLAUDE.md line of D2.
    3. Beads CLI (E2): install it with the command of E2. `bd init --stealth` and `bd setup claude --stealth` are in Part 2. Add its line to "Harness protocol".
    4. prompt-improver (E4), with `--scope user`. Add its item to "Harness protocol" (`assets/claude-md.user.md`).
    5. Quiet commands and the output limit (B1, B2). Add the routing line for shell output from `assets/claude-md.user.md` to `~/.claude/CLAUDE.md`. If phase 1 found a value of `bashOutputMaxChars` or of `BASH_MAX_OUTPUT_LENGTH`, tell the user and recommend its removal (B2). The user decides. Record the decision in the row of `bashOutputMaxChars` in the prerequisites table of the setup log. The quiet commands of each project are in Part 2.
    6. MarkItDown (B3): install it with the command of B3. Make the `doc-converter` subagent from the pattern `assets/agents/scout.md`. Add `doc-converter` to the list of subagents in "Harness protocol" and add its routing line.
    7. Graphify CLI (C1): install it with the command of C1. The skill and the graph are in Part 2.
    8. XERJ (C2). Without the install script, use the release tarball with its sha256. Set `XERJ_DISABLE_FEEDBACK=true` in `env`. `env` loads at the next session, so in this session give the variable inline to the install script and to each `xerj` command. If systemd user services work (phase 1, step 2), run the node as a user service and enable it (C2, "XERJ node as a service"). Ask the user before `loginctl enable-linger`. Without systemd user services, tell the user to start the node by hand at login with the command of C2 ("XERJ node as a service", last bullets), write "XERJ: no service, started by hand" in the log, and do not skip XERJ. The index is in Part 2.
    9. Do the parts of Graphify only if Graphify is installed, and the parts of XERJ (`xs`, the hook, the tags, the permissions, the routing line) only if XERJ is installed. For a tool that the user refused or that you removed, keep the phase 1 version of the line (step 7.3). Restore in `scout` what phase 1, step 7 removed: the sentence about `GRAPH_REPORT.md`, the two lines that start with "For names, symbols" and "If `xs` says", the tags `[xerj]` and `[graph]` and the `hooks` block. Replace the line "Use grep for exact text in files." with the full line "Use grep only for ..." of the template. Install `xs` and the hook script with the two `install` commands of C2 ("Scout and the index"). Add `Bash(xs:*)` and `Bash(xs *)` to `permissions.allow` in `~/.claude/settings.json`: without them a session with default permissions refuses `xs`. Add the routing line for scout (`assets/claude-md.user.md`) to `~/.claude/CLAUDE.md`. In that line, keep the clause "without systemd the user starts it by hand" only when systemd user services do not work. Otherwise delete the clause.
- After restart (an item for a tool that the user refused or that you removed is "not applicable: <status>" (rule 10): do not install the tool to pass it):
    - `seq 1 20000` in Bash gives a file path and a preview, not the numbers (B2; not applicable while a plugin or a hook that changes Bash output is enabled, or while the user keeps a higher `bashOutputMaxChars` on purpose; write that in the log).
    - The user sends the prompt `fix the error`, and prompt-improver asks questions.
    - `markitdown` converts a test PDF (the user gives it) into `.agent-out/md/`.
    - `bd --version`, `graphify --help` and `xerj --version` operate.
    - `command -v xs xerj` prints both paths.
    - `xerj status --prefix <unused prefix>` does not exit with 2 (a running node with no index for that prefix exits 1 and prints `no autoindex run is recorded`; sources.md).
    - With the service: `systemctl --user is-enabled xerj.service` (with the two `export` variables of C2) prints `enabled`, and, if the user agreed to linger, `loginctl show-user "$USER" -p Linger` prints `Linger=yes`.
    - `permissions.allow` in `~/.claude/settings.json` holds `Bash(xs:*)` and `Bash(xs *)`.
    - The user runs `/agents`: `doc-converter` is listed with no error.
    - `/handoff` makes `HANDOFF.md` with five sections.
    - In a git repository, give `implementer` this task: "Do not read files, do not start a skill, do not change files and do not commit. Quote rule 2 of your preloaded ponytail skill word for word, or reply none." Compare the reply with rule 2 of `~/.claude/skills/ponytail/SKILL.md` ("2. Already in this codebase ..."). They must match. If the reply is not "none", check in the reply or the transcript that it used no Read or Skill tool call.

### Phase 3. Memory

- Read: `references/f-memory.md`, `references/a-permanent-context.md` (the A1 re-check and A2, step 3) and `references/d-delegation.md`.
- Separate approvals (rule 6): the plugin obsidian-second-brain, the deactivation of its vault MCP server, the selection of the second-brain tool and the vault path, and Basic Memory. Tell the user these facts about Basic Memory (F3): the license, the size, the permanent weight of the MCP server and the deny of its tools that are not read-only.
- Do:
    1. Second brain (F1), with `--scope user`. Set `OBSIDIAN_VAULT_PATH` in `env` in `~/.claude/settings.json`. Before the approval, tell the user the permanent weight of the plugin (F1). Deactivate the vault MCP server of the plugin with `{"serverName": "plugin:obsidian-second-brain:vault"}` in `deniedMcpServers` (A2, step 3).
    2. Make the `brain-writer` subagent from `assets/agents/brain-writer.md`. Add three lines from `assets/claude-md.user.md` to `~/.claude/CLAUDE.md`: its line in "Harness protocol", the line "Only brain-writer writes vault notes; ..." and the line "If memories disagree, the vault wins over auto memory." Its notes must pass the validator of the vault plugin.
    3. Keep auto memory on. Tell the user why (F2).
    4. Basic Memory (F3):
        1. Install Basic Memory and register the server with the commands of F3, in the order of F3.
        2. Add `BASIC_MEMORY_NO_PROMOS=1` to `env` in `~/.claude/settings.json`.
        3. Add the tools that are not read-only to `permissions.deny` in the same file (F3). If `bm --version` is not 1.0.0, take the tool names from `/mcp`.
        4. Add the tool `mcp__basic-memory__bm_search` to `tools:` of `scout`, and add the three lines about past decisions from `assets/agents/scout.md` to its body. Add the routing line for past decisions to `~/.claude/CLAUDE.md`.
        5. The memory projects are in Part 2.
- After restart: the user runs `/agents`: `brain-writer` is listed with no error. Ask the user to run `/obsidian-second-brain:obsidian-init` in a session in the vault folder. If the folder `Projects/harness-test/`, the Basic Memory project `harness-test-brain` (`bm project list`) or the file `~/.claude/lean-harness/harness-test.sha` exists, stop. Ask the user for other names, or for the approval to delete what an earlier run of this test left. Use the other names in place of these names in the checks below. Make the folder `Projects/harness-test/` in the vault. The user approves the write prompt for that folder. Do not add a global `additionalDirectories` entry. `brain-writer` writes a test note there with the project name `harness-test`, and the validator shows no warning for it. `claude mcp list` does not show `plugin:obsidian-second-brain:vault`. Then do the checks of Basic Memory in this order (F3):
    1. `claude mcp list` shows `basic-memory` as connected, and `permissions.deny` in `~/.claude/settings.json` has its tools that are not read-only (F3).
    2. `(cd "$OBSIDIAN_VAULT_PATH/Projects/harness-test" && sha256sum *.md > ~/.claude/lean-harness/harness-test.sha)`
    3. `bm project add harness-test-brain "$OBSIDIAN_VAULT_PATH/Projects/harness-test"`
    4. `(cd "$OBSIDIAN_VAULT_PATH/Projects/harness-test" && sha256sum -c --quiet ~/.claude/lean-harness/harness-test.sha)` prints nothing: Basic Memory did not change the note.
    5. Give `scout` a search for a word of the test note. It must call `bm_search` with `project` "harness-test-brain" and the status filter, and must return the test note. Tell `scout` to say which route it used. The grep fallback is a fail of this check. The shell form of the same check is `bm tool search "<word>" --project harness-test-brain --filters '{"status":"active"}' --compact --page-size 5`.
    6. `bm project remove harness-test-brain`. Do not use `--delete-notes`. Then delete the folder `Projects/harness-test/` and the `.sha` file.
    7. Ask the user to run `/context` and record the weight of the `basic-memory` server.
    8. Write the result (pass or fail, and that the test folder was deleted) in the setup log.

### Phase 4. Check and report

No tool installs in this phase. The checks of phase 3 make and delete a test folder and a test project. The "After restart" checks of phase 3 ran in step 2 of the session procedure: read their result in the setup log and do not repeat them. Then do the check (section "Check", Part 1 items), except the last item. Give the report to the user: for each tool, its status and the open questions. That report is the last item: write in the setup log that you gave it. Then tell the user how to start Part 2.

## Part 2. Project onboarding

The user starts the session in the project root. Reads from `<guide>` can ask for permission: the user approves them for this session.

The project instruction file is the project `CLAUDE.md`, or `CLAUDE.local.md` when the project keeps its instructions there (for example a public repository). `md_budget.py` counts both, and `.claude/CLAUDE.md`, as the project file. Step 1 (A1) works on that file. First list the instruction files of the project: `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md`. If the project has `AGENTS.md` and none of the other three, ask the user before you create `CLAUDE.md` or `CLAUDE.local.md`. Tell the user why: with the default setting "Project instructions", Claude Code 2.1.277 or later reads `AGENTS.md` only when no `CLAUDE.md` or `CLAUDE.local.md` exists (sources.md). If the user agrees, make the file. Copy the commands and invariants of `AGENTS.md` into it. Do not import `AGENTS.md` with `@AGENTS.md` (A1). If the user does not agree, skip the project instruction file steps and write that in the setup log. Skip step 1. Do not write the lines "Memory name" and "XERJ prefix", because there is no file. Write the prefix in the setup log only. Skip the Verify items for the quiet commands, `xs --prefix` and "The project instruction file names the prefix". Skip the scout hook check of After restart: `xs` finds no prefix, exits with code 4 and allows grep. Write `<project>` in the "Done" cell of the setup log only. The orchestrator reads it there for the task messages to `scout` and `brain-writer`. The rest of Part 2 runs. If you made or changed the file, ask the user to run `/memory` (rule 4) after the change. Then compare the loaded files with the files that the user listed in A1, step 1. Each step and check below that names the project `CLAUDE.md` means the project instruction file. Steps 2 and 3 are the exception: they remove the text that `bd` and `graphify` write into `CLAUDE.md`.

If the setup log lists the project as onboarded, each step checks instead of running again (the Skipped rule below excepted):

- Step 2: `.beads/` exists. Run `bd ready`, and check `.beads/PRIME.md` and the SessionStart hook.
- Step 3: `graphify hook status` shows the hooks installed. Check the hooks and the graph.
- Step 4: the prefix has an index. Run `xerj status --prefix <prefix>`, and compare the installed hook block with `assets/xerj-hook-block.sh` (C2), because the installer skips a hook that holds the markers.
- Step 5: the vault folder and the memory project exist. Check them.
- If the "Skipped" cell of the row names a tool that is installed now, run its step in full. Then move the tool from "Skipped" to "Done".

If the project is not a git repository, ask the user to choose:

- `git init` and a baseline commit: do all steps.
- No git: do rule 8 without git. Skip step 2, because `bd init --stealth` runs `git init` itself, which would undo the choice of no git (tested, sources.md). In steps 3 and 4, skip only the git hooks (`graphify hook install`, the XERJ hook block), the `.gitattributes`, the `.gitignore` edit and its commit, and the check of the hook installer. Do the rest, with the XERJ index and the prefix. `xs` uses the current folder as the root when there is no git, so it reads the prefix from the instruction file there. Start every session in the project root. In a subfolder without git, `xs` finds no `CLAUDE.local.md` or `CLAUDE.md`, exits with code 4 at the prefix lookup, and allows grep. In Verify and After restart, skip the items marked (git). `implementer` has `isolation: worktree` and commits: tell the user that a code task here needs `git init` and a baseline commit first.

Write the choice in the setup log.

- Read: sections A1, A2 and B1, and the sections of the installed tools: E2, C1, C2, F1, F3.
- Approval: the change to the md files of the project, and each MCP server removal or deactivation of step 6 (rule 6).
- Before: do rule 8. If the project gitignores `.claude/` or CLAUDE.md, make a marker file (A1) with `mktemp`.
- Do. `<project>` is the folder name of the project root. If the setup log lists another project path with the same folder name, ask the user for a unique name and use it as `<project>`. Compare the names in lower case, with `_` as `-`. Write it in the "Done" cell and as the line "Memory name: `<project>`" in the project instruction file. `scout` and `brain-writer` do not load that file: give them `<project>` in each task message. If the user declined the project instruction file, read `<project>` from the "Done" cell.
    1. A1 for the project: bring the project CLAUDE.md to the structure of `assets/claude-md.project.md`, with a maximum of 60 lines. Keep the commands and the invariants. Write the build, test and lint commands in their quiet forms (B1). Run the build and lint commands one time, and give the test command to `test-runner`. Do not copy the lines of `~/.claude/CLAUDE.md` into the project. Leave the line "XERJ prefix" out: step 4 adds it.
    2. Beads: `bd init --stealth`, then `bd setup claude --stealth`. Examine CLAUDE.md and `.claude/settings.json`. Remove the Beads block (E2). Write `.beads/PRIME.md` (E2).
    3. Graphify: `graphify install --project`, then remove its CLAUDE.md text and, unless the user wants them, its Claude hooks (C1). Then run `graphify hook install` for the git hooks (C1). Add `graphify-out/` to `.gitignore` (skip this without git). Commit `.gitattributes` and only the lines that you added to `.gitignore` (C1), with a conventional commits message (the approval of the plan is the instruction). Run `graphify update .` (no LLM) to build the graph. For the LLM part, ask the user to start `/graphify .` in a separate session (C1).
    4. XERJ: choose a short `<prefix>` that no other project uses. Write it in the "Done" column of the setup log and in the project instruction file (the line "XERJ prefix" of `assets/claude-md.project.md`) before the index run. Check the node with `xerj status --prefix <prefix>`. If it is down, stop and ask the user (C2). Preview with `xerj autoindex map . --prefix <prefix>`, then run `xerj autoindex . --prefix <prefix>` with a long timeout or in the background: a run can take longer than the Bash timeout of 120 s. Read its last line (`xerj-done ...`). Exit code 3 with `reason=completed-with-junk` is normal. After `reason=stale-resume-plan`, run the command again with `--fresh`. Install the hook block `assets/xerj-hook-block.sh` with the installer of C2 for the refresh. Tell the user about each hook that the installer skipped.
    5. Vault: make `Projects/<project>/` in the vault and add it to `permissions.additionalDirectories` in `.claude/settings.local.json`. If the folder already has notes, run the note check of F3 first. Then run `bm project add "<project>-brain" "$OBSIDIAN_VAULT_PATH/Projects/<project>"` with the project name in lower case (F3). Notes that `brain-writer` writes in the same session need `bm project index "<project>-brain"` (F3).
    6. A2 for the local MCP servers of the project in `~/.claude.json` and for the servers in `.mcp.json` of the project (rule 6). If `.mcp.json` is tracked by git, do not edit it: other developers share it. Add the name of the server to `disabledMcpjsonServers` in `.claude/settings.local.json` (sources.md). If it is not tracked, run `claude mcp remove <name> -s project`. Write the add command of each removed server, or the name that you disabled, in the setup log.
- Verify (the items marked (git) need git):
    - `python3 <guide>/scripts/md_budget.py --project .` gives exit code 0.
    - The commands of the project instruction file are in their quiet forms (B1). Each form keeps the exit code of its command. To check, run the quiet form once with `false` in place of the test command. Expect a non-zero exit code. The build and lint commands operated in this session. `test-runner` ran the test command.
    - (git) `bd ready` operates and `git status --short` shows no file in `.beads/`.
    - (git) `graphify hook status` shows the four hooks `installed`.
    - `graphify-out/GRAPH_REPORT.md` exists. If the repository is empty, report "not applicable yet".
    - (git) `post-commit`, `post-merge`, `post-checkout` and `post-rewrite` each hold the block of `assets/xerj-hook-block.sh`, or the installer told the user that it skipped the hook.
    - `xs --prefix` prints the prefix.
    - `xerj status --prefix <prefix>` shows `verdict: fresh`, the last `xerj-done` line of the index run has no `stale-resume-plan`, and `xerj search "<topic>" --prefix <prefix>` returns passages with paths.
    - (git) The hook log. In the check (section Check), do not run this test: read its result in the setup log. Otherwise add a line with a unique word to an indexed file, so that `xerj status` no longer shows `verdict: fresh`. Run `"$(git rev-parse --git-path hooks)/post-commit"` directly. If the installer skipped `post-commit`, run another of the four hooks that holds the block. If it skipped all four, write "not testable now". The job is detached and logs only when a run ends (about 2 s after one changed file, about 80 s for a full index). Poll for up to 10 minutes. Pass when `~/.cache/xerj-autoindex.log` has a new line `xerj-done ok=true` and `xerj search "<the word>" --prefix <prefix>` returns the file. The log lines carry no prefix, so only the search shows that this run indexed the change. At the end of the 10 minutes with no hit, write "fail" and the lines if the log has a new `xerj-done` with `ok=false` in a block whose line `autoindex: ... under <root>` names this project. Otherwise write "pending, check again next session" and add the lines (a queued job can wait for the lock for 2 hours). Undo the change. Then run `xerj autoindex . --prefix <prefix>` and check `verdict: fresh`; write that verdict in the setup log. If the status stays fresh after the edit, write "not testable now". Write the result in the setup log. The graphify log is `~/.cache/graphify-rebuild.log`.
    - The project instruction file names the prefix.
    - The vault has `Projects/<project>/`, `permissions.additionalDirectories` in `.claude/settings.local.json` lists it, and `bm project list --json` lists the lower-case `<project>-brain` (the table form is cut in a narrow terminal, sources.md).
- After restart: tell the user to start a new session in the project and to give a work prompt, not the prompt of Part 2. Then (git) the start text shows the lines of `.beads/PRIME.md`. In that session, give `scout` a task that starts with a grep: the first Bash or Grep call gets the deny text of the scout hook (it names `xs` and the prefix), and the second is allowed. Tell the user to run `/hooks` and to confirm the project hooks that you kept. Write these checks in the setup log with the project path. In this session, write the kept project hooks there too, so that the check can compare them with `/hooks` (section Check).
- Log: add a row to "Onboarded projects". Name each tool that you skipped in the "Skipped" cell. Tell the user which project files changed. Tell the user that these parts have an undo command: the blocks of Graphify and XERJ in the git hooks (C1, C2), the XERJ index (C2) and the memory project (F3). The index and the memory project have no copy. Do not push.

## Check

If the user asks for the check, do the items in `references/acceptance-check.md`: the Part 1 items, and the Part 2 items if the session runs in an onboarded project. Report the result of each item. Write each failure in the setup log. Change only the setup log, and a scratch folder from `mktemp -d` that you delete. The check needs no plan approval and no restart.

## File map

| Section | File |
| --- | --- |
| 1. Ontology of methods | [references/ontology.md](references/ontology.md) |
| A. Permanent context (A1, A2) | [references/a-permanent-context.md](references/a-permanent-context.md) |
| B. Compression of incoming data (B1 to B3) | [references/b-input-compression.md](references/b-input-compression.md) |
| C. Navigation (C1, C2) | [references/c-navigation.md](references/c-navigation.md) |
| D. Delegation (D1 to D4) | [references/d-delegation.md](references/d-delegation.md) |
| E. Process and session hygiene (E1 to E4) | [references/e-process.md](references/e-process.md) |
| F. Long-term memory (F1 to F3) | [references/f-memory.md](references/f-memory.md) |
| Overlaps, licenses | [references/overlaps.md](references/overlaps.md) |
| Check | [references/acceptance-check.md](references/acceptance-check.md) |
| Sources | [references/sources.md](references/sources.md) |

## Templates

| File | Destination |
| --- | --- |
| `assets/setup-log.md` | `~/.claude/lean-harness/setup-log.md` |
| `assets/claude-md.user.md` | the structure of `~/.claude/CLAUDE.md` |
| `assets/claude-md.project.md` | the structure of the project `CLAUDE.md` |
| `assets/agents/scout.md` | `~/.claude/agents/scout.md` |
| `assets/agents/web-researcher.md` | `~/.claude/agents/web-researcher.md` |
| `assets/agents/implementer.md` | `~/.claude/agents/implementer.md` |
| `assets/agents/reviewer.md` | `~/.claude/agents/reviewer.md` |
| `assets/agents/brain-writer.md` | `~/.claude/agents/brain-writer.md` |
| `assets/delegation-message.txt` | the message that you send to a subagent |

The templates show the final state, after phase 3. Before that phase, apply rule 12. The templates are in English because the model reads them in each session or at each delegation. Replace the angle-bracket values in `assets/setup-log.md`, `assets/claude-md.project.md` and `assets/delegation-message.txt`. Keep them in the agent files and in `assets/claude-md.user.md`: the agent or Claude fills them at run time. Keep the size.

Make `doc-converter`, `log-digester` and `test-runner` from the pattern `assets/agents/scout.md`. Change the description, the tools and the first five lines of the body. Remove the `hooks` block and the `xs` lines: only `scout` has a hook. Remove the three lines about past decisions, because only `scout` searches Basic Memory. If a model does not support the `effort` value, remove the field. If the Claude Code build has no Grep and Glob tools (D2), remove them from `tools`.

## Scripts

`scripts/md_budget.py` measures the limits of section A1: the lines of `~/.claude/CLAUDE.md`, of the project CLAUDE.md files and of the CLAUDE.md files in its parent directories, the rules without `paths`, and the `@import` lines:

```bash
python3 <guide>/scripts/md_budget.py --project <project root>
```

The exit code is 0 when all limits are satisfied, and 1 when one is not. It is 2 on a usage error, for example a project path that is not a directory. The script only reads files. The script shows two types of warning, and a warning does not change the exit code. The first is a possible `@import` whose file it did not find: examine it yourself. The second is `no CLAUDE.md found in <project>`. A rule counts as a rule with `paths` only when its header is closed and `paths` has a pattern. An unquoted pattern that starts with `*` does not count, because YAML cannot read it: put the pattern in quotes. This check is a heuristic, not a YAML parser. `python3 <guide>/scripts/test_md_budget.py` and `python3 <guide>/scripts/test_md_budget_collect.py` run its cases. Its known gaps are in a comment at the end of that file.

`scripts/check_setup.py` is a read-only check. Run `python3 <guide>/scripts/check_setup.py [--project <dir>] [--exceptions <file>]`. It exits 0 when nothing fails, 1 when one item fails and 2 on a usage error. The default exceptions file is `~/.claude/lean-harness/check-exceptions.txt`. It compares the hook blocks, the installed `xs` and hook script, the agents, the user instruction file, `.beads/PRIME.md` and the template sizes with the files of this guide, and it prints `ok`, `FAIL`, `excepted` or `not checked` per item. `python3 <guide>/scripts/test_check_setup.py` runs its cases.

`scripts/xs` and `scripts/scout_first_grep.py` belong to `scout`: phase 2 installs them (C2, "Scout and the index"). `sh <guide>/scripts/test_xs.sh` and `python3 <guide>/scripts/test_scout_first_grep.py` and `python3 <guide>/scripts/test_scout_first_grep_units.py` run their cases.

`scripts/harness_metrics.py` is a maintenance tool for the user, not a step of a phase. It counts, per period, the typed prompts, the prompt-improver injections, the runs of `scout` (index searches, search greps, `GRAPH_REPORT.md` reads), the messages to `scout` and the failed launches of `implementer`. With `--xerj --tools-dir <dir>` it also shows the freshness of the indexes. It reads the local transcripts of Claude Code only and sends nothing:

```bash
python3 <guide>/scripts/harness_metrics.py --since <date> --until <date>
```

`python3 <guide>/scripts/test_harness_metrics.py` and `python3 <guide>/scripts/test_harness_metrics_parse.py` run its cases.
