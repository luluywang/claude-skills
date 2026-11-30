#!/usr/bin/env bash
# spawn.sh — Launch a new Claude Code session in tmux with native Remote Control.
#
# Usage:
#   spawn.sh <project-dir> [--model <model>] [--effort <level>] [--name <name>] [--chrome] [--resume <session-id>] [--no-init] [--dry-run]
#   spawn.sh <shortcut>:<subfolder>   (see --list-roots; e.g. proj:Crossselling, ol:Crosssell)
#   spawn.sh --list-roots             (print the configured directory shortcuts)
#
# Behavior:
#   * <project-dir> may be a real path (~ expanded) OR a "<shortcut>:<subfolder>"
#     shortcut resolved against roots.conf (next to this script). Shortcuts save
#     typing for deep, fixed roots like the Dropbox Projects / Overleaf trees.
#   * The tmux session name == the Remote Control label == "mbp-" + slugified
#     dir basename, auto-suffixed (-2, -3, ...) on name collision. Every session
#     is also stamped with the @mbp_factory tmux option. The mbp- prefix and the
#     tag are how clear.sh / kill.sh bulk-manage ONLY factory sessions and never
#     unrelated tmux sessions. This label is what you see on claude.ai / mobile.
#   * If <dir>/init.sh or <dir>/.claude/init.sh exists (and --no-init was not
#     passed), it is sourced before Claude starts so the session inherits that
#     environment (conda/venv, pyenv, direnv, env vars, ...).
#   * Launches:
#       claude --remote-control <name> -n <name> [--model <m>] \
#              --dangerously-skip-permissions
#     Remote Control is active immediately — no follow-up keystroke needed.
#   * --model accepts an alias (fable|opus|sonnet|haiku), optionally with a
#     [1m] context suffix (e.g. opus[1m]), or a full claude-* id.
#     Aliases track the latest model in each family (as of 2026-09: Fable 5.1,
#     Opus 5.5, Sonnet 5.5, Haiku 4.5).
#     Omit it and the launcher passes --model opus EXPLICITLY (see DEFAULT_MODEL),
#     so the session never silently follows a changed account default.
#
set -euo pipefail

die() { echo "Error: $*" >&2; exit 1; }

# Directory shortcuts live in roots.conf next to this script (lines like
# "shortcut = /some/root"). resolve_root echoes the root for a shortcut name,
# or returns non-zero if the name isn't defined. No associative arrays — this
# has to run under macOS's stock bash 3.2.
ROOTS_CONF="$(cd "$(dirname "$0")" && pwd)/roots.conf"

resolve_root() {  # $1 = shortcut name -> echoes root path (with ~ expanded)
  local want="$1" line key val
  [ -f "$ROOTS_CONF" ] || return 1
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%%#*}"                                  # strip trailing comment
    case "$line" in *=*) : ;; *) continue ;; esac       # need a key=val
    key="${line%%=*}"; val="${line#*=}"
    # trim surrounding whitespace from both sides
    key="$(printf '%s' "$key" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')"
    val="$(printf '%s' "$val" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')"
    [ "$key" = "$want" ] || continue
    case "$val" in "~") val="$HOME" ;; "~/"*) val="$HOME/${val#\~/}" ;; esac
    printf '%s' "$val"; return 0
  done < "$ROOTS_CONF"
  return 1
}

list_roots() {
  echo "Directory shortcuts (from $ROOTS_CONF):"
  if [ ! -f "$ROOTS_CONF" ]; then echo "  (none — file not found)"; return; fi
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%%#*}"
    case "$line" in *=*) : ;; *) continue ;; esac
    key="${line%%=*}"; val="${line#*=}"
    key="$(printf '%s' "$key" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')"
    val="$(printf '%s' "$val" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')"
    printf '  %-10s -> %s\n' "$key:" "$val"
  done < "$ROOTS_CONF"
}

# Default model, passed EXPLICITLY on the launch line when the caller doesn't
# name one. Being explicit means a session's model never silently follows the
# account-wide default (which /model can change out from under us) — omit
# --model and you still get this, deterministically.
DEFAULT_MODEL="opus"
DEFAULT_EFFORT="medium"

DIR=""
MODEL=""
EFFORT=""
NAME_OVERRIDE=""
RUN_INIT=1
RUN_TRUST=1
CHROME=0
RESUME=""
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --model)    MODEL="${2:-}"; shift 2 ;;
    --effort)   EFFORT="${2:-}"; shift 2 ;;
    --name)     NAME_OVERRIDE="${2:-}"; shift 2 ;;
    --no-init)  RUN_INIT=0; shift ;;
    --no-trust) RUN_TRUST=0; shift ;;
    --chrome)   CHROME=1; shift ;;
    --resume)   RESUME="${2:-}"; shift 2 ;;
    --dry-run)  DRY_RUN=1; shift ;;
    --list-roots) list_roots; exit 0 ;;
    -h|--help) sed -n '2,27p' "$0"; exit 0 ;;
    -*)        die "unknown option: $1" ;;
    *)         if [ -z "$DIR" ]; then DIR="$1"; else die "unexpected arg: $1"; fi; shift ;;
  esac
