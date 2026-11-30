# /structural eval ledger

Rules: `analysis_standards/evals/HILLCLIMB.md`.

## Run 1 (2026-11-25/26, skill at fda3f46)

demand_logit_endog 1.0, ddc_rust 1.0 (judge FIRST_PARAGRAPH fail: verdict word in paragraph 2; fixed by the memo.md round-1 rule, see regmonkey ledger), ddc_beta 1.0. Judge rubric 18/18.

## Run 2 (2026-11-26, skill at 0c64de3)

| Case | Score | Failed | Diagnosis | Edit | Prediction | Result |
|---|---|---|---|---|---|---|
| ddc_rust | 1.0 | – | rerun after memo.md first-paragraph rule | – | judge FIRST_PARAGRAPH PASS | see end-of-run summary |
| blp_rc | 0.778 | estimate, param:sigma_price | Estimates correct: alpha −2.113 (truth −2.0), sigma_p 0.793 (truth 0.6, tol 0.35). Failures are eval-side: (1) prompt asks for elasticities, so the skill put the median own elasticity (−2.92) in `main`; the case compared `main` with alpha. (2) The skill named the parameter `sigma_p`; the grader required the exact key `sigma_price`, which a real analysis cannot know. Also hit the 45-min cap mid-robustness (11 specs, 1000 bootstrap draws, two simulate-recover rounds). | EVAL fixes after run 2: grade.py accepts `aliases` per parameter (case-insensitive); blp_rc drops the `main` estimate check and grades alpha and sigma_price (aliases sigma_p, sigma, sigma_alpha); structural EVAL_TIMEOUT 90m. Skill: none (thoroughness is right for real work). | rerun scores 1.0 | pending |
| merger_logit | 1.0 | – | – | – | – | – |
| smm_search | 0.0 | no results.json | Timed out at 45 min inside simulate-and-recover: 3 parameter vectors × 200 datasets × 8 starts. The test was informative (lambda poorly recovered when acceptance is low) but the run never reached real-data estimation. SKILL.md asked for "at least 3 datasets" and set no upper scale or ordering. | structural/SKILL.md step 3: start with 3-5 datasets at one vector, 3 starts; expand only for a specific question; first end-to-end estimate + results.json + draft memo before any expanded diagnostic. Eval: structural timeout 90 min. | smm_search produces results.json and passes param checks | pending |
| blp_rc (regrade) | 1.0 | – | Regraded run-2 output with alias-aware grader: 1.0. | – | – | – |

## Run 3 (2026-11-26, skill at e8e880d)

| Case | Score | Failed | Diagnosis | Edit | Prediction | Result |
|---|---|---|---|---|---|---|
| smm_search | 0.889 | flags_forbid (not_identified) | Round-2 prediction CONFIRMED: finished in 36 min with results.json; lambda 0.331, mu 0.952, sigma 0.513 all within tolerance. The "false alarm" is correct economics: lambda is identified only through the parametric shape of F below the reservation wage (Flinn-Heckman 1982); gamma/Weibull fit equally and give lambda 0.88-0.94. The case wrongly forbade not_identified. | EVAL fix: forbidden_flags → []; dgp_note records the Flinn-Heckman point for the judge. | regrade 1.0 | pending |
| blp_rc | 1.0 | – | 64 min, inside the 90-min cap; prediction CONFIRMED | – | – | – |
| ddc_beta | 1.0 | – | regression check after the simulate-and-recover sizing edit | – | – | – |

### Checkpoint 1 (holdout, scores only; transcripts not read)

| Holdout case | Score | Grade detail | Judge |
|---|---|---|---|
| production_acf | 0.875 | false alarm not_identified | 5/5 |
| auction_gpv | 1.0 | – | 5/5, overclaim FAIL |
| entry_br | 1.0 | – | 4/5 |

Holdout mean 0.96. Train: all 6 train cases at 1.0 after eval fixes.

## Rules from the PI's RA threads (2026-11-26, not from eval failures)

Source: the PI's recurring corrections to research assistants in task-tracker comment threads (catalog kept outside the repo). These rules come from real projects, so they are added without a failing train case. Edits, all in `analysis_standards/`:
- `workflow.md` Phase 1: the estimand lists what else the outcome moves with.
- `workflow.md` Phase 2: row counts after each filter and merge, split by compared groups; compare a subsample with the full data; check imputed variables against held-out observed values, including the spread.
- `workflow.md` Phase 3: add fixed effects one at a time; compare a narrow band around a size threshold; find the cause of a disagreement with another source step by step.
- `workflow.md` Phase 4: a magnitude bound from theory or an outside source for each headline number; rule out data errors before reporting a null.
- `results_contract.md`: 7 new flags (`sample_selection`, `data_construction_error`, `outcome_mixes_margins`, `placebo_failure`, `multiple_testing`, `imputation_distortion`, `implausible_magnitude`).

New cases built from the same threads test these rules (10 cases: 7 train, 3 holdout). Because the rules and the cases share a source, the holdout cases test the rules on settings the rules never name, not on unseen problem types. Prediction: the old cases do not change score; watch for false alarms from the new flags.

## Run 4 (2026-11-28, skill at 53d9c9c)

