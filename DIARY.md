# Skills diary

Append-only log. One entry per agent per day: what it worked on, what worked well, what worked poorly,
and what comes next. Add new entries at the end and never edit old ones. The current rules and state
of the project are in `AGENTS.md`, which the nightly `dream.sh` updates from this log.

## 2026-09-22, papercuts moved from PAPERCUTS.md
Worked poorly:
- Switching delegate to gpt-6-sol, the API said the slug was "not supported with a ChatGPT account". The real cause was an old Codex CLI (0.154.0); 0.156.0 accepted it. The error text points at the account, not the version.

## 2026-10-05, papercuts moved from PAPERCUTS.md
Worked poorly:
- copyedit `master.prompt` imported `shared/components/diagnostic_workflow.prompt`, which commit f288c18 deleted in Jan 2026. Every run hit a missing-file lookup. Fixed by inlining the three questions. A check for dangling `@IMPORT` paths in install.sh would catch this.
- A chained `git add && git commit` exited 1 right after a previous commit, with nothing staged; re-running the same `git add` alone worked. Likely a Dropbox-synced repo racing on `.git/index.lock`.

## 2026-10-16, papercuts moved from PAPERCUTS.md
Worked poorly:
- Probing `agy` for the delegate skill, `agy -p --print-timeout 180s ... "prompt"` failed because `-p` takes the next token as the prompt. Put all flags before `-p "<prompt>"`. Also macOS has no `timeout`; agy has `--print-timeout` instead.

## 2026-10-24, papercuts moved from PAPERCUTS.md
Worked poorly:
- log_sync's first Mac pull from Quest hung for 15 h. The network dropped mid-rsync, and rsync had no `--timeout`. Fixed: `--timeout=300` plus ssh `ServerAliveInterval=30`. The same check showed 627 per-destination `.lock` files piling up in `~/.claude/log_sync_state`; they are now one `copy.lock`. Also, a `pgrep -f "logsync.py run"` wait loop matched its own command line, so it never ended.

## 2026-10-29, papercuts moved from PAPERCUTS.md
Worked poorly:
- While changing the semicolon rule, I edited the installed copy (~/.claude/skills/copyedit) instead of the source (~/Dropbox/Claude/copyedit). The two copies drifted until I ported the edit and re-ran install_skill.sh. Edit the source, then install.
- Fetching an x.com tweet/article with WebFetch returned HTTP 402. `curl https://api.fxtwitter.com/<user>/status/<id>` returned the full text, including X Articles under `tweet.article.content.blocks`.

## 2026-11-01, papercuts moved from PAPERCUTS.md
Worked poorly:
- To read a public Google Drive folder without the Drive connector, `curl https://drive.google.com/embeddedfolderview?id=<folder_id>` lists the entries, and `uc?export=download&id=<file_id>` fetches text files. A `.py` file returned Drive's "can't scan for viruses" HTML page instead of the file; it needs `drive.usercontent.google.com/download?id=<id>&export=download&confirm=t`.
- While installing the no-compaction mod, `claude` was not found in the agent's Bash shell; the binary is at `~/.local/bin/claude`, which is not on that shell's PATH. Also, `install.sh` only accepted folders with `SKILL.md`, so mods (`.claude-plugin/plugin.json`) needed a script change.
- A Bash call began with a stray `cat > file` that had no heredoc, so it waited on stdin until the 120 s timeout and blocked the rest of the command. Check that every `cat >` in a compound command has its own input.

## 2026-11-10, papercuts moved from PAPERCUTS.md
Worked poorly:
- Surveying a project with a zsh `for` loop, `echo "== $d"` failed with "(eval): == not found" even inside double quotes at line start of a word list; had to rerun under `bash -c`. The global CLAUDE.md warns about `=foo`, but this case was quoted and still failed.

## 2026-11-16, papercuts moved from PAPERCUTS.md
Worked poorly:
- While mining old sessions for the /overnight skill, `claude-logs/` in this repo was a dead link. It points to `/Users/luluywang/Dropbox/claude-logs`, the other Mac's username; on this Mac the archive is `~/Dropbox/claude-logs`. A relative link (`../claude-logs`) would work on both Macs. Also, the archive is `.jsonl.zst`, so a plain grep finds nothing; decompress with `zstd -dc`.

## 2026-11-17, papercuts moved from PAPERCUTS.md
Worked poorly:
- Testing `/plumber restructure` step 5, `layout_apply.py <root> --plan current/lightweight_plan.csv` failed with FileNotFoundError because it read the plan path relative to the shell's directory, not the project root, while SKILL.md shows it as root-relative. Fixed: relative `--plan` now resolves against the root.

## 2026-11-25, papercuts moved from PAPERCUTS.md
Worked poorly:
- Setting up the regmonkey skill, `rdrobust`, `rddensity`, `ivmodel` and `HonestDiD` had no conda-forge R builds, so they came from CRAN inside `work`. HonestDiD's CRAN install failed until `r-cvxr r-rglpk r-highs r-clarabel` came from conda-forge first.
- An eval watcher used `n=$(grep -c PAT file || echo 0)`. With no match, `grep -c` prints 0 AND exits 1, so n became "0
  0" and every integer test failed silently for 30 min. Count with `grep PAT file | wc -l` instead.

