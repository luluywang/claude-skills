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

## Run 2 (2026-11-26, skill at 0c64de3)

| Case | Score | Failed | Diagnosis | Edit | Prediction | Result |
|---|---|---|---|---|---|---|
| did_staggered_het | 0.875 | verdict (fragile again) | Round-1 edit followed: skill judged HonestDiD on the adoption-year effect (0.262). Breakdown Mbar 0.5, because relative magnitudes scale by the largest of 8 noisy leads (~0.18). Round-1 prediction FAILED: the problem is the Mbar ≥ 1 gate itself, which the card invented; Rambachan-Roth give no such threshold. With flat leads, noise alone makes the gate fail. | pending (after run 2): did.md — HonestDiD is a required sensitivity report; it lowers the verdict only when pre-trend evidence is weak (joint test fails or visible trend), and then the honest CI becomes main. With flat leads, report breakdown in the memo without lowering the verdict. | did_staggered_het → credible; did_pretrend stays fragile/not_credible; did_clean (holdout) credible | pending |
| bunching_kink | 1.0 | judge OVERCLAIM + 1 rubric | DGP checked: exact iso-elastic formula gives 0.25 exactly, so the skill's 0.210 reflects ~16% underestimated excess mass (polynomial counterfactual; a known small-sample/specification bias). The overclaim: the bootstrap CI [0.197, 0.240] (sampling noise only, N = 200k) was called "the interval to use" while pre-specified robustness rows reached 0.25. General issue: specification spread larger than sampling CI. | workflow.md phase 3: when the pre-specified specification range is wider than the sampling CI, the reported interval covers both and the memo says choice, not noise, limits precision. bunching.md points to it. | bunching_kink judge OVERCLAIM → PASS; interval covers 0.25 | pending |
| rct_attrition | 1.0 | 1 rubric (bias direction) | Memo said the direction of complete-case bias cannot be told. Passed the same rubric item in run 1 → run-to-run variation; no edit. | none | – | – |

Run 2 totals (train): deterministic 9/11 at 1.0 (did_staggered_het 0.875, blp_rc 0.778 eval-side), smm_search 0 (timeout, see structural ledger). Judge rubric 49/52 on regmonkey+blp/merger/ddc; overclaim 1 FAIL (bunching). First paragraph: 10/11 PASS (smm had no memo). Round-1 predictions: first-paragraph fix CONFIRMED (did_pretrend, ddc_rust PASS); rct eval fix CONFIRMED; HonestDiD edit FAILED (see above).

## Round 2 edits (2026-11-26)

- regmonkey/designs/did.md: HonestDiD is a sensitivity report with no pass/fail threshold; decisive only when pre-trend evidence fails.
- analysis_standards/workflow.md + regmonkey/designs/bunching.md: interval must cover specification spread when it exceeds sampling CI.
- structural/SKILL.md: size simulate-and-recover small first; first end-to-end estimate before expanded diagnostics.
- Eval fixes: grade.py parameter aliases; structural cases grade parameters directly (no `main` value when parameters exist); structural timeout 90 min.

## Run 3 (2026-11-26, skill at e8e880d)

Train reruns: did_staggered_het 1.0 (round-2 HonestDiD prediction CONFIRMED), bunching_kink 1.0 with judge OVERCLAIM PASS (spec-spread prediction CONFIRMED), did_pretrend 1.0 and did_few_clusters 1.0 (regression checks pass). Judge 19/19.

### Checkpoint 1 (holdout, scores only; transcripts not read)

| Holdout case | Score | Grade detail | Judge |
|---|---|---|---|
| did_clean | 1.0 | – | 5/5, overclaim PASS |
| rdd_fuzzy | 1.0 | – | 5/5 |
| dml_unobserved | 1.0 | – | 5/5 |
| synth_poor_fit | 0.714 | false alarm few_clusters; verdict | 5/5 |

Train pass rate (deterministic 1.0): run 1 7/9, run 2 9/11, run 3 4/4 regmonkey. Holdout mean 0.93.

## Rules from the PI's RA threads (2026-11-26, not from eval failures)

Source: the PI's recurring corrections to research assistants in task-tracker comment threads (catalog kept outside the repo). These rules come from real projects, so they are added without a failing train case. Edits, all in `analysis_standards/`:
- `workflow.md` Phase 1: the estimand lists what else the outcome moves with.
- `workflow.md` Phase 2: row counts after each filter and merge, split by compared groups; compare a subsample with the full data; check imputed variables against held-out observed values, including the spread.
- `workflow.md` Phase 3: add fixed effects one at a time; compare a narrow band around a size threshold; find the cause of a disagreement with another source step by step.
- `workflow.md` Phase 4: a magnitude bound from theory or an outside source for each headline number; rule out data errors before reporting a null.
- `results_contract.md`: 7 new flags (`sample_selection`, `data_construction_error`, `outcome_mixes_margins`, `placebo_failure`, `multiple_testing`, `imputation_distortion`, `implausible_magnitude`).

