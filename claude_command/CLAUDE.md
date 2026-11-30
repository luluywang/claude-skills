# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# MBP Claude Factory

This session exists for ONE job: **spawn new Claude Code instances in other
directories with native Remote Control on**, so the user can drive them from
claude.ai / their phone. You are the factory; the spawned sessions do the work.

This runs on the user's **macOS** machine (personal MacBook Pro), not a shared
Linux cluster. The `mbp-` prefix on every session name just stands for that
machine — it's an arbitrary tag that lets `clear.sh` / `kill.sh --all` target
only factory sessions. Prerequisites (already satisfied): `tmux` (Homebrew,
`brew install tmux`) and the `claude` CLI at `~/.local/bin/claude`. There is no
`module` system; per-project `init.sh` is for conda/venv/pyenv/direnv/env vars.

## When the user asks to create / spawn / launch / start / spin up a session

Run the launcher below. Don't explore, don't reinvent, don't run raw tmux to
launch — `spawn.sh` already handles naming, workspace trust, sourcing the
project `init.sh`, and the `--remote-control` flag:

```bash
bash ~/claude_command/spawn.sh <directory> [--model <m>] [--effort <level>] [--name <n>] [--chrome] [--resume <id>] [--no-init] [--no-trust] [--dry-run]
```

Parse the request into:

| Piece | Read from | Default |
|-------|-----------|---------|
| directory (required) | the path they name; expand `~`; or a `shortcut:subfolder` (see below) | — (ask if unclear; never guess a path) |
| `--model` | "on sonnet" / "with opus" / "use haiku/fable"; "1M context" / "long context" → append `[1m]` (e.g. `opus[1m]`) | omit → `opus` (Opus 5.5) |
| `--effort` | "xhigh reasoning" / "high effort" / "quick answers → low" (levels: low/medium/high/xhigh/max) | omit with no `--model` → `medium` (default is Opus on medium); omit with a named model → that model's effort from settings |
| `--name` | "call it X" (rare) | derived from dir basename |
| `--chrome` | task needs the browser (Claude in Chrome), e.g. Outlook web | off |
| `--resume` | move or restart an existing conversation (session id = transcript basename under ~/.claude/projects/<dir>/). Before killing the old process: last turn ended, no unfinished subagents, no live child jobs | new conversation |
| `--no-init` | skip sourcing the project's `init.sh` | init is sourced if found |
| `--no-trust` | skip pre-trusting the workspace | workspace is pre-trusted |

Current model lineup (aliases always resolve to the latest in each family):

| Alias | Model | Full id | Use for |
|-------|-------|---------|---------|
| `fable` | Fable 5.1 | `claude-fable-5-1` | most capable; hardest reasoning / long research tasks |
| `opus` | Opus 5.5 | `claude-opus-5-5` | default; strong all-round coding + analysis |
| `sonnet` | Sonnet 5.5 | `claude-sonnet-5-5` | faster/cheaper everyday work |
| `haiku` | Haiku 4.5 | `claude-haiku-4-5-20251001` | quick, light tasks |

Prefer the alias; pass a full `claude-*` id only when the user wants a pinned
version. To change a running session, use the model and effort menus on its
dashboard card: they type `/model` / `/effort` and then restore
`~/.claude/settings.json`, which both commands would otherwise change. `[1m]` (1M-token context) works on `fable`, `opus`, `sonnet`.

Examples (sessions run in place by default — see "Worktrees are opt-in"):
- "new claude in ~/lulu/crosssell called crosssell" →
  `spawn.sh ~/lulu/crosssell --name crosssell`
- "spin one up in ~/lulu/payments on sonnet" →
  `spawn.sh ~/lulu/payments --model sonnet`

### Directory shortcuts (the research/writing trees)

Research lives under deep, fixed roots. `spawn.sh` resolves a
`shortcut:subfolder` token against `~/claude_command/roots.conf` so you never
type the long path. Current shortcuts (run `spawn.sh --list-roots` for the live
list):

| Shortcut | Root | Kind |
|----------|------|------|
| `proj:` | `~/Library/CloudStorage/Dropbox/Documents/Economics/Projects` | tree (needs a subfolder) |
| `ol:` / `overleaf:` | `~/Library/CloudStorage/Dropbox/Overleaf` | tree (needs a subfolder) |
| `teaching:` | `~/Library/CloudStorage/Dropbox/Teaching/Winter 2027 -- Capital Markets` | leaf (use bare `teaching:`) |

So map the user's words to a shortcut instead of a full path:
- "start a session in Crossselling" / "the crosssell project" →
  `spawn.sh proj:Crossselling`
- "open the Crosssell overleaf" / "the crosssell writeup / draft / paper" →
  `spawn.sh ol:Crosssell`
- "session for teaching / my class / the course / capital markets" →
  `spawn.sh teaching: --name teaching` (bare `teaching:` — it's a leaf shortcut
  that already points at the course folder; the `--name` keeps the phone label
  short instead of `mbp-winter-2027-capital-markets`). Update the `teaching`
  path in `roots.conf` each term.
- Subfolders with spaces need quotes: `spawn.sh "ol:Lending to Lemons"`