done

[ -n "$DIR" ] || die "project directory required. Usage: spawn.sh <dir> [--model m] [--name n]"

# Directory shortcut: "<shortcut>:<subfolder>" (e.g. proj:Crossselling, ol:Crosssell).
# Only trigger when the part before ':' is a bare shortcut-shaped token AND the
# arg isn't an existing real path — so "/abs/path" and dirs that happen to
# contain a ':' still work. Subfolder may hold spaces/colons; we split once.
if [ ! -e "$DIR" ]; then
  case "$DIR" in
    [A-Za-z0-9_-]*:*)
      PREFIX="${DIR%%:*}"; SUB="${DIR#*:}"
      if ROOT="$(resolve_root "$PREFIX")"; then
        if [ -n "$SUB" ]; then DIR="$ROOT/$SUB"; else DIR="$ROOT"; fi
      else
        { echo "Error: unknown directory shortcut '$PREFIX:'"; echo; list_roots; } >&2
        exit 1
      fi
      ;;
  esac
fi

# Expand a leading ~ then absolutize / validate.
case "$DIR" in
  "~")   DIR="$HOME" ;;
  "~/"*) DIR="$HOME/${DIR#\~/}" ;;
esac
REQ="$DIR"
DIR="$(cd "$DIR" 2>/dev/null && pwd)" || die "directory does not exist: $REQ"

# Locate the claude binary (same one this account uses interactively).
export PATH="$HOME/.local/bin:$PATH"
CLAUDE_BIN="$(command -v claude || true)"
[ -n "$CLAUDE_BIN" ] || die "claude not found on PATH"

# No --model given? Fall back to the explicit default (not the account default).
MODEL_SOURCE="requested"
[ -n "$MODEL" ] || { MODEL="$DEFAULT_MODEL"; MODEL_SOURCE="default"; }
# The default is Opus on medium effort; a named model keeps its own effort from settings.
[ "$MODEL_SOURCE" = "default" ] && [ -z "$EFFORT" ] && EFFORT="$DEFAULT_EFFORT"

# Validate the model up-front so typos fail here, not inside tmux.
if [ -n "$MODEL" ]; then
  case "$MODEL" in
    fable|opus|sonnet|haiku|fable\[1m\]|opus\[1m\]|sonnet\[1m\]|claude-*) : ;;
    *) die "unrecognized model '$MODEL' (use fable|opus|sonnet|haiku, <alias>[1m], or a claude-* id)" ;;
  esac
fi

# Validate the effort level up-front too. Passed through as `claude --effort`.
if [ -n "$EFFORT" ]; then
  case "$EFFORT" in
    low|medium|high|xhigh|max) : ;;
    *) die "unrecognized effort '$EFFORT' (use low|medium|high|xhigh|max)" ;;
  esac
fi

# Base name: explicit override, else the dir basename.
BASE="${NAME_OVERRIDE:-$(basename "$DIR")}"
# Slugify: lowercase, non-alphanumeric -> '-', collapse, trim.
SLUG="$(printf '%s' "$BASE" | tr '[:upper:]' '[:lower:]' \
        | sed -E 's/[^a-z0-9]+/-/g; s/-+/-/g; s/^-//; s/-$//')"
[ -n "$SLUG" ] || SLUG="session"

# Prefix every factory-spawned session with mbp- so bulk ops (clear.sh --all,
# kill.sh --all) can target only our sessions. Also tagged @mbp_factory after
# launch (below). Skip if the name is already prefixed.
case "$SLUG" in
  mbp-*) : ;;
  *)     SLUG="mbp-$SLUG" ;;
esac

# Auto-suffix on tmux session-name collision (=name forces an exact match).
NAME="$SLUG"
i=2
while tmux has-session -t "=$NAME" 2>/dev/null; do
  NAME="${SLUG}-${i}"
  i=$((i + 1))
done

# Find a per-project init script to source before launch.
INIT=""
if [ "$RUN_INIT" -eq 1 ]; then
  if   [ -f "$DIR/init.sh" ];         then INIT="$DIR/init.sh"
  elif [ -f "$DIR/.claude/init.sh" ]; then INIT="$DIR/.claude/init.sh"
  fi
fi

