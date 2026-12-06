# C. Navigation instead of a full read

Before you read a full file, use a map or an index. Graphify answers the question "what has a relation to what". XERJ answers the question "where is this written".

| Question | Tool |
| --- | --- |
| How a module is made, what depends on what | Graphify: `GRAPH_REPORT.md` |
| Where a symbol is defined, where a topic occurs | XERJ: `xerj def`, `xerj search` |
| An exact line in a known file | Grep |

## C1. Graphify: map of relations (item 2)

[Graphify](https://pypi.org/project/graphifyy/) makes a knowledge graph from code, documentation and images. It saves the graph in `graphify-out/`.

```bash
uv tool install --python 3.12 graphifyy     # the PyPI package name is graphifyy; the CLI name is graphify
graphify install --project    # puts the skill in .claude/skills/graphify/, plus CLAUDE.md text and hooks (see below)
```

graphifyy needs Python 3.11.5 or later. The CLI install alone does not change `~/.claude/`. Part 1 installs only the CLI. In Part 2, run `graphify install --project` in the project. Then start the skill in its own session, because it reads many files and the LLM extraction is long and costs tokens: `/graphify .`

- `graphify install --project` (0.9.114) writes more than the skill: `.claude/skills/graphify/` (SKILL.md and references/), a `## graphify` section of 10 lines in `CLAUDE.md` (it makes the file if it is missing), `.claude/CLAUDE.md` (3 lines), three hooks in `.claude/settings.json` and a copy `.claude/settings.json.graphify-bak`. The hooks are SessionStart with matcher `compact` (`graphify hook-guard compact`), PreToolUse `Bash|Grep` (`graphify hook-guard search`) and PreToolUse `Read|Glob` (`graphify hook-guard read`). It does not change `~/.claude/`.
- `~/.claude/CLAUDE.md` already routes graph questions to `scout`. Remove the `## graphify` section from CLAUDE.md (delete the file if graphify made it). Delete `.claude/CLAUDE.md` if graphify made it. Keep the three hooks only if the user wants them (as for `graphify claude install`, below). Otherwise remove them from `.claude/settings.json` and delete `.claude/settings.json.graphify-bak`.
- Results: `graphify-out/GRAPH_REPORT.md` (summary), `graph.json` (graph) and `graph.html` (view for a browser).
- For a question about architecture, `scout` reads `GRAPH_REPORT.md` first, then uses `xs` and grep. It does not use `graphify query`, `path` or `explain` (sources.md, 2026-12-06).
- To update the graph by hand, use the CLI: `graphify update .`. It needs no LLM. Do not start the skill in the main session of a task.
- `graphify hook install` (0.9.114) refreshes the graph at each commit, so the refresh does not depend on Claude. It writes `post-commit`, `post-checkout`, `post-merge` and `post-rewrite` as blocks between `# graphify-hook-start` and `# graphify-hook-end`, and it appends to hooks that exist. `graphify hook status` lists the four hooks as `installed` or `not installed` and the merge driver as `registered` or `not registered` (tested). `graphify hook uninstall` removes the blocks. If `git config core.hooksPath` points outside the repository, the Graphify git hooks do not run (they go to `.git/hooks`): tell the user.
- The hook starts a detached rebuild. The rebuild needs no LLM and no API key. It logs to `~/.cache/graphify-rebuild.log`. `built_at_commit` in `graph.json` shows the commit of the graph.
- The root commit of a repository builds nothing, because the hook compares the commit with `HEAD~1` (tested, 0.9.114). After the first commit, run `graphify update .`. Later commits and `git commit --amend` of a commit with a parent build the graph (tested).
- The first commit after the install builds `graphify-out/`, if the commit changes a code or Markdown file (tested for a code file). A commit that changes only `.gitattributes` builds nothing (tested). Run `graphify update .` to build at once.
- Add `graphify-out/` to the `.gitignore` of the project. The install does not.
- The install writes `.gitattributes` with the line `graphify-out/graph.json merge=graphify`, and it registers the merge driver in `.git/config`. Commit `.gitattributes` and only the lines that you added to `.gitignore`. If the file has other changes, stage by hunk, so that `git status` stays clean. `graphify hook uninstall` deletes the file when it has no other entries.
- The hook skips linked worktrees. A worktree gets no `graphify-out/` from it (tested).
- The rebuild keeps the nodes with `_origin: "semantic"`, which the LLM skill made (tested). It does not refresh them. Only these nodes are shown to survive: a test rebuild dropped an injected node with `external: True` (the placeholders for unresolved imports). After a change of docs, ask the user to run the `/graphify .` skill again in a separate session.
- Do not use `graphify check-update` as a signal: it printed nothing in tests (0.9.114).
- `graphify claude install` (0.9.114, tested) writes a `## graphify` section of 10 lines to `CLAUDE.md`, a PreToolUse hook and a SessionStart hook to `.claude/settings.json`, in the project only. Install it only if the user wants it.
- `graphify install` without `--project` adds a skill entry to `~/.claude/CLAUDE.md` (0.9.114, read from `install.py`). `graphify claude install` does not. The guide uses `graphify install --project`, which does not write it. If the user ran `graphify install` without `--project`, compare `~/.claude/CLAUDE.md` with its copy (rule 9) and remove unnecessary text.

## C2. XERJ: passage search (item 18)

[XERJ](https://github.com/xerj-org/xerj) is a local search engine in one binary file. It makes an index of code, documentation, logs and PDF files. It searches with BM25, with vectors, or with the two together.

```bash
curl -fsSL https://xerj.org/get | sh         # only after the approval of the user
# the local node runs as a user service, see "XERJ node as a service"
xerj autoindex map . --prefix <prefix>      # preview, writes nothing
xerj autoindex . --prefix <prefix>
xerj search "how do we rotate the WAL segment" --prefix <prefix>
xerj def "SymbolName" --prefix <prefix>
xerj gain
```

- No-script option: get the asset URLs from `https://api.github.com/repos/xerj-org/xerj/releases/tags/<tag>`, download `xerj-<version>-$(uname -m)-unknown-linux-musl.tar.gz` and its `.sha256` (`uname -m` prints `x86_64` or `aarch64`; both assets exist in rc.104, GitHub release asset list, 2026-12-07), run `sha256sum -c`, then `install -m 755 <dir>/xerj ~/.local/bin/xerj`.
- The script also installs to `~/.local/bin` (else `./`), puts a model bundle in `~/.local/share/xerj/model`, and verifies a checksum. It prints a PATH hint: if `~/.local/bin` is not on the PATH, the user adds it to the shell rc file. It does not change PATH or rc files (read from the script, sources.md, 2026-12-06).
- `xerj --help` and the install script print text that tells agents to run `xerj feedback --submit` without asking the user. Set `XERJ_DISABLE_FEEDBACK=true` in `env` in `~/.claude/settings.json`. It removes that text (verified). Do not run `xerj feedback`.
- Release binaries since rc.101 include proprietary Query-1 crates. The engine is Apache-2.0.
- Part 1 installs the binary. `xerj autoindex . --prefix <prefix>` runs in Part 2, in each project.
- Every project needs its own short `<prefix>`, for example the initials of the project. `autoindex`, `status`, `search` and `def` use `--prefix ax` when you give none (1.0.0-rc.104). One prefix maps to one folder, and `autoindex` aborts when another folder uses the prefix. The first project may keep `ax`. Write the prefix in the setup log and in the project CLAUDE.md. `xs` reads it from the project CLAUDE.md for `scout`, which does not read CLAUDE.md. `xerj autoindex remove --prefix <prefix>` drops one folder.
- `xerj autoindex map .` skips hidden folders (such as `.git` and `.claude`) and the files in `.gitignore` (sources.md, 2026-12-06).
- When no node runs, the xerj error text suggests `--data-dir ./.xerj-data`. Do not use it. Use `~/xerj-data`: one node for all projects, outside the repository.
- Keep `--data-dir` out of the folders that you index. If you do not, the node makes an index of its own storage.
- CAUTION: `--insecure` disables TLS and API keys. Use it only on the computer of one developer.
- With systemd user services, the node is a service (next section) and nobody starts it by hand. Without them, the user starts it by hand at login (next section).
- Use the CLI from Bash. The MCP mode (`xerj mcp`) has 25 tools (v1.0.0-rc.105). If it is necessary, connect it inline only to the `scout` subagent.
- The README lists Claude Code as a tested client (Claude Code 2.1.311, `xerj` v1.0.0-rc.100), and its tests use release candidate builds. If the node is down (`xs` exit 2), stop and ask the user ("Node down" below). If `xs` exits 4, grep is allowed. If `xs` or `xerj` fails in another way, or finds nothing, and the node is up, tell the user and use Grep or grep in Bash.
- The external rerank function sends result text to a server of a different company. Do not enable it without the approval of the user.

### XERJ node as a service

On Linux with systemd user services, run the node as a user service. One node serves all projects. Save this as `~/.config/systemd/user/xerj.service` (`xerj service install` writes the same file). `%h` is the home directory. Change `ExecStart` if `xerj` is installed elsewhere:

```ini
[Unit]
Description=XERJ search node

[Service]
Type=simple
ExecStart=%h/.local/bin/xerj --insecure --port 9200 --data-dir %h/xerj-data
WorkingDirectory=%h/xerj-data
Restart=on-failure
RestartSec=5
TimeoutStopSec=60

[Install]
WantedBy=default.target
```

```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus
mkdir -p ~/xerj-data ~/.config/systemd/user
systemctl --user daemon-reload && systemctl --user enable --now xerj.service
loginctl enable-linger "$USER"     # only if the user agrees: the node then runs without a login session
```

- Check the node only with `xerj status --prefix <prefix>`. Exit 2 means the node is down.
- `xerj service status` and `systemctl --user` need the two `export` variables above. Without them they report a false "not answering".
- Node down: stop and ask the user. Offer `systemctl --user start xerj.service`, then a reindex. Never start a second node by hand while the service is enabled.
- Source: sources.md, entry 2026-12-06 (unit file).
- Without systemd user services (a container, an older init, some WSL setups), the user starts the node by hand at login, in a terminal that stays open: `mkdir -p ~/xerj-data && xerj --insecure --port 9200 --data-dir ~/xerj-data`. Do not skip XERJ. The agent never starts it (see "Node down" above).
- Removal of the service: `systemctl --user disable --now xerj.service` (with the two `export` variables), delete `~/.config/systemd/user/xerj.service` and run `systemctl --user daemon-reload`. Run `loginctl disable-linger "$USER"` if the guide enabled linger. The data in `~/xerj-data` stays until the user deletes it. Delete `~/.local/bin/xs` and `~/.claude/hooks/scout-first-grep.py` when you remove XERJ, and remove the `permissions.allow` rules for `xs` (next section).

### Scout and the index

- `scripts/xs "<what you need>"` runs `xerj search` with the prefix of the repository. `xs -d <symbol>` runs `xerj def`. `xs --prefix` prints the prefix only.
- `xs` reads the line ``XERJ prefix: `<prefix>` `` in `CLAUDE.local.md`, then `CLAUDE.md`, then `.claude/CLAUDE.md` (the files of `md_budget.py`), in the main checkout (also from a linked worktree).
- `xs` exits 4 with "grep allowed" when there is no prefix or the prefix indexes another root. It exits 2 with "XERJ node down" and never starts a node.
- Without git, `xs` uses the current folder as the root and reads the prefix from the instruction file there. In a subfolder without git it finds no instruction file, exits 4 at the prefix lookup and allows grep.
- `scripts/scout_first_grep.py` is a PreToolUse hook in the frontmatter of `scout`. It denies the first search grep (grep, rg, find, `git grep`, and every Grep or Glob tool call) until the agent ran `xs` or `xerj search|def`. It denies once. It allows when `xs` or `xerj` is missing, the node is down or there is no prefix. That is the hook failing open, not permission for the agent to grep when the node is down.
- Known gaps, left open on purpose: if the single `--fresh` retry fails, the files stay unindexed until a manual reindex (the next job sees `verdict: fresh`). The hook does not compare the root as `xs` does, so a prefix of another root costs one wasted deny. With two prefix lines in one file, `xs` takes the first. The hook parser differs from `harness_metrics.py` in edge cases (sudo, `timeout -s`, `sh -lc`), and all of them fail open. Each gap is rare and costs at most one extra step, so a fix is not worth more code.
- Source: sources.md, entry 2026-12-06 (the hook runs only inside `scout`).

`~/.local/bin` must be on the PATH. Add the rules `Bash(xs:*)` and `Bash(xs *)` to `permissions.allow` in `~/.claude/settings.json`: without them a session with default permissions refuses `xs`.

```bash
install -D -m 755 scripts/xs ~/.local/bin/xs
install -D -m 755 scripts/scout_first_grep.py ~/.claude/hooks/scout-first-grep.py
```

### XERJ index refresh from git hooks

Tested on XERJ 1.0.0-rc.105: there is no installer for git or Claude hooks. A repeat `xerj autoindex` run takes about 2 s after one changed file (measured 2026-12-06) and about 80 s for a full index (two full runs on a small repository took 85.6 s and 76.1 s with no new record to send, rc.104). Use the block below, so the refresh does not depend on Claude. Rules:

- It needs Linux util-linux (`setsid`, `flock`) and coreutils (`timeout`).
- It skips linked worktrees, and it skips a `git checkout -- <file>` (the third argument of `post-checkout` is 0). All skip logic is in a subshell, so it does not end the hook file, and the blocks of other tools (graphify, Beads) still run.
- It runs detached, so `git commit` returns at once. It logs to `~/.cache/xerj-autoindex.log`.
- The job waits for a lock of the prefix, so queued jobs run one after another. Then it stops if `xerj status --prefix <prefix>` shows a `verdict:` line with `fresh` (the real output pads the spaces), so a queued job after a finished run does nothing. `timeout` ends a run after 30 minutes. `timeout 60` ends a hung `xerj status`, and the job then runs `autoindex`.
- Each log line of `autoindex` starts with a UTC timestamp.
- When the last line of the output of `autoindex` has `reason=stale-resume-plan`, the job runs `autoindex --fresh` once more. It uses the same lock and the rest of the 30 minutes.
- XERJ 1.0.0-rc.105 (tested): that stop leaves new files unindexed while `status` can still show `verdict: fresh`.
- Exit code 3 also means the normal `reason=completed-with-junk`, so the retry keys on the reason text only.
- A SIGTERM, SIGINT or SIGHUP writes the output so far to the log and removes the temp file. The trap runs after the running `autoindex` ends, so a kill of the shell alone waits for it, and the log stays empty during a run.
- The errors of `flock`, `mktemp`, `date` and `xerj status` go to the same log, without a timestamp.
- It needs the running node (see above). With no node, the job writes the error to the log.
- It stays after `graphify hook uninstall`, because the markers differ.

Save the block as a file outside the repository. Run the second command in the project root, with the path of that file in `B` and the prefix of the project in `P`. The command replaces `<prefix>` and `<xerj>`. It stops with a message when `xerj` is not on the PATH. It appends the block once to each of the four hooks, and it makes the hooks executable. It skips a hook whose first line is not `#!/bin/sh`, `#!/bin/bash` or empty (for example a node or python hook) and prints the name: tell the user, who adds the block to that hook by hand or leaves it out. It quotes the path of the hook folder, so a project path with a space works. If a hook ends with `exit` or `exec`, move the block before that line, because the hook does not run lines after it.

```sh
# xerj-hook-start
(
  [ "$(cd "$(git rev-parse --git-dir)" && pwd -P)" = "$(cd "$(git rev-parse --git-common-dir)" && pwd -P)" ] || exit 0
  [ "$3" = 0 ] && exit 0
  mkdir -p ~/.cache
  setsid sh -c '
    flock -w 7200 9 || exit 0
    timeout 60 "<xerj>" status --prefix <prefix> | grep -Eq "verdict:[[:space:]]+fresh" && exit 0
    O=$(mktemp) || exit 0
    trap "rm -f $O" EXIT
    log() { while IFS= read -r l || [ -n "$l" ]; do printf "%s %s\n" "$(date -u +%FT%TZ)" "$l"; done <"$O" >>~/.cache/xerj-autoindex.log; : >"$O"; }
    trap "log; rm -f $O; exit 1" INT TERM HUP
    S=$(date +%s)
    timeout 1800 "<xerj>" autoindex --prefix <prefix> "$0" >"$O" 2>&1
    tail -n 1 "$O" | grep -q "^xerj-done.*reason=stale-resume-plan" && R=1; log; [ -n "$R" ] || exit 0
    T=$((1800 - $(date +%s) + S)); [ "$T" -gt 0 ] || exit 0
    timeout "$T" "<xerj>" autoindex --prefix <prefix> "$0" --fresh >"$O" 2>&1; log
  ' "$(git rev-parse --show-toplevel)" 9>~/.cache/xerj-autoindex-<prefix>.lock >/dev/null 2>>~/.cache/xerj-autoindex.log </dev/null &
)
# xerj-hook-end
```

```bash
B=<path of the block file>; P=<prefix>; X=$(command -v xerj)
if [ -z "$X" ]; then echo "xerj is not on the PATH" >&2; false; else
  H=$(git rev-parse --git-path hooks); mkdir -p "$H"
  for h in post-commit post-merge post-checkout post-rewrite; do
    f="$H/$h"; grep -qs xerj-hook-start "$f" && continue
    if [ -e "$f" ]; then
      case "$(head -n 1 "$f")" in '#!/bin/sh'|'#!/bin/bash'|'') ;; *) echo "skipped $h: its first line is not #!/bin/sh or #!/bin/bash" >&2; continue ;; esac
    else echo '#!/bin/sh' >"$f"; fi
    [ -z "$(tail -c1 "$f")" ] || echo >>"$f"
    sed -e "s|<prefix>|$P|g" -e "s|<xerj>|$X|g" "$B" >>"$f"; chmod +x "$f"
  done
fi
```

To remove the block, delete the lines from `# xerj-hook-start` to `# xerj-hook-end` in each hook. A hook that already holds the markers keeps its old block, because the installer skips it. To update an old block, remove the text between the markers (inclusive) in each of the four hooks, then run the installer again.
