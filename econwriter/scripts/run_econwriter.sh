#!/usr/bin/env bash
# Portable launcher for econwriter_cli.py using a Python env outside Dropbox.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CLI="$SCRIPT_DIR/econwriter_cli.py"

has_tinker() {
    PYTHONSAFEPATH=1 "$1" -c "import tinker, tml_renderers" </dev/null >/dev/null 2>&1
}

NEEDS_TINKER=1
for arg in "$@"; do
    case "$arg" in
        --dry-run|--list-models|--help|-h)
            NEEDS_TINKER=0
            ;;
    esac
done

for cand in \
    "${ECONWRITER_PYTHON:-}" \
    "$HOME/Research_Local/EconWriter/.venv/bin/python" \
    "$HOME/econwriter-env/bin/python" \
    "$(command -v python3 || true)"; do
    if [[ -n "$cand" && -x "$cand" ]]; then
        if [[ "$NEEDS_TINKER" -eq 0 ]] || has_tinker "$cand"; then
            exec env PYTHONSAFEPATH=1 "$cand" "$CLI" "$@"
        fi
    fi
done

echo "No Python environment with 'tinker' and 'tml_renderers' found." >&2
echo "Create one outside Dropbox with:" >&2
echo "  uv venv ~/econwriter-env && uv pip install --python ~/econwriter-env/bin/python tinker tml-renderers" >&2
echo "Or set ECONWRITER_PYTHON=/path/to/python." >&2
exit 1
