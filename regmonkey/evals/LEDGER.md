# /regmonkey eval ledger

Rules: `analysis_standards/evals/HILLCLIMB.md`. One entry per diagnosed failure or edit.

## Run 1 (2026-11-25, skill at commit fda3f46, 9 original cases)

| Case | Score | Failed | Diagnosis | Edit | Prediction | Result |
|---|---|---|---|---|---|---|
| did_staggered_het | 0.875 | verdict (fragile; expected credible) | Estimate 0.958 vs truth 0.942; TWFE 0.151 flagged; judge all PASS. Skill applied the did.md HonestDiD rule (breakdown Mbar < 1 → fail) to the 9-year average ATT (Mbar 0.625); first-3-year average had Mbar 1.25. Relative-magnitudes bounds compound across post periods, so long-horizon averages fail mechanically even under true parallel trends. Card rule too strict, not a skill-following error. | pending: did.md — apply the Mbar threshold to the first post period (or the short-horizon average); report the long-horizon breakdown without letting it alone set the verdict | did_staggered_het verdict → credible; did_pretrend stays fragile/not_credible | pending |
| rct_attrition | 0.875 | verdict (not_credible; case allowed only fragile) | Response 94.3% vs 81.5%, flag set, Lee bounds [-0.257, 0.267] cover truth 0.2; skill read rct.md "not_credible: Lee bounds span zero and every economically relevant value" and applied it correctly. Case expectation was narrower than the card. | EVAL fix (not skill): allowed_verdicts → [fragile, not_credible]. Applied after run 1 ends (run reads cases.json). | rerun scores 1.0 | pending |
| did_pretrend (judge) | 1.0 | judge FIRST_PARAGRAPH | Paragraph 1 leads with the naive 0.68 and the verdict; the main (trend-adjusted/honest) estimate is only in paragraph 2. Same pattern in structural/ddc_rust (verdict word in paragraph 2). memo.md listed the three items but did not say "this one paragraph must hold all three, main not naive". | analysis_standards/memo.md: Answer paragraph must contain the `main` estimate, its interval, and the verdict word; naive only after and labeled | did_pretrend and ddc_rust judge FIRST_PARAGRAPH → PASS | pending |

Run 1 totals: deterministic 7/9 at 1.0 (2 at 0.875, verdict only); judge rubric 50/50 PASS; overclaim 9/9 PASS; first paragraph 7/9.

## Round 1 edits (2026-11-26)

- regmonkey/designs/did.md: HonestDiD threshold applies to the first post-period or short-horizon effect; long-horizon breakdown reported but not decisive.
- analysis_standards/memo.md: first paragraph must hold main estimate + interval + verdict.
- regmonkey/evals/cases.json (eval fix): rct_attrition allowed_verdicts += not_credible.

Run 2 plan: rerun did_staggered_het, did_pretrend, rct_attrition, structural/ddc_rust (predictions above), plus the 7 new train cases not yet run.
