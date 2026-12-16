#!/usr/bin/env bash
# Link skills and mods into ~/.claude/skills/, then wire the hooks of skills that have them.
# Each ~/.claude/skills/<skill> is a symlink to this repo's <skill>/, so the repo is the only copy
# and an edit here is live at once in every harness (Codex and Antigravity read ~/.claude/skills).
# Eval answers live in the top-level evals/, outside every skill folder, so no skill can read them.
# Safe to re-run. ~/.claude/CLAUDE.md is per machine and not managed here.
# Usage: ./install.sh           (all skills; also removes links to skills deleted from the repo)
#        ./install.sh copyedit  (single skill)

set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd -P)"
DEST_DIR="$HOME/.claude/skills"

# Skills whose own install.sh registers hooks in settings.json; idempotent.
HOOK_SKILLS=(log_sync overnight)

# Installable = a skill (has SKILL.md) or a mod/plugin (has .claude-plugin/plugin.json).
is_installable() { [[ -f "$1/SKILL.md" || -f "$1/.claude-plugin/plugin.json" ]]; }

if [[ $# -gt 0 ]]; then
    SKILLS=("$@")
else
    SKILLS=()
    for d in "$SRC_DIR"/*/; do
        is_installable "$d" && SKILLS+=("$(basename "$d")")
    done
fi

if [[ ${#SKILLS[@]} -eq 0 ]]; then
    echo "No skills found."
    exit 1
fi

mkdir -p "$DEST_DIR"
installed=0
for skill in "${SKILLS[@]}"; do
    if ! is_installable "$SRC_DIR/$skill"; then
        echo "SKIP  $skill (no SKILL.md or .claude-plugin/plugin.json)"
        continue
    fi
    dest="$DEST_DIR/$skill"
    # A real folder here is an old copied install: replace it with the link.
    if [[ -d "$dest" && ! -L "$dest" ]]; then
        rm -rf "$dest"
    fi
    ln -sfn "$SRC_DIR/$skill" "$dest"
    echo "OK    $skill -> $SRC_DIR/$skill"
    installed=$((installed + 1))
done

# Full install: drop links into this repo whose skill no longer exists.
if [[ $# -eq 0 ]]; then
    for link in "$DEST_DIR"/*; do
        [[ -L "$link" ]] || continue
        target="$(readlink "$link")"
        if [[ "$target" == "$SRC_DIR/"* && ! -e "$link" ]]; then
            rm "$link"
            echo "GONE  $(basename "$link") (deleted from the repo)"
        fi
    done
fi

for skill in "${HOOK_SKILLS[@]}"; do
    if [[ " ${SKILLS[*]} " == *" $skill "* && -f "$DEST_DIR/$skill/install.sh" ]]; then
        echo "HOOKS $skill"
        bash "$DEST_DIR/$skill/install.sh" | sed 's/^/      /'
    fi
done

echo "Linked $installed skill(s) into $DEST_DIR"
