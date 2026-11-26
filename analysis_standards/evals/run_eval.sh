#!/usr/bin/env bash
# Run one eval case end to end: generate data, run the skill headless, grade, judge.
#
# Usage: run_eval.sh <skill> <case_id> [outroot]
#   skill   regmonkey | structural
#   outroot default: $TMPDIR/analysis_evals
#
# Each run costs one full headless Claude session plus one judge call. Run cases one at a
# time: the skill's own scripts count against the 8-thread local budget.
set -euo pipefail

SKILL="$1"; CASE="$2"; OUTROOT="${3:-${TMPDIR:-/tmp}/analysis_evals}"
HERE="$(cd "$(dirname "$0")" && pwd)"
# Cases, generators, and answers come from the repo copy; install.sh never installs evals/,
# so the skill under test cannot read the answers. The skill itself runs from ~/.claude/skills.
REPO="$(cd "$HERE/../.." && pwd)"
EVALS="$REPO/$SKILL/evals"
CASES="$EVALS/cases.json"
# Call the env binary directly: `micromamba run` takes a lock that serializes parallel runs.
PY="${WORK_ENV:-$HOME/mamba/envs/work}/bin/python"
CLAUDE_BIN="$(command -v claude || echo "$HOME/.local/bin/claude")"

WORK="$OUTROOT/$SKILL/$CASE/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$WORK/data"
$PY "$EVALS/generate.py" "$CASE" "$WORK/data"

PROMPT="$($PY -c "import json,sys; c={x['id']:x for x in json.load(open('$CASES'))}['$CASE']; print(c['prompt'])")"
echo "[run_eval] $SKILL/$CASE in $WORK"
( cd "$WORK" && "$CLAUDE_BIN" -p "/$SKILL $PROMPT" --permission-mode bypassPermissions \
    > "$WORK/transcript.txt" 2>&1 ) || echo "[run_eval] claude exited nonzero"

$PY "$HERE/grade.py" "$CASES" "$CASE" "$WORK" > /dev/null

# Judge: fill judge.prompt with the case's hidden note and rubric.
JUDGE="$($PY - "$CASES" "$CASE" "$HERE/judge.prompt" <<'EOF'
import json, sys
cases = {c["id"]: c for c in json.load(open(sys.argv[1]))}
c = cases[sys.argv[2]]
t = open(sys.argv[3]).read()
print(t.replace("{case_id}", c["id"]).replace("{dgp_note}", c["dgp_note"])
       .replace("{rubric}", "\n".join(f"- {r}" for r in c.get("rubric", []))))
EOF
)"
( cd "$WORK" && "$CLAUDE_BIN" -p "$JUDGE" --permission-mode bypassPermissions \
    > "$WORK/judge.json" 2>&1 ) || echo "[run_eval] judge exited nonzero"

echo "[run_eval] grade: $($PY -c "import json; print(json.load(open('$WORK/grade.json'))['score'])")"
echo "[run_eval] files: $WORK/grade.json $WORK/judge.json"
