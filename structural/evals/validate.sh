#!/usr/bin/env bash
# Check that each /structural eval case is solvable and discriminating:
# the reference solution must score 1.0, the naive solution must fail at least one check.
# Usage: validate.sh [case ...]   (default: all cases; output in $TMPDIR/structural_validate)
set -euo pipefail
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2

HERE="$(cd "$(dirname "$0")" && pwd)"
GRADE="$HERE/../../analysis_standards/evals/grade.py"
OUT="${STRUCT_VALIDATE_OUT:-${TMPDIR:-/tmp}/structural_validate}"
# Call the env binary directly: `micromamba run` takes a lock that serializes parallel runs.
PY=("${WORK_ENV:-$HOME/mamba/envs/work}/bin/python")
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
CASES=("$@"); [[ ${#CASES[@]} -gt 0 ]] || CASES=(demand_logit_endog ddc_rust ddc_beta blp_rc merger_logit production_acf auction_gpv entry_br smm_search demand_logit_smallcells cost_scale_panel cost_utilization_twomeasures)
for case in "${CASES[@]}"; do
  "${PY[@]}" "$HERE/generate.py" "$case" "$OUT/$case/data"
  case "$case" in
    demand_logit_endog) cmd=("$HERE/reference/demand_logit_endog.py") ;;
    ddc_rust)           cmd=("$HERE/reference/ddc.py" rust) ;;
    ddc_beta)           cmd=("$HERE/reference/ddc.py" beta) ;;
    *)                  cmd=("$HERE/reference/$case.py") ;;
  esac
  read -r s f <<< "$(EXTRA= run "$case" correct "${cmd[@]}")"
  printf '%-20s %-8s %-6s %s\n' "$case" correct "$s" "$f"
  read -r s f <<< "$(EXTRA=--naive run "$case" naive "${cmd[@]}")"
  printf '%-20s %-8s %-6s %s\n' "$case" naive "$s" "$f"
done