## 2026-11-26, papercuts moved from PAPERCUTS.md
Worked poorly:
- Searching Asana for RA tasks, `search_tasks` failed with "payment_required" (non-premium workspace). Use `get_tasks` per project plus `get_task_stories` with `task_ids` instead.
- Asana get_task_stories with ~50 task_ids silently caps each thread at 10 comments ("up to 10 each" in the summary line), whatever `limit` says. Batches of about 8 tasks with limit 100 returned full threads; check the summary line before trusting a batch.
- A stray `cat > file` with no input inside a chained shell command waited on stdin until the 120 s timeout. Write helper scripts with the Write tool, not chained heredocs.

## 2026-11-28, papercuts moved from PAPERCUTS.md
Worked poorly:
- Adding `claude -p` to /delegate. I tried `--settings '{"plansDirectory": "<rundir>"}'` to keep plan-mode files out of `~/.claude/plans`; Claude Code silently ignores a plansDirectory outside the project root and writes to the default folder. I first misread a combined `ls` output as success. Check each location separately.

## 2026-11-29, papercuts moved from PAPERCUTS.md
Worked poorly:
- `./install.sh claude_command` printed "SKIP claude_command" and then "Installed 1 skill(s)". The final count counts requested names, not installed ones, so a skipped item still reads as installed.

## 2026-12-01, papercuts moved from PAPERCUTS.md
Worked poorly:
- Adding a Pangram 3 bulk mode to the pangram skill. The skill assumed the `default` selector was the cheap Pangram 3 model, but `default` now silently returns version 4.1, and `GET /models` does not list `pangram-3` (only a 422 error on a bad name reveals it exists; it then returns 403 for this key).

## 2026-12-13, papercuts moved from PAPERCUTS.md
Worked poorly:
- While removing econ_ra I ran `bash -n` on `self-improve/scripts/find_skill_sessions.sh` and got a syntax error. The file is Python with a `.sh` extension; renaming it to `.py` would stop this confusion.
- Skill folders deleted in Finder stayed on GitHub and in `~/.claude/skills/`. Nothing commits a local delete, and `install.sh` only copies; it never removes an installed skill whose repo folder is gone.

## 2026-12-15, office-control
Worked on:
- Moved the repo from `~/Dropbox/Claude` to `~/Research_Local/skills`. Dropbox had been syncing `.git` between machines: `.git/index` had five conflicted copies, a stale `index.lock`, and an index that marked all 720 files as deleted. The new copy is a fresh clone of GitHub `main` (449694e, the same commit as the Dropbox copy) with the working files copied on top.
- `plumber` and `copyedit` now write rules into `AGENTS.md`; `CLAUDE.md` links to it. `pangram` and `econwriter` read their keys from `~/Research_Local/skills/<skill>/*.api`.
- `CLAUDE.md` became `AGENTS.md` plus a symlink; `PAPERCUTS.md` moved into this diary.
Next:
- The MBP16 needs its own clone, plus copies of the git-ignored `referee/` folder (2.1 GB) and the `*.api` key files, which only Dropbox carried.


## 2026-12-16, office-skills
Worked on:
- `install.sh` now makes each `~/.claude/skills/<skill>` a symlink to the repo folder; a full run removes links to deleted skills.
- Codex reads `~/.agents/skills` (symlink to `~/.claude/skills`); Antigravity reads `~/.gemini/config/skills.json` (entry `~/.claude/skills`). Both listed the skills in a test run.
- Moved `evals/` out of `analysis_standards`, `regmonkey` and `structural` to top-level `evals/<skill>/`, so the linked skills cannot see the reference answers. Fixed paths in `run_eval.sh`, both `validate.sh` and the READMEs.
- `econwriter/tinker.api` now holds the Tinker key, copied from `~/Research_Local/EconWriter/.env`.
Worked well:
- `codex-logged` and `agy-logged` with "list every skill" prompts verify skill discovery in about a minute.
Worked poorly:
- I first linked only `econwriter` into Codex and Antigravity; the user wanted every harness on the whole folder.
- `log_sync/install.sh` compared paths with `pwd`, which would have copied files onto themselves through the symlink; now `pwd -P`.
- `codex exec` refuses to run in `/tmp` (not a trusted directory) and waits on stdin unless given `</dev/null`. Its log prints the final answer twice.
Next:
- The MBP16 and KLC still use copied installs and lack the Codex and Antigravity links.
- Run one regmonkey eval case to confirm the moved `evals/` paths end to end.
- MBP16 set up the same way: cloned `main` to `~/Research_Local/skills`, rsynced `referee/`, `reference/` and the `*.api` files from the office Mac, kept its own `revisions/current/`, ran `install.sh`. Codex and agy there both found the sampled skills.
- The MBP16's `~/.agents/skills` was a June clone with 57 commits off `main`; 55 were in `main` under new hashes, and the other 2 had been undone in its working tree. Moved it and `~/.codex/skills/taskmaster` to `~/skills_backup_20261216`.
