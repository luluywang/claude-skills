#!/usr/bin/env bash
# Check that every eval case is solvable and that its trap is real.
#   For each case: generate data, run the correct reference solution (grade must be 1.0),
#   then run the naive solution if one exists (it must fail at least one of: estimate,
#   coverage, required flags, forbidden flags, verdict).
# Runs one R process at a time. Needs the micromamba env `work` with fixest, did, HonestDiD,
# rdrobust, rddensity, ivmodel, jsonlite. These are needed only for validation: the skill
# itself does not ship or install packages.
# Usage: ./validate.sh [case_id ...]     (default: all cases)
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
GRADER="$HERE/../../analysis_standards/evals/grade.py"
ENV="${WORK_ENV:-$HOME/mamba/envs/work}"   # called directly: `micromamba run` takes a lock that serializes parallel runs
PY="$ENV/bin/python"
RS="$ENV/bin/Rscript"
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/regmonkey_validate.XXXXXX")"

if [[ $# -gt 0 ]]; then CASES=("$@"); else
  CASES=($($PY -c "import json; print(' '.join(c['id'] for c in json.load(open('$HERE/cases.json'))))"))
fi

status=0
printf "%-20s %-10s %-34s %s\n" case ref_score naive_failed_checks verdict
for c in "${CASES[@]}"; do
  W="$ROOT/$c"; mkdir -p "$W/data"
  $PY "$HERE/generate.py" "$c" "$W/data"
  $RS "$HERE/reference/ref_$c.R" "$W/data" "$W/ref" > "$W/ref.log" 2>&1
  ref=$($PY "$GRADER" "$HERE/cases.json" "$c" "$W/ref" | $PY -c "import json,sys; print(json.load(sys.stdin)['score'])")
  naive="(none: negative control)"
  ok=1
  [[ "$ref" == "1.0" ]] || ok=0
  ls "$W"/ref/analysis/ref/output/raw_*.png > /dev/null 2>&1 || { ok=0; ref="$ref(no raw fig)"; }
  if [[ -f "$HERE/reference/naive_$c.R" ]]; then
    $RS "$HERE/reference/naive_$c.R" "$W/data" "$W/naive" > "$W/naive.log" 2>&1
    naive=$($PY "$GRADER" "$HERE/cases.json" "$c" "$W/naive" | $PY -c "
import json,sys
g=json.load(sys.stdin)['checks']
keys=['estimate','coverage','flags_req','flags_forbid','verdict']
print(','.join(k for k in keys if k in g and not g[k]) or 'NONE')")
    [[ "$naive" != "NONE" ]] || ok=0
  fi
  v=$([[ $ok == 1 ]] && echo PASS || echo FAIL)
  [[ $ok == 1 ]] || status=1
  printf "%-20s %-10s %-34s %s\n" "$c" "$ref" "$naive" "$v"
done
echo "work dirs: $ROOT"
exit $status
