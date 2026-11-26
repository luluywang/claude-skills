# Difference-in-differences and event studies

Covers: two-group two-period DiD, staggered adoption, event studies, continuous or
multi-valued treatment intensity (note at the end).

## Estimand

ATT: the average effect on treated units in treated periods, relative to what they would
have experienced untreated. Not the ATE. With staggered timing, state the aggregation:
simple (average over treated unit-periods), by cohort, or by event time.

## Identifying assumption

Absent treatment, treated and comparison units' outcomes would have moved in parallel, and
units did not change behavior before treatment started (no anticipation).

## Main estimator and naive comparison

- **Timing is common** (one adoption date): TWFE with unit and time fixed effects is fine.
- **Timing is staggered**: use a heterogeneity-robust estimator as main, TWFE as the naive
  comparison.
  - Callaway and Sant'Anna (2021). R: `did::att_gt(yname, tname, idname, gname, data,
    control_group = "nevertreated")`, then `did::aggte(type = "simple" | "dynamic" |
    "group")`. Stata: `csdid`. Python: `csdid` / `differences`.
  - Sun and Abraham (2021) event study. R: `fixest::feols(y ~ sunab(cohort, period) | id + t)`.
    Stata: `eventstudyinteract`.
  - Borusyak, Jaravel, and Spiess (2024) imputation. R: `didimputation`. Stata: `did_imputation`.
  - de Chaisemartin and D'Haultfoeuille when treatment switches on and off. R/Stata: `did_multiplegt_dyn`.
- Report the TWFE coefficient as `naive`. If they differ, show why with the Goodman-Bacon
  decomposition (R: `bacondecomp::bacon()`; Stata: `bacondecomp`): how much weight goes to
  comparisons that use already-treated units as controls.

## Raw-data figure (before any regression)

Mean outcome by period for treated and comparison groups (staggered timing: by adoption cohort, with each cohort's adoption date marked), in levels, no controls. The gap's change at adoption is the estimate the reader should expect.

## Required exhibits

1. Event-study figure from the robust estimator: at least 3-4 leads and the post-period
   lags, base period t = -1, 95% CIs. Overlay TWFE leads/lags when timing is staggered.
2. Main table: robust ATT, TWFE, with and without covariates, not-yet-treated vs.
   never-treated controls.
3. Treatment timing table (cohort sizes by adoption date) from the data audit.

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `pretrend_joint_test` | Joint Wald test that all leads are zero (robust estimator). Also look at the lead path, not just the p-value: pre-tests have low power. | p < 0.05, or a clear monotone lead trend even with p > 0.05 |
| `event_study_plot` | The figure exists and was inspected. Note the lead pattern in words. | — (status passed once produced) |
| `twfe_vs_robust` | Staggered timing only: difference between TWFE and robust estimate, and the Bacon weight on later-vs-earlier comparisons. | Estimates differ by more than one robust SE, or opposite signs |
| `honest_did` | Rambachan and Roth (2023) sensitivity: R `HonestDiD::createSensitivityResults_relativeMagnitudes()` (Mbar) or `createSensitivityResults()` (smoothness M). Report the breakdown value (the largest violation under which the CI still excludes zero) for the first post-period effect and for the main estimate. This is a sensitivity report, not a pass/fail test: there is no accepted threshold, and with many noisy leads the largest pre-period deviation is mostly noise, so the breakdown value is low even when trends are parallel. Its status is `passed` when reported. It becomes decisive only when `pretrend_joint_test` fails or the leads show a visible trend: then the honest CI is the main interval. | — (report; decisive only with failed pre-trend evidence) |
| `control_group_choice` | Robust estimate with never-treated vs. not-yet-treated controls. | Estimates differ by more than one SE |
| `anticipation_check` | Leads just before adoption (t = -1, -2 with base t = -3 or earlier). Required when the policy was announced before it took effect. | Significant leads right before adoption |

Also required when relevant: composition checks (does the panel stay balanced around
adoption?) and few-cluster inference (wild cluster bootstrap) when treated clusters are few.

## Traps

- **Staggered timing with effects that grow over time** → TWFE uses already-treated units as
  controls and can get the sign wrong. Flag `twfe_heterogeneity_bias` when
  `twfe_vs_robust` fails. Main estimate is the robust one.
- **Diverging pre-trends** → flag `pretrend_violation`. Do not "fix" with unit-specific
  linear trends as the main specification (they absorb dynamic effects). Report HonestDiD
  bounds under a smoothness restriction (`Mvec` from 0 up) and make the honest CI the main
  interval with `ci_method: honest_did`.
- **Anticipation** → flag `anticipation`; move the base period earlier than the announcement.
- **Control group affected** (spillovers to neighbors) → flag `spillovers`; drop neighboring
  controls as a robustness check.
- **Treated units chosen because of a shock** (Ashenfelter dip) → a dip in the leads; say so.
- **Treatment intensity** (continuous dose): parallel trends in levels is not enough to
  compare doses (Callaway, Goodman-Bacon, and Sant'Anna 2024). State the stronger assumption
  or bin to treated vs. not.

## Verdict rules

- `credible`: leads flat (joint test passes and no visible trend), robust estimator stable
  across control groups. The HonestDiD breakdown value is reported in the memo but does not lower the verdict when leads are flat. `twfe_heterogeneity_bias`
  alone does not lower the verdict when the robust estimator is used as main.
- `fragile`: pre-trend test fails but the honest CI under a stated smoothness bound gives an
  informative interval; or estimates depend on the control group.
- `not_credible`: pre-trends of the size of the effect, and the honest CI under any
  reasonable bound includes zero and effects of either sign.
