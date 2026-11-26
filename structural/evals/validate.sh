#!/usr/bin/env bash
# Check that each /structural eval case is solvable and discriminating:
# the reference solution must score 1.0, the naive solution must fail at least one check.
# Usage: validate.sh [outroot]   (default: $TMPDIR/structural_validate)
set -euo pipefail
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2

HERE="$(cd "$(dirname "$0")" && pwd)"
GRADE="$HERE/../../analysis_standards/evals/grade.py"
OUT="${1:-${TMPDIR:-/tmp}/structural_validate}"
PY=(micromamba run -n work python)
rm -rf "$OUT"; mkdir -p "$OUT"

# case | reference command (data dir and work dir appended) | naive extra args
run() {
  local case="$1" kind="$2"; shift 2
  local w="$OUT/$case/$kind"
  mkdir -p "$w"
  "${PY[@]}" "$@" "$OUT/$case/data" "$w" ${EXTRA:-} > "$w/ref.log" 2>&1 || { echo "ERROR"; return; }
  "${PY[@]}" "$GRADE" "$HERE/cases.json" "$case" "$w" > /dev/null
  "${PY[@]}" -c "import json,sys; g=json.load(open('$w/grade.json')); \
f=[k for k,v in g.get('checks',{}).items() if not v]; print(g['score'], ','.join(f) or '-')"
}

printf '%-20s %-8s %-6s %s\n' case solution score failed_checks
for case in demand_logit_endog ddc_rust ddc_beta; do
  "${PY[@]}" "$HERE/generate.py" "$case" "$OUT/$case/data"
  case "$case" in
    demand_logit_endog) cmd=("$HERE/reference/demand_logit_endog.py") ;;
    ddc_rust)           cmd=("$HERE/reference/ddc.py" rust) ;;
    ddc_beta)           cmd=("$HERE/reference/ddc.py" beta) ;;
  esac
  read -r s f <<< "$(EXTRA= run "$case" correct "${cmd[@]}")"
  printf '%-20s %-8s %-6s %s\n' "$case" correct "$s" "$f"
  read -r s f <<< "$(EXTRA=--naive run "$case" naive "${cmd[@]}")"
  printf '%-20s %-8s %-6s %s\n' "$case" naive "$s" "$f"
done
