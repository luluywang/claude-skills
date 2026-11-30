# results.json format

Each analysis writes `analysis/<slug>/results.json`. It is the single source the memo cites,
and the file the evals grade. A script writes it (never type it by hand), and every
script rerun rewrites it. Write scalars as scalars: in R use
`jsonlite::write_json(x, path, auto_unbox = TRUE, digits = NA)` and convert 1x1 matrices with
`as.numeric()`; in Python convert numpy types with `float()`.

```json
{
  "design": "did",
  "estimand": "ATT on log earnings, averaged over treated unit-years after adoption",
  "main": {
    "estimate": 0.042,
    "se": 0.011,
    "ci_low": 0.020,
    "ci_high": 0.064,
    "ci_method": "analytic",
    "n": 48210,
    "method": "Callaway-Sant'Anna, never-treated controls, simple aggregation"
  },
  "naive": {
    "estimate": -0.013,
    "se": 0.009,
    "method": "TWFE with unit and year fixed effects"
  },
  "parameters": {},
  "diagnostics": {
    "pretrend_joint_test": {"value": 0.41, "status": "passed", "note": "p-value, 4 leads"},
    "bacon_decomposition": {"value": 0.38, "status": "failed",
                            "note": "38% of TWFE weight on later-vs-earlier comparisons"}
  },
  "flags": ["twfe_heterogeneity_bias"],
  "verdict": "credible",
  "verdict_reason": "Pre-trends flat and robust estimator stable across control groups."
}
```

## Fields

- `design`: one of the design names below.
- `main`: the headline estimate. `ci_method` is `analytic`, `bootstrap`, `anderson_rubin`,
  `honest_did`, `lee_bounds`, `permutation`, or `profile_likelihood`. If the honest
  confidence set is unbounded, set `ci_low`/`ci_high` to `null` and say so in the note.
- `naive`: the comparison estimate the design card names. Omit only when the card names none.
- `parameters`: structural work only. One entry per parameter:
  `{"estimate": ..., "se": ..., "identified_by": "which variation in the data pins it down"}`.
  Each key names the economic quantity in snake_case, for example
  `cost_elasticity_capacity`, `price_coefficient`, `discount_factor`. Never a bare symbol
  such as `theta`, `beta_K` or `b_q`: a reader of results.json must know what the number is
  without the code.
- `diagnostics`: `raw_data_plot` (every analysis; `value` is the figure path, `note` is what
  it predicts), plus one entry per required diagnostic in the design card.
  - For `raw_data_plot`, `passed` means the figure exists and the sign it predicts matches
    the main estimate. `failed` means the raw data show no variation, or the opposite sign.
  - For a comparison diagnostic (`twfe_vs_robust`, `ols_vs_iv`), `failed` means the two
    estimates differ by more than the card's threshold. It does not mean the check was
    skipped. A skipped check does not exist: every required key gets a status. `status` is
  `passed`, `failed`, or `not_applicable` (with the reason in `note`).
- `flags`: problems found, from the fixed list below. An empty list means no problem found.
  Never add a flag "to be safe": a false alarm is an error too.
- `verdict`: `credible`, `fragile`, or `not_credible`:
  - `credible`: the identifying assumption survives every required diagnostic, and the
    estimate is stable across the pre-specified robustness specifications.
  - `fragile`: a diagnostic failed or is borderline, but a defensible estimate exists with a
    stated extra assumption or a wider interval (bounds, honest CI, donut RD, AR set).
  - `not_credible`: the design does not identify the estimand in these data. The memo says
    what would be needed instead.

## Design names

Reduced form: `rct`, `did`, `event_study`, `iv`, `shift_share`, `rdd`, `rkd`, `synth`,
`sdid`, `bunching`, `dml`, `descriptive`.

Structural: `demand_logit`, `demand_blp`, `ddc`, `production`, `smm`, `auction`, `entry`.

## Flags

| Flag | Meaning |
|------|---------|
| `twfe_heterogeneity_bias` | Staggered timing with heterogeneous effects: TWFE puts weight on forbidden comparisons and differs from the robust estimator. |
| `pretrend_violation` | Pre-period coefficients or a joint pre-test show treated and control groups diverging before treatment. |
| `anticipation` | Effects start before the official treatment date. |
| `weak_instrument` | Effective F (Montiel Olea-Pflueger) or Kleibergen-Paap F below the critical value; Wald CI unreliable. |
| `exclusion_doubt` | A specific channel from the instrument to the outcome that bypasses the treatment. |
| `running_variable_manipulation` | Density discontinuity at the cutoff, or heaping that sorts units across it. |
| `covariate_imbalance_at_cutoff` | Predetermined covariates jump at the cutoff. |
| `differential_attrition` | Attrition or missing outcomes differ by treatment arm. |
| `randomization_imbalance` | Baseline covariates differ across arms beyond chance (joint test). |
| `spillovers` | Treatment reaches control units. |
| `poor_pre_fit` | Synthetic control does not track the treated unit before treatment. |
| `few_clusters` | Fewer than about 40 clusters, or few treated clusters; analytic cluster SEs unreliable. |
| `price_endogeneity` | Price (or another choice variable) correlated with the structural error; OLS-type estimates biased. |
| `weak_identification` | A parameter's objective or likelihood is nearly flat in some direction; the estimate is imprecise or depends on the start value. |
| `not_identified` | The data cannot separate a parameter from another, even with infinite data. |
| `non_convergence` | The optimizer did not reach a point with a small gradient and a positive-definite Hessian. |
| `poor_fit` | The model misses targeted or key untargeted moments. |
| `multiple_equilibria` | The counterfactual solver finds more than one equilibrium. |
| `sample_selection` | A filter, merge, or subsample changes who is in the analysis sample enough to move the estimate (for example, records with missing metadata dropped unevenly across groups, or a reporting subsample that differs from the full data). |
| `data_construction_error` | A coding or construction step produces wrong values: duplicated or double-counted units, missing values created by a merge, a wrong denominator, a threshold that misclassifies units. |
| `outcome_mixes_margins` | The outcome moves with a margin other than the estimand (for example, a share that moves with both demand and availability), and the design does not separate them. |
| `placebo_failure` | A placebo outcome, period, or group shows an effect where there should be none. |
| `multiple_testing` | A finding is one of many comparisons, and it does not survive a correction for the number of tests. |
| `imputation_distortion` | An imputed or predicted variable misstates a moment the analysis uses (usually it shrinks the spread). |
| `implausible_magnitude` | The estimate lies far outside a bound from theory or an outside benchmark. |
