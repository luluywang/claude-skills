#!/usr/bin/env bash
# kill.sh — End spawned session(s) entirely (process + Remote Control gone).
#
# Usage:
#   kill.sh <name> [<name> ...]   # kill specific sessions (factory or not)
#   kill.sh --all                 # kill every factory session EXCEPT this one
#   kill.sh --all --dry-run       # preview what --all would kill
#
# Notes:
#   * Explicit names kill ANY tmux session by exact match — factory or not.
#     Matching is exact: mbp-crosssell != mbp-crosssell-2.
#   * --all targets only factory sessions: name starts with "mbp-" OR the
#     @mbp_factory tmux option is set. It always skips the session this command
#     runs in, so it never kills the window you launched it from.
#   * Killing drops the session's Remote Control immediately. To wipe context
#     but keep the session alive, use clear.sh instead.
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
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    -*)        die "unknown option: $1" ;;
    *)         TARGETS+=("$1"); shift ;;
  esac
done

# Which session are we running inside? (Skip it so we never kill ourselves.)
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
  [ "${#TARGETS[@]}" -gt 0 ] || { echo "No other factory sessions to kill."; exit 0; }
else
  [ "${#TARGETS[@]}" -gt 0 ] || die "name at least one session, or use --all"
fi

for name in "${TARGETS[@]}"; do
  if ! tmux has-session -t "=$name" 2>/dev/null; then
    echo "skip (no such session): $name"; continue
  fi
  if [ "$name" = "$CURRENT" ]; then
    echo "skip (current session): $name"; continue
  fi
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "would kill: $name"
  else
    tmux kill-session -t "=$name"
    echo "killed: $name"
  fi
done
