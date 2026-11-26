# /regmonkey eval ledger

Rules: `analysis_standards/evals/HILLCLIMB.md`. One entry per diagnosed failure or edit.

## Run 1 (2026-11-25, skill at commit fda3f46, 9 original cases)

| Case | Score | Failed | Diagnosis | Edit | Prediction | Result |
|---|---|---|---|---|---|---|
| did_staggered_het | 0.875 | verdict (fragile; expected credible) | Estimate 0.958 vs truth 0.942; TWFE 0.151 flagged; judge all PASS. Skill applied the did.md HonestDiD rule (breakdown Mbar < 1 → fail) to the 9-year average ATT (Mbar 0.625); first-3-year average had Mbar 1.25. Relative-magnitudes bounds compound across post periods, so long-horizon averages fail mechanically even under true parallel trends. Card rule too strict, not a skill-following error. | pending: did.md — apply the Mbar threshold to the first post period (or the short-horizon average); report the long-horizon breakdown without letting it alone set the verdict | did_staggered_het verdict → credible; did_pretrend stays fragile/not_credible | pending |
