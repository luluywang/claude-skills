# Claude Projects

## Skill Development

**This repo is the master source for all skills.** Each subdirectory with a `SKILL.md` is a skill.

- Each `~/.claude/skills/<skill>` is a symlink to `~/Research_Local/skills/<skill>` (since 2026-12-16, office Mac). The repo is the only copy: an edit here is live at once in every harness, uncommitted edits included.
- Run `./install.sh` once for a new skill, or after deleting one (a full run removes links to deleted skills). `./install.sh <skill_name>` links one skill. It also re-runs the hook setup of `log_sync` and `overnight`.
- Every harness reads skills from `~/.claude/skills/`. Codex reads `~/.agents/skills`, a symlink to `~/.claude/skills`. Antigravity reads `~/.gemini/config/skills.json`, whose one entry is `~/.claude/skills`. Never link a single skill into another harness.
- API keys go in the skill folder as `<skill>/<name>.api`; the symlink makes them visible in every harness. `econwriter/tinker.api` holds the Tinker key, copied from `~/Research_Local/EconWriter/.env`.
- Eval cases and reference answers live in the top-level `evals/<skill>/`, outside every skill folder, so a skill under test cannot read them. Never put an `evals/` folder inside a skill.
- Runtime state that a skill writes into its own folder (`revisions/current/`) lands in the repo. Keep such folders git-ignored.
- Always commit skill changes to this repo.

### Repo location and layout

- The repo lives at `~/Research_Local/skills`, not in Dropbox. It moved on 2026-12-15 because Dropbox synced `.git` between machines and corrupted the index (conflicted copies, stale `index.lock`, all files marked deleted). Do not put this repo back in Dropbox.
- `AGENTS.md` holds the rules. `CLAUDE.md` is a symlink to it.
- `DIARY.md` is the append-only agent log. Add one entry per agent per day at the end; never edit old entries. `PAPERCUTS.md` is gone; tool failures go in the diary.
- Skills that store rules in a project (`plumber`, `copyedit`) write them into that project's `AGENTS.md`, with `CLAUDE.md` linking to it. `overnight` reads `AGENTS.md` and the newest `DIARY.md` entries.
- API keys live in git-ignored `~/Research_Local/skills/<skill>/*.api` files (`pangram`, `econwriter`). The `referee/` folder (2.1 GB) is also git-ignored. Neither travels with a clone.

### install.sh gotchas

- Nothing commits a folder deleted in Finder. Remove deleted skills from git by hand.
- It links folders with `SKILL.md` or `.claude-plugin/plugin.json` (mods such as `no-compaction`). Check for "SKIP" lines.
- `log_sync/install.sh` compares paths with `pwd -P`. With plain `pwd` it would copy each file onto itself through the symlink and fail.
- It does not check `@IMPORT` paths. A deleted shared prompt once broke every copyedit run. Check imports when you delete prompt files.
- `self-improve/scripts/find_skill_sessions.sh` is Python despite the `.sh` name. Do not run `bash -n` on it.

## Logs

Session logs are stored in `claude-logs/` (symlink to `~/Dropbox/claude-logs`). Projects should check this directory for logs from previous sessions.

- The link once pointed to another Mac's absolute path (`/Users/luluywang/...`) and was dead on this Mac. If it is dead, use `~/Dropbox/claude-logs` directly.
- The archive is `.jsonl.zst`. Plain grep finds nothing; decompress with `zstd -dc`.

## HPC (Kellogg)

- Host: `kdb5009@klc0401.quest.northwestern.edu`
- Skills and hooks are installed at `~/.claude/skills/` and `~/.claude/hooks/` on the HPC, mirroring the local setup.
- To update skills on the HPC, rsync from this machine. The local folders are symlinks, so `--copy-dirlinks` sends their contents (plain `-a` sends dead links):
  ```bash
  # Single skill
  rsync -az ~/Research_Local/skills/<skill_name>/ kdb5009@klc0401.quest.northwestern.edu:~/.claude/skills/<skill_name>/
  # All skills
  rsync -az --copy-dirlinks ~/.claude/skills/ kdb5009@klc0401.quest.northwestern.edu:~/.claude/skills/
  ```
- Hooks are symlinked into skill directories, so updating the skill files updates hooks automatically.
- Long rsyncs over the network need `--timeout=300` and ssh `-o ServerAliveInterval=30`. Without them, a dropped connection hung log_sync for 15 hours.

## Shell and tool pitfalls

- Never leave a `cat > file` without input in a chained command; it waits on stdin until the 120 s timeout. Write helper scripts with the Write tool.
- `grep -c PAT file || echo 0` yields "0\n0" on no match. Count with `grep PAT file | wc -l`.
- A `pgrep -f "<cmd>"` wait loop matches its own command line and never ends.
- zsh can fail on `echo "== $d"` even when quoted. Run such loops under `bash -c`.
- macOS has no `timeout` command.
- `claude` is at `~/.local/bin/claude`, which may not be on the agent shell's PATH.
- A chained `git add && git commit` can fail right after a commit; re-run the steps separately.
- Codex CLI: an error saying a model is "not supported with a ChatGPT account" can mean the CLI is too old. Upgrade before blaming the account.
- `agy`: put all flags before `-p "<prompt>"`; `-p` takes the next token. Use `--print-timeout` for timeouts.
- `claude -p --settings '{"plansDirectory": ...}'` silently ignores a directory outside the project root. Verify each output location separately.
- Pangram: the `default` selector now returns version 4.1, not Pangram 3. `pangram-3` is not listed by `GET /models` and returns 403 for the current key.
- x.com links: WebFetch returns 402. Use `curl https://api.fxtwitter.com/<user>/status/<id>`; X Articles are under `tweet.article.content.blocks`.
- Public Google Drive folders: list with `drive.google.com/embeddedfolderview?id=<id>`. Fetch files with `drive.usercontent.google.com/download?id=<id>&export=download&confirm=t` (the `uc?export=download` URL returns a virus-scan page for some files).
- Asana: `search_tasks` needs premium. Use `get_tasks` per project plus `get_task_stories`. Batch about 8 tasks per stories call; large batches cap each thread at 10 comments. Check the summary line.
- R packages for regmonkey (`rdrobust`, `rddensity`, `ivmodel`, `HonestDiD`) come from CRAN inside the `work` env. Install `r-cvxr r-rglpk r-highs r-clarabel` from conda-forge before HonestDiD.

## Status

- 2026-12-15: Repo moved to `~/Research_Local/skills` (commit 516a177). `econwriter` is now tracked.
- 2026-12-16: The office Mac and the MBP16 both link `~/.claude/skills/<skill>` to their own `~/Research_Local/skills` clone, and Codex and Antigravity read `~/.claude/skills` on both. The MBP16 clone got `referee/`, `reference/` and the `*.api` files by rsync from the office Mac. Its old `~/.agents/skills` clone (June, 2 commits never pushed and since superseded) and stale `~/.codex/skills/taskmaster` are in `~/skills_backup_20261216` on the MBP16.
- Next: KLC still has a copied install, synced by rsync from the office Mac.

