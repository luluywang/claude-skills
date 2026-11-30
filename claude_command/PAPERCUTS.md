
- 2026-10-30: Moving the Private Listings session into tmux with `--resume`, I waited for `end_turn` in the transcript before killing the process. That check missed a running background subagent, and the kill stopped it. `spawn.sh` also has no `--resume` option, so I launched by hand and skipped the pre-trust step, which brought up the trust prompt. Fix: check for running subagents before killing, and add `--resume <id>` to `spawn.sh`.

- 2026-11-01: Claude in Chrome kept reporting "Browser extension is not connected" after `open -a "Google Chrome"`. Chrome was running with zero windows, so the extension never started its native host. Opening a window (`osascript -e 'tell application "Google Chrome" to make new window'`) fixed it within 2 seconds.

- 2026-11-01: Checking how Outlook for Mac was set up, `ls ~/Library/Group Containers/UBF8T346G9.Office/Outlook` and `defaults read com.microsoft.Outlook` hung past the 120 s timeout. `ls ~/Library/Mail` failed with "Operation not permitted". The terminal has no Full Disk Access, and the Office container probably waits on a privacy prompt. Avoid these paths from the shell, or grant Full Disk Access first.

- 2026-11-02: Restarting mbp-claude-outlook on another model needed `--resume`, the third time a move or restart needed it (after Private Listings and Deposit Curvature). I added `--resume <id>` to `spawn.sh`, so moves no longer need hand-typed tmux commands or skip the pre-trust step.

- 2026-11-03: Copying dashboard files to KLC, `scp file $R:claude_command/` failed because zsh read `$R:c` as a history modifier on the variable. Write `"${R}:path"`.
- 2026-11-03: `~/.claude/settings.json` sets `env.PATH` to `/Users/luluywang/...` (wrong user name), so hooks and tools see a PATH whose micromamba and `~/.local/bin` entries do not exist. Hooks must use absolute paths (`/usr/bin/python3`) until this is fixed.

- 2026-11-03: The dashboard's owner check rejected the browser login with "not the owner". Connect gives one account two user names: `kdb5009@ads.northwestern.edu` for API-key calls (`/__api__/v1/user`) and `lulu.wang@kellogg.northwestern.edu` for the user list and, likely, browser logins. The check now accepts both, and its 403 names the user it saw.

- 2026-11-03: klc-crosssell looked idle on the dashboard while it was working. Its 80x24 pane never showed "esc to interrupt", and its footer showed a background agent at "41m 5s" whose log had stopped the day before. Screen text is unreliable for state; the dashboard now reads state from the transcript (`turn_duration` entries mark turn ends) and agent liveness from `subagents/*.jsonl` mtimes. The `finished` flag in agent `.meta.json` files is often never set.

- 2026-11-04: Building answer buttons for AskUserQuestion on the dashboard. Claude Code (v2.1.318) writes the AskUserQuestion tool call to the transcript only after it is answered, so the transcript-based "needs you" rule in `turns.py` never fired. The open dialog exists only on screen; `dashboard/dialog.py` now parses it there.
- 2026-11-04: The multi-question review screen ("Ready to submit your answers?") has no "Esc to cancel" footer, unlike every other dialog screen. The first parser missed it.
- 2026-11-04: Testing `/model sonnet` in a throwaway session. It switches the running session and also writes `"model": "sonnet"` into the global `~/.claude/settings.json` as the default for new sessions. I had to remove the key by hand. `spawn.sh` always passes `--model`, so factory sessions do not depend on that default.

- 2026-11-09: Moving `~/Research_Local/analysts` to Dropbox, `rm -rf` on the source failed with "Operation not permitted" for 74 PDFs. The PDFs and the `Google/` and `NVIDIA/` folders carry the macOS `uchg` (Locked) flag, inherited from an earlier Dropbox copy. `rsync -a` does not copy that flag, so the Dropbox copies are unlocked. Before a move, check for locked files with `ls -lO`.

- 2026-11-10: To find `~/Teaching_Local`, I ran `ls -d` with an unmatched glob (`~/*/Teaching_Local`). zsh failed the whole command, so the folder looked missing even though it exists. Then `find ~ -maxdepth 4` hung for 2 minutes in cloud and Library folders. Fix: run `ls ~` first, and never mix literal paths with globs that may not match.

- 2026-11-13: Before clearing mbp-upi-dropbox, I read the pane with `tail -8`. The agent list ("Running MORE analysis…") sits below the status line, so I missed it. Also, a KLC watcher looped on `pgrep -f "make ... more_clean"`, which matches its own command line, so it can never exit. Fix: capture ≥15 lines, and use `pgrep -x make` or a PID file in watchers.

- 2026-11-16: Syncing skills to KLC, I ran `git pull ...; bash install.sh` joined with `;`. The pull stopped on local changes, and the old install.sh then copied `global/CLAUDE.md` over KLC's own CLAUDE.md. I recovered the file from the "Contents of ~/.claude/CLAUDE.md" text in transcripts, with a matching md5. Fix: use `&&`; install.sh no longer copies CLAUDE.md.

- 2026-11-20: Restarting old sessions with `--resume`, I found that "newest transcript in the project dir" is the wrong rule when two sessions share a folder: mbp-upi's newest file belonged to mbp-upi-writing. Match on `"agentName":"<session>"` in the transcript instead. Also, an unmatched `subagents/*.meta.json` glob made zsh abort the whole check loop; run such loops under bash with nullglob.
