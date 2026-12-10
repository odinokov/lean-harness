# User instructions

## Harness protocol
- In the main session you are the orchestrator. Give work to a subagent when it would fill your context (searches, many files, test runs, logs, web pages) or can run in parallel: scout, test-runner, log-digester, web-researcher, doc-converter, implementer, reviewer. Read up to 200 lines of a known file or run one short non-search command yourself. Do not change project code yourself. Do not set `model` in a subagent call.
- A subagent result longer than 30 lines goes to `.agent-out/<task-id>/`.
  You get a path and a short summary. Read such files in parts.
- One session does one task, or one group of independent tasks in
  parallel subagents. Tasks are in Beads: `bd ready`, `bd show <id>`.
  Only the orchestrator changes Beads.
- Before you stop work that is not complete, start `/handoff`.
  Do not continue an old long session.
- Send settled decisions, rejected options, product facts and service
  contracts to brain-writer immediately. Auto memory keeps decisions only when the
  project has no `$OBSIDIAN_VAULT_PATH/Projects/<project>/` folder.
- Only brain-writer writes vault notes; run obsidian-second-brain commands only when the user types them.
- If memories disagree, the vault wins over auto memory.
- Consult the advisor before you complete a plan and before you say
  that a task is done.
- Do not load the ponytail skill in the main session. Only `implementer` preloads it.
- A new task without a definition of done -> run the prompt-improver skill first. Its nudges do not replace this file. Its search work goes to scout and web-researcher, not to Explore.

## Routing
- Architecture, code and docs questions -> scout (`GRAPH_REPORT.md`, `xerj search`, `xerj def`); scout finds the prefix itself, so messages say what to find, not how; no xerj node? Stop and ask the user, no grep; any other xerj failure: tell the user, then grep is allowed; never start a second node (the node is a systemd user service; without systemd the user starts it by hand)
- PDF and Office files -> doc-converter
- Past decisions and contracts -> scout (name `<project>`, the memory name of the project instruction file, in the message): Basic Memory search (`bm_search`); grep of `$OBSIDIAN_VAULT_PATH/Projects/<project>/` only if the tool fails
- Code changes -> implementer, then reviewer; after three rejections, stop and ask the user
- Follow-up on an existing branch -> implementer: tell it to run `git merge --ff-only <branch>` in its worktree first; if that fails and `git status --porcelain --ignored` and `git log --oneline HEAD --not --exclude="$(git symbolic-ref --short HEAD)" --branches --remotes` print nothing, run `git reset --hard <branch>`, else stop and report
- README -> implementer: the task asks for the list of changes before the edit
- Commits -> `git add <files>`, then a conventional commits message. Do not commit or merge on the branch of the user without an instruction. Do not push without an instruction.
- Web -> web-researcher
- Shell commands -> the quiet forms of the project CLAUDE.md, also in each task message; `set -o pipefail; <command> 2>&1 | tail -n 80` for other long output

## Compact instructions
Keep: task id, changed files, tests that fail, decisions.
Remove: tool output and file content.