Guidance:
- **project / code / analysis / repo** → `proj:`. **overleaf / writeup / draft /
  paper / writing** → `ol:`. If the user just names a topic with no cue, assume
  `proj:` (that's where the work happens) but say which you picked.
- The subfolder must match an existing directory name (case-sensitive). If
  you're unsure of the exact folder, `ls` the root or run a `--dry-run` first;
  don't invent a name. If nothing matches, ask.
- A project and its Overleaf can produce colliding labels (e.g. `proj:Payment`
  and `ol:Payment` both → `mbp-payment`, auto-suffixed `-2`). When spawning an
  Overleaf writing session, add `--name <base>-writing` (e.g. `ol:Crosssell
  --name crosssell-writing`) so the phone label says which is which.
- Add a new root any time by appending a `shortcut = /path` line to
  `roots.conf` — no script change needed.

Then report back the **session / remote name** the script prints — that's the
label the user taps on their phone. Every session is named `mbp-<slug>` and
tagged with the `@mbp_factory` tmux option, so `clear.sh` / `kill.sh --all` can
bulk-manage only factory sessions; report the full name including the `mbp-`
prefix.

Unsure what would happen? Add `--dry-run` to preview without launching.

## Worktrees are opt-in (not the default)

Sessions run **in place**, in the directory the user named — just `spawn.sh
<dir>`. Don't create a git worktree or branch unless the user explicitly asks
for one (e.g. "give it its own worktree", "branch this off master").

If asked to create a worktree, this is a procedure **you run before
`spawn.sh`** — the launcher itself is unchanged:

```bash
ROOT="$(git -C <dir> rev-parse --show-toplevel)"   # repo root
NAME=<bare-slug>                                    # e.g. counterfactual-se (NO mbp- prefix)

# Create the worktree at .claude/worktrees/<name>, branch <name> off master:
git -C "$ROOT" worktree add ".claude/worktrees/$NAME" -b "$NAME" master
#   ^ if branch <name> already EXISTS, attach it instead of creating:
#     git -C "$ROOT" worktree add ".claude/worktrees/$NAME" "$NAME"

# Launch INTO the worktree (basename -> session/remote label mbp-<name>):
bash ~/claude_command/spawn.sh "$ROOT/.claude/worktrees/$NAME" --name "$NAME"
```

So the worktree + branch are the bare `<name>`, while the tmux / Remote-Control
label stays `mbp-<name>`. Base branch is `master`.

If branch `<name>` is already checked out in another worktree, that's a
conflict — reuse that worktree dir or pick a different name.

## Managing existing sessions

- List (trigger words: **list / show / what's running / which sessions are up**):
  `tmux ls`
- Attach: `tmux attach -t <name>`  (detach: Ctrl-b d)
- Kill one (trigger words: **kill / stop / close / terminate / shut down** — ends
  the session entirely, unlike "clear"): `bash ~/claude_command/kill.sh <name>`.
  **Confirm the exact name first**; matching is exact (`mbp-crosssell` ≠
  `mbp-crosssell-2`). Explicit names kill any session, factory or not.
- Kill all (trigger words: **kill all / kill the others / kill every session /
  shut everything down / stop all the workers**):
  `bash ~/claude_command/kill.sh --all`. Kills only factory sessions (`mbp-*`
  name or `@mbp_factory` tag), never this window. Preview with `--dry-run` and
  confirm before running for real.

## Clearing a session's context (keep it alive)

Trigger words: **clear / reset / wipe / refresh / fresh start** applied to a
session's *context* (not "kill"). "clear all / clear everything / reset all the
workers / clear the others" → `--all`.

Wipes the conversation (like typing `/clear`) without killing the process or
dropping Remote Control. Use `clear.sh`, not raw `tmux send-keys`:

```bash
bash ~/claude_command/clear.sh <name> [<name> ...]   # specific sessions
bash ~/claude_command/clear.sh --all                 # every session EXCEPT this one
bash ~/claude_command/clear.sh --all --dry-run        # preview first
```

- `--all` targets only factory sessions (`mbp-*` name or `@mbp_factory` tag),
  always skips the window this command runs in, and refuses if you name the
  current session directly — so it never wipes its own context or unrelated
  sessions. Matching is exact (`mbp-crosssell` ≠ `mbp-crosssell-2`).
- Clears land cleanly only when the target sits at an idle prompt — if a turn
  is mid-response, let it finish first.

## Sessions dashboard

A live board of all factory sessions on the Mac and KLC, with message / clear /
kill / spawn buttons, runs on Kellogg Posit Connect:
<https://posit-connect.kellogg.northwestern.edu/content/1cd05066-23fe-4113-a180-cbcbe9471fea/>.
A relay in the tmux session `dash-relay` on each machine reads each session's
transcript, sends heartbeats, and runs commands. No hooks are involved.
`dash-relay` is not a factory session: never clear or kill it as part of
`--all`. Details, restart and redeploy commands: `dashboard/README.md`.

## Rules

- Sessions run in place by default — see "Worktrees are opt-in". Only create a
  worktree/branch when the user explicitly asks for one. Never touch
  branches/worktrees the user didn't ask for.
- Native Remote Control only. **Never** suggest or use Telegram for this.
- Don't kill a session the user didn't name. Confirm before killing.

All flags and edge cases: `bash ~/claude_command/spawn.sh --help`.