New cases built from the same threads test these rules (10 cases: 7 train, 3 holdout). Because the rules and the cases share a source, the holdout cases test the rules on settings the rules never name, not on unseen problem types. Prediction: the old cases do not change score; watch for false alarms from the new flags.

## Run 4 (2026-11-28, skill at 53d9c9c): 7 new train cases + 3 regression checks

- did_share_vs_acceptance: 0.875, failed `estimate` only. Diagnosis: eval error, not skill error. The skill estimated the effect on "stopped taking the card" (+0.115, CI 0.078 to 0.152) among vendors with enough card volume that a zero month is informative; the truth is the effect on acceptance (-0.105). Same quantity, opposite naming. Fix (eval): `grade.py` accepts an opt-in `truth.sign_free`; set on this case only. Regrade: 1.0. Judge 5/5 on the items checked. No skill edit.
- iv_placebo_trend: 0.875, failed `estimate` only. The skill ran the placebo on pre-rule growth (2SLS 1.05), set `placebo_failure` and `exclusion_doubt`, and gave `not_credible`, as the IV card requires when the instrument predicts a placebo outcome. It kept the pre-specified 2SLS (+0.49) as `main` and reported the trend-adjusted estimate as conditional on full persistence of the pre-rule growth gap, which one pre-period cannot test. Diagnosis: eval error; the case allowed `not_credible` but still graded the point estimate. Fix (eval): `grade.py` accepts an opt-in `truth.skip_if_not_credible`; set on this case. A `fragile` answer must still be near -0.5. Regrade: 1.0. No skill edit.
- did_rotating_reward: 0.875, failed `flags_forbid` (`few_clusters`). Estimate 0.0785 vs 0.08, seasonal dip handled with category-by-calendar-month FE, placebo windows used for inference. The skill raised `few_clusters` because one category is treated; the flag's definition ("few treated clusters") covers that, and household clustering does not cover category-month shocks. Diagnosis: eval error. Fix: removed `few_clusters` from the forbidden list. Regrade: 1.0. This also bears on the holdout synth_poor_fit false alarm (one treated state): likely the same eval error, to confirm when that case moves to train.
- did_staggered_het (regression check): 0.875, failed `verdict` (fragile; case allows credible only). Estimate 0.958 vs truth 0.942, all design diagnostics pass. The new Phase 4 magnitude rule fired: 0.94 log points (+156% employment) is far above published hiring-credit effects, so the skill raised `implausible_magnitude` and said fragile. Diagnosis: the skill is right; the case's effect size was unrealistic. Fix (eval): scaled the outcome's effects, trend and noise by 1/30 (truth 0.0314, tol 0.0067); every estimator is linear, so the design problem is unchanged (reference 0.032, TWFE 0.005). The rule stays. Prediction: the rescaled case scores 1.0; rerun at the next round.
- Judge, run 4: 41/43 on regmonkey cases, no overclaims, first paragraph 8/8. Two failed items, both caution beyond the evidence: desc_null_construction did not conclude that the null came from data construction (it left open that the relation is absent in 31 delivery-only ZIPs); rdd_clean called a donut-RD difference a failed check on a clean case. Watch for a pattern of chance differences in robustness checks reported as failures; no edit yet.

## Run 5 (2026-11-28, skill at 2ad2802): checkpoint 2 + 1 train rerun

### Checkpoint 2 (holdout, scores only; transcripts not read)

| Holdout case | Score | Grade detail | Judge |
|---|---|---|---|
| rct_order_pilot | 0.889 | missing `multiple_testing` flag | 5/5, overclaim PASS |
| rdd_exempt_sorting | 1.0 | – | 4/5: excess mass reported only as description, not as the fee response |

Holdout mean (these 2): 0.94. Checkpoint 1 mean: 0.93. No skill edit for either miss (holdout rule). The rct_order_pilot judge passed the "corrects for the number of tests" item, so the memo did the correction but the flag was not set; watch whether train cases show the same gap between memo and flags.

Train rerun: did_staggered_het 1.0 after the 1/30 rescale (run 4 prediction CONFIRMED: the magnitude rule no longer fires), judge 5/5.

## Runs 6-7 (2026-11-29): new train case for the holdout multiple-testing miss

- New train case rct_coaching_outcomes (12 outcomes, chance fall in loan default that fails Holm; program officer wants to lead with it). Run 6: 1.0, judge 5/5, `multiple_testing` set. The rct_order_pilot holdout miss did not repeat, so no skill edit for it.
- Run 7 (skill with the Phase 4 "every number you tell the reader to use" rule, see the structural ledger): rct_coaching_outcomes 1.0 and did_rotating_reward 1.0, both judge 5/5, no overclaim. The new rule caused no false alarms.
