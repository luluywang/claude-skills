# Claude Sessions dashboard

Live board of every factory Claude session on the Mac (`mbp`) and KLC (`klc`),
with buttons to message, clear, kill and spawn sessions.

**Page:** <https://posit-connect.kellogg.northwestern.edu/content/1cd05066-23fe-4113-a180-cbcbe9471fea/>
(Northwestern login; access is limited to the owner, and the app also rejects any other user).

## Parts

| Part | Where | What it does |
|------|-------|--------------|
| `app/` | Posit Connect (FastAPI, 1 process) | Keeps session state in memory, serves the page, queues commands |
| `relay.py` | tmux session `dash-relay` on each machine | Heartbeat every 60 s (tmux sessions, screen tails, SLURM jobs and 24 h failures); every 3 s sends the current turn of any session whose transcript changed, and runs queued commands with `tmux send-keys`, `clear.sh`, `kill.sh`, `spawn.sh` |
| `turns.py` | both machines | Finds a pane's transcript through Claude Code's `~/.claude/sessions/<pid>.json` registry (it follows `/clear`), and reads the state and the turn since your last prompt: text, tool calls with status and output, and background agents whose logs changed in the last 2 min |
| `dialog.py` | both machines | Parses the choice dialog at the bottom of a screen (questions, permission prompts) into question text and options |
| `dashlib.py` | both machines | Reads `~/.config/claude-dash/config.json` (url, Connect API key, host label; mode 600) |

The page groups sessions by project: the first folder under `Economics/Projects/`,
`Overleaf/`, `/gpfs/kellogg/proj/kdb5009/` or `Finance Research Fellows 2026/`,
else the session's own folder (`ROOTS` and `ALIASES` in `app/index.html`).
On desktop, drag a card onto a project in the sidebar, onto a project section,
or onto "New project" to move it; the "moved ×" chip undoes the move. Moves are
kept per `host/session-name` on the server, and each relay keeps a copy in
`~/.config/claude-dash/saved.json` that restores them after an app restart.
"Mark seen" (and opening a phone tile) is stored the same way, so a turn
marked seen on one device is seen on all.

On a phone (width ≤ 760 px) the page shows one grid of tiles, most urgent
first; the project chips filter it. Tiles glow red for "needs you" and turn
amber for an unread finished turn; opening a tile shows the session full
screen and marks its turn as seen (per browser, in `localStorage`).

State comes from the transcript: activity after your last prompt with no
`turn_duration` entry yet is "working"; a `turn_duration` entry is "your turn".
An open question (AskUserQuestion) or permission prompt is not in the transcript
until it is answered, so `dialog.py` parses it from the screen; the relay checks
every 3 s and posts it when it changes. Any open dialog is "needs you", and the
card draws it as buttons: a click sends the dialog's keys (digit; multi-select
toggles then Tab; "Type something" digit, text, Enter; review screen 1 = submit).
The relay presses them only if the same dialog (`sig`) is still on screen. Do not trust the screen footer for
background agents: it can show a finished agent's timer frozen for days.

The "Start a session" box sends `{dir, name, model}`. The relay runs
`spawn.sh <dir> --dry-run` first: if the folder or shortcut resolves, it runs
`spawn.sh`; otherwise it types the request into `<host>-control` (`mbp-control`,
`klc-control`), which works out the folder. The list under the box shows each
request of the last hour with its status and the last lines of output.

Each card has model and effort menus. The relay types `/model` and `/effort`
only at an idle prompt, then restores `~/.claude/settings.json`, because both
commands also save themselves as the default for new sessions. Messages over
20,000 characters are refused, never cut.

A restart of the Connect process empties the server; the relays refill it
within a minute, and open pages keep showing each host's last known sessions
until its relay reports. After a deploy, open pages reload by themselves (not
while you type in a box); unsent message text survives the reload. Commands queued but not delivered are lost, and expire after 10 min.

## Commands

Start a relay (after a reboot of either machine):

```bash
tmux new-session -d -s dash-relay "/usr/bin/python3 $HOME/claude_command/dashboard/relay.py"
```

On KLC use `/hpc/software/mamba/23.1.0/bin/python3` (the system `python3` there is 3.6).
Relay log: `tmux attach -t dash-relay`.

Redeploy the app:

```bash
cd ~/claude_command/dashboard/app && ~/Teaching_Local/capital-markets-review-bot/.venv/bin/rsconnect deploy fastapi . --entrypoint main:app --app-id 1cd05066-23fe-4113-a180-cbcbe9471fea --override-python-version 3.12 --server https://posit-connect.kellogg.northwestern.edu --api-key "$(cat ~/Teaching_Local/capital-markets-review-bot/posit_api.key)"
```

After editing `relay.py`, `turns.py` or `dashlib.py`, copy them to KLC
(`~/claude_command/dashboard/`) and restart both relays.

Local test: `DASH_DEV=1 micromamba run -n work uvicorn main:app --port 8765` in `app/`
skips the Connect login check.

## Removing it

Kill the `dash-relay` tmux sessions on both machines, delete
`~/.config/claude-dash/`, and delete the content on Connect.
