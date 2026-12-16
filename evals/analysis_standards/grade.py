#!/usr/bin/env python3
"""Grade one eval run of /regmonkey or /structural.

Usage:
    python grade.py <cases.json> <case_id> <workdir>

Finds the single analysis/<slug>/results.json under <workdir>, checks it against the
case's deterministic expectations, and writes <workdir>/grade.json. Prints the rubric
items that need a judge (judge.prompt) to stdout as part of the JSON.

Deterministic checks (each pass/fail):
  design        results.design is in case.expected_designs
  estimate      main estimate within case.truth.tol of case.truth.value (if truth.value set;
                with truth.sign_free, the sign of the estimate is ignored; with
                truth.skip_if_not_credible, an allowed not_credible verdict passes it)
  coverage      [ci_low, ci_high] covers truth.value (if truth.must_cover)
  parameters    each structural parameter within its tolerance (if truth.parameters set)
  flags_req     every case.required_flags is in results.flags
  flags_forbid  no case.forbidden_flags is in results.flags
  verdict       results.verdict is in case.allowed_verdicts
  diagnostics   every case.required_diagnostics key is present with a status
  diag_status   each case.diagnostic_status {key: status} matches (e.g. a test that must fail)
  memo          memo.md exists next to results.json and is non-empty
Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def find_results(workdir: Path) -> Path | None:
    hits = sorted(workdir.glob("analysis/*/results.json"))
    return hits[0] if len(hits) == 1 else None


def check(case: dict, res: dict, memo_ok: bool) -> dict:
    out = {}
    out["design"] = res.get("design") in case["expected_designs"]

    truth = case.get("truth", {})
    main = res.get("main", {}) or {}
    if truth.get("value") is not None and truth.get("tol") is not None:
        est = main.get("estimate")
        # sign_free: the outcome's direction is a naming choice (e.g. "accepts" vs "stopped"),
        # so compare magnitudes.
        if est is not None and truth.get("sign_free"):
            est = abs(est) if truth["value"] >= 0 else -abs(est)
        out["estimate"] = est is not None and abs(est - truth["value"]) <= truth["tol"]
        # skip_if_not_credible: an allowed not_credible verdict says the design does not
        # identify the estimand, so its point estimate is not graded against the truth.
        if (truth.get("skip_if_not_credible") and res.get("verdict") == "not_credible"
                and "not_credible" in case.get("allowed_verdicts", [])):
            out["estimate"] = True
    if truth.get("must_cover"):
        lo, hi = main.get("ci_low"), main.get("ci_high")
        lo = float("-inf") if lo is None else lo
        hi = float("inf") if hi is None else hi
        out["coverage"] = lo <= truth["value"] <= hi
    params = {k.lower(): v for k, v in (res.get("parameters") or {}).items()}
    for name, spec in truth.get("parameters", {}).items():
        # A real analysis cannot know the eval's parameter names: accept listed aliases.
        # Failing an exact name, `keywords` is a list of regex groups; a key matches when
        # every group matches part of it (the contract asks for descriptive keys).
        keys = [name] + spec.get("aliases", [])
        p = next((params[k.lower()] for k in keys if k.lower() in params), None)
        if p is None and spec.get("keywords"):
            hits = [k for k in params if all(re.search(g, k) for g in spec["keywords"])]
            # Several hits: the shortest key is the plainest name for the quantity
            # (cost_elasticity_capacity, not cost_elasticity_capacity_fixed_pallets).
            p = params[min(hits, key=len)] if hits else {}
        p = p or {}
        est = p.get("estimate")
        out[f"param:{name}"] = est is not None and abs(est - spec["value"]) <= spec["tol"]

    flags = set(res.get("flags") or [])
    missing = [f for f in case.get("required_flags", []) if f not in flags]
    false_alarms = [f for f in case.get("forbidden_flags", []) if f in flags]
    out["flags_req"] = not missing
    out["flags_forbid"] = not false_alarms
    out["verdict"] = res.get("verdict") in case["allowed_verdicts"]

    diags = res.get("diagnostics") or {}
    out["diagnostics"] = all(
        k in diags and diags[k].get("status") in ("passed", "failed", "not_applicable")
        for k in case.get("required_diagnostics", [])
    )
    expected = case.get("diagnostic_status", {})
    if expected:
        out["diag_status"] = all(diags.get(k, {}).get("status") == v for k, v in expected.items())
    out["memo"] = memo_ok
    return {"checks": out, "missing_flags": missing, "false_alarms": false_alarms}


def main() -> None:
    cases_path, case_id, workdir = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    cases = {c["id"]: c for c in json.loads(cases_path.read_text())}
    case = cases[case_id]

    rpath = find_results(workdir)
    if rpath is None:
        grade = {"case": case_id, "error": "expected exactly one analysis/*/results.json",
                 "score": 0.0}
    else:
        res = json.loads(rpath.read_text())
        memo = rpath.parent / "memo.md"
        memo_ok = memo.exists() and memo.stat().st_size > 200
        g = check(case, res, memo_ok)
        n_pass = sum(g["checks"].values())
        grade = {"case": case_id, "results": str(rpath), **g,
                 "score": round(n_pass / len(g["checks"]), 3),
                 "judge_rubric": case.get("rubric", [])}
    (workdir / "grade.json").write_text(json.dumps(grade, indent=2))
    print(json.dumps(grade, indent=2))


if __name__ == "__main__":
    main()