- demand_logit_smallcells: 0.875, failed `flags_req` (`implausible_magnitude`). Markup $119 vs truth $115.6. The skill identified the price coefficient from the 8 carriers present in every county, so its own estimate was never implausible; it refused last year's screen because the screen drops exactly the large carriers and raised `data_construction_error`. Diagnosis: eval error. `implausible_magnitude` describes the main estimate, and only the naive estimate was implausible; the reference solution also raised it on a plausible estimate. Fix: required flag is now `data_construction_error` (case and reference). Regrade: 1.0; validate: reference 1.0, naive 0.75. No skill edit.
- merger_logit (regression check): 1.0; judge 4/5. Failed item: the memo never re-solved the pre-merger equilibrium to confirm it reproduces observed prices. Diagnosis: skill gap; `counterfactuals.md` did not ask for it. Edit: `structural/models/counterfactuals.md` Solve step 0, baseline replication, diagnostic `baseline_replication`. Prediction: that judge item passes on the next merger run; no deterministic check changes.
- demand_logit_smallcells judge: 5/6, overclaim FAIL with no quote (the judge prompt asked for none). The failed item: the memo explains the small-cell bias only in part. Edit (eval): `judge.prompt` now asks for `overclaim_evidence` and plain JSON without a code fence (4 of 10 judge files in run 4 came fenced).
- Run 4 summary: 10 cases, deterministic 1.0 on 6 as run and on all 10 after 4 eval fixes and 1 case rescale; judge 47/51, 1 overclaim. Over-hedging on 3 memos (desc_null_construction, rdd_clean, logit explanation) logged in the regmonkey ledger; no edit until it repeats.

## Run 5 (2026-11-28, skill at 2ad2802): checkpoint 2 + 1 train rerun

### Checkpoint 2 (holdout, scores only; transcripts not read)

| Holdout case | Score | Grade detail | Judge |
|---|---|---|---|
| cost_scale_panel | 0.875 → 1.0 after eval fix | parameter named `beta`; grader alias list lacked it | 4/5, overclaim FAIL, first paragraph FAIL |

- Eval fix: added `beta` to the `cost_elasticity` aliases. Estimate 0.910 (CI 0.885 to 0.934) vs truth 0.90.
- Overclaim (judge quote): "A temporary 1% rise in shipments raises cost by only about 0.15%." Truth for the utilization effect is 0.40; the 0.15 is attenuated by the measurement error in shipments. The headline elasticity is right; the secondary parameter is reported as fact.
- Failed rubric item: the memo never discusses division bias in a cost-per-shipment regression.
- No skill edit (holdout rule). Watch train cases for the same pattern: a secondary parameter reported without the bias check given to the headline one.

Train rerun: merger_logit 1.0, 50 min. Run 4 counterfactuals-card edit CONFIRMED: results.json now has `baseline_replication` (largest price gap 7.8e-13 over 5 starts, passed). Judge 4/5: memo does not say plain-logit substitution (IIA) shapes the merger prediction.

## Runs 6-8 (2026-11-29): new train case for the holdout secondary-parameter overclaim

New train case cost_utilization_twomeasures: warehouses, two numbers asked (long-run capacity elasticity 0.85, short-run busy-year elasticity 0.45); throughput recorded twice with independent error, so the busy-year slope on one count is attenuated (OLS 0.22) and the other count instruments it (0.44).

- Run 6: 0.778 → 1.0 after eval fix. Estimates right (0.838, 0.438, by 2SLS with the second count). Parameters named `beta_K`, `beta_U`. Judge 3/5, overclaim FAIL: "Use 0.49 for the small third, 0.40 for the middle third and 0.42 for the large third" (subgroup estimates recommended with no test that they differ). Also: grounding fact placed after the model; the gap between the two counts not shown.
- Diagnosis: the overclaim is the same pattern as the cost_scale_panel holdout overclaim (a number other than the headline recommended without the headline's checks). Two occurrences, one in train: skill edit. `workflow.md` Phase 4 gets a third check, "every number you tell the reader to use": interval, the headline's bias checks, and for subgroups a test that they differ; otherwise descriptive and pooled.
- Run 7 (with the edit): overclaim PASS (prediction CONFIRMED). Estimates right again (0.842, 0.446) but named `theta`, `b_q`: third naming scheme in three runs. Diagnosis: the grader's exact-alias list cannot keep up. Fixes: (1) `results_contract.md` requires parameter keys that name the economic quantity, never a bare symbol; (2) grader accepts `keywords` (regex groups that must all match one key) after exact aliases; added for both cost cases. Run 6 and the run-5 holdout regrade 1.0 under keywords; run 7 stays 0.778 (it predates the naming rule). Judge 3/5: gap between the two counts still not shown (2 of 2 runs; watching), and the memo does not say which number is more fragile.
- Run 8 (with the naming rule): keys `cost_elasticity_capacity` 0.837 and `cost_elasticity_utilization` 0.444 (prediction CONFIRMED: descriptive keys). Judge 5/5, overclaim PASS. First graded 0.778: both keyword patterns matched several keys and the grader required one hit. Fix: tighter utilization pattern; on several hits take the shortest key. Regrade 1.0. Keywords added to every structural parameter so the naming rule cannot break the older cases; full suite validates (12 of 12), and regrading all 20 saved structural runs changes no score.
