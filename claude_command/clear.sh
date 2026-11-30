#!/usr/bin/env bash
# clear.sh — Wipe a spawned session's conversation context (like typing /clear)
# WITHOUT killing the process or dropping Remote Control.
#
# Usage:
#   clear.sh <name> [<name> ...]   # clear specific sessions
#   clear.sh --all                 # clear every factory session EXCEPT this one
#   clear.sh --all --dry-run       # preview what --all would clear
#
# Notes:
#   * --all targets only factory sessions: name starts with "mbp-" OR the
#     @mbp_factory tmux option is set. It always skips the session this command
#     runs in, and refuses if you name the current session directly — so it can
#     never wipe its own context or unrelated (non-factory) tmux sessions.
#   * Matching is exact: mbp-crosssell != mbp-crosssell-2.
#   * A /clear lands cleanly only at an idle prompt. If the target is mid-turn,
#     let it finish first.
#
set -euo pipefail

die() { echo "Error: $*" >&2; exit 1; }

command -v tmux >/dev/null 2>&1 || die "tmux not found (install with: brew install tmux)"

ALL=0
DRY_RUN=0
TARGETS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --all)     ALL=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
    -*)        die "unknown option: $1" ;;
    *)         TARGETS+=("$1"); shift ;;
  esac
done

# Which session are we running inside? (Skip it so we never wipe ourselves.)
CURRENT=""
[ -n "${TMUX:-}" ] && CURRENT="$(tmux display-message -p '#{session_name}' 2>/dev/null || true)"

# A session is "factory" if its name is mbp-* or it carries the @mbp_factory tag.
is_factory() {
  case "$1" in mbp-*) return 0 ;; esac
  [ "$(tmux show-options -t "$1" -v @mbp_factory 2>/dev/null || true)" = "1" ]
}

if [ "$ALL" -eq 1 ]; then
  [ "${#TARGETS[@]}" -eq 0 ] || die "--all takes no session names"
  while IFS= read -r s; do
    [ -n "$s" ] || continue
    [ "$s" = "$CURRENT" ] && continue
    is_factory "$s" && TARGETS+=("$s")
  done < <(tmux list-sessions -F '#{session_name}' 2>/dev/null || true)
  [ "${#TARGETS[@]}" -gt 0 ] || { echo "No other factory sessions to clear."; exit 0; }
else
  [ "${#TARGETS[@]}" -gt 0 ] || die "name at least one session, or use --all"
  for t in "${TARGETS[@]}"; do
    [ "$t" = "$CURRENT" ] && die "refusing to clear the current session ($CURRENT)"
  done
fi

for name in "${TARGETS[@]}"; do
  if ! tmux has-session -t "=$name" 2>/dev/null; then
    echo "skip (no such session): $name"; continue
  fi
  # Target the session's unique pane id. send-keys does NOT accept the "=name"
  # exact-match prefix (it looks for a pane literally named "=name"), and a bare
  # "name" would prefix-match the wrong session (mbp-foo vs mbp-foo-2). Resolving
  # to the %N pane id via list-panes -t "=name" is both exact and unambiguous.
  pane="$(tmux list-panes -t "=$name" -F '#{pane_id}' 2>/dev/null | head -1)"
  if [ -z "$pane" ]; then
    echo "skip (no pane): $name"; continue
  fi
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "would clear: $name"
  else
    tmux send-keys -t "$pane" C-u          # wipe any half-typed input first
    tmux send-keys -t "$pane" -l -- "/clear"
    tmux send-keys -t "$pane" Enter
    echo "cleared: $name"
  fi
done
