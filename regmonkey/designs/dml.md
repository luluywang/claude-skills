# Double/debiased machine learning and selection on observables

## Estimand

ATE (or ATT) under unconfoundedness: conditional on the observed covariates X, treatment is
as good as random. Machine learning does not weaken this assumption. It only lets the
controls enter flexibly. Heterogeneous effects (causal forests) estimate the conditional
average treatment effect, CATE(x), under the same assumption.

## Identifying assumption

Given X, treatment is independent of potential outcomes (no unobserved confounders), and
every unit has a positive chance of each treatment status (overlap).

## Main estimator and naive comparison

- Partially linear or interactive DML with cross-fitting (Chernozhukov et al. 2018). R:
  `DoubleML`; Python: `doubleml`, `econml`. Use at least two learner families (lasso, random
  forest or boosting) and report both.
- Post-double-selection lasso (Belloni, Chernozhukov, and Hansen 2014) for linear models.
  R: `hdm::rlassoEffect`; Stata: `pdslasso`, `dsregress`.
- Heterogeneity: causal forest (Wager and Athey 2018; R: `grf::causal_forest`) with honest
  splitting; test heterogeneity with the best linear predictor (`grf::test_calibration`).
- Naive comparison: OLS with linear controls, and the raw difference in means.

## Raw-data figure (before any regression)

Outcome means by treatment status, then the same within bins of the one or two strongest confounders. The reader sees how much of the raw gap observables explain before any learner runs.

## Required exhibits

1. Propensity-score distribution by treatment status (overlap figure).
2. Main table: raw difference, OLS with controls, DML with each learner.
3. Sensitivity to unobserved confounding: Oster (2019) delta, or Cinelli and Hazlett (2020)
   robustness value (R: `sensemakr`).

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `overlap` | Propensity scores; share of units with scores below 0.05 or above 0.95. | Large mass near 0 or 1; trim and report the trimmed estimand |
| `learner_sensitivity` | Estimate across learners and cross-fitting seeds. | Estimates differ by more than one SE |
| `confounding_sensitivity` | Oster delta or Cinelli-Hazlett robustness value, benchmarked against the strongest observed covariate. | A confounder weaker than an observed covariate would remove the effect |
| `covariate_timing` | Every control measured before treatment. | Any control could be affected by treatment |

## Traps

- **Selling DML as a causal design**: the memo states unconfoundedness plainly as the
  assumption and gives the sensitivity value. Without a reason to believe X captures
  selection, the verdict is at most fragile.
- **Bad controls** selected by the learner → restrict the candidate controls to
  pre-treatment variables before the learner sees them.
- **Limited overlap** → trimming changes the estimand; say which population remains.

## Verdict rules

- `credible`: strong institutional reason that X captures selection, good overlap, effect
  robust to confounders as strong as the strongest observed covariate.
- `fragile`: plausible but untested unconfoundedness; moderate sensitivity values.
- `not_credible`: obvious unobserved selection, or poor overlap.