# Pre-trust the directory so the spawned session does not stall on the
# workspace-trust dialog (no interactive flag skips it). Trust lives in
# ~/.claude.json keyed by the *canonical* (symlink-resolved) path. We only
# write when the dir is not already trusted, so already-trusted projects
# trigger no change. Disable with --no-trust.
CANON="$(readlink -f "$DIR" 2>/dev/null || echo "$DIR")"
TRUST_STATE="skipped"
if [ "$DRY_RUN" -eq 0 ] && [ "$RUN_TRUST" -eq 1 ]; then
  if command -v python3 >/dev/null 2>&1; then
    TRUST_STATE="$(python3 - "$CANON" <<'PY'
import json, os, sys, tempfile
path = sys.argv[1]
cfg = os.path.expanduser("~/.claude.json")
try:
    with open(cfg) as f:
        d = json.load(f)
except Exception:
    print("no ~/.claude.json (session will prompt once)"); sys.exit(0)
projects = d.setdefault("projects", {})
ent = projects.get(path)
if isinstance(ent, dict) and ent.get("hasTrustDialogAccepted") is True:
    print("already trusted"); sys.exit(0)
if not isinstance(ent, dict):
    ent = {}; projects[path] = ent
ent["hasTrustDialogAccepted"] = True
ent.setdefault("projectOnboardingSeenCount", 0)
d_dir = os.path.dirname(cfg)
fd, tmp = tempfile.mkstemp(dir=d_dir, prefix=".claude.json.", suffix=".tmp")
try:
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=2)
    os.replace(tmp, cfg)
    print("trusted now")
except Exception as e:
    try: os.unlink(tmp)
    except OSError: pass
    print(f"could not write (session will prompt once): {e}")
PY
)"
  else
    TRUST_STATE="python3 missing (session will prompt once)"
  fi
fi

# Assemble the command line we will "type" into the session's interactive
# login shell. Running it there (rather than via `tmux new-session "cmd"`,
# which spawns a bare non-login shell) means conda/mamba, pyenv, nvm and other
# functions from init.sh are defined — exactly as if you opened a terminal
# and ran it yourself.
MODEL_FLAG=""
[ -n "$MODEL" ] && MODEL_FLAG="--model $(printf '%q' "$MODEL")"   # quoted: [1m] is a glob

CMD="export PATH=\"\$HOME/.local/bin:\$PATH\"; "
[ -n "$INIT" ] && CMD="${CMD}. $(printf '%q' "$INIT"); "
CMD="${CMD}$(printf '%q' "$CLAUDE_BIN")$([ -n "$RESUME" ] && printf " --resume %q" "$RESUME") --remote-control $(printf '%q' "$NAME") -n $(printf '%q' "$NAME")"
[ -n "$MODEL_FLAG" ] && CMD="${CMD} $MODEL_FLAG"
[ -n "$EFFORT" ] && CMD="${CMD} --effort $(printf '%q' "$EFFORT")"
[ "$CHROME" -eq 1 ] && CMD="${CMD} --chrome"
CMD="${CMD} --dangerously-skip-permissions"

if [ "$MODEL_SOURCE" = "default" ]; then
  MODEL_DISPLAY="$MODEL (default)"
else
  MODEL_DISPLAY="$MODEL"
fi
EFFORT_DISPLAY="${EFFORT:-(default)}"

if [ "$DRY_RUN" -eq 1 ]; then
  echo "DRY RUN — would run:"
  echo "  tmux new-session -d -s $NAME -c $DIR"
  echo "  tmux set-option  -t $NAME @mbp_factory 1"
  echo "  tmux send-keys  -t $NAME -l -- $CMD"
  echo "  tmux send-keys  -t $NAME Enter"
  echo
  echo "  session / remote name : $NAME"
  echo "  directory             : $DIR"
  echo "  canonical path        : $CANON"
  echo "  model                 : $MODEL_DISPLAY"
  echo "  effort                : $EFFORT_DISPLAY"
  echo "  init script           : ${INIT:-(none)}"
  echo "  pre-trust             : $([ "$RUN_TRUST" -eq 1 ] && echo "yes (if not already trusted)" || echo "no (--no-trust)")"
  exit 0
fi

# Start a fresh interactive login shell in the target dir, then type the
# init + launch line into it.
tmux new-session -d -s "$NAME" -c "$DIR"
tmux set-option -t "$NAME" @mbp_factory 1   # provenance tag for bulk ops
tmux send-keys -t "$NAME" -l -- "$CMD"
tmux send-keys -t "$NAME" Enter

cat <<EOF
✓ Spawned remote-controlled Claude session

  session / remote name : $NAME   <- appears on claude.ai / mobile app
  directory             : $DIR
  model                 : $MODEL_DISPLAY
  effort                : $EFFORT_DISPLAY
  init sourced          : ${INIT:-(none)}
  workspace trust       : $TRUST_STATE

  Attach locally : tmux attach -t $NAME
  Detach         : Ctrl-b d
  Kill           : tmux kill-session -t $NAME

Remote Control is active now — drive it from claude.ai or the mobile app.
EOF
