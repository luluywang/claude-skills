# Regression discontinuity and regression kink

## Estimand

Sharp RD: the average effect for units at the cutoff. Fuzzy RD: the effect for compliers at
the cutoff (reduced-form jump divided by first-stage jump). Regression kink: the change in
slope of the outcome divided by the change in slope of the policy schedule, at the kink.
All are local. The memo says how far it would generalize, and why.

## Identifying assumption

Units cannot precisely control which side of the cutoff they land on, so everything other
than treatment varies smoothly through the cutoff.

## Main estimator and naive comparison

- Local linear regression with MSE-optimal bandwidth and robust bias-corrected inference
  (Calonico, Cattaneo, and Titiunik 2014). R: `rdrobust::rdrobust(y, x, c)`; Stata:
  `rdrobust`; Python: `rdrobust`. Fuzzy: add `fuzzy = d`. Kink: `deriv = 1`.
- Report the conventional point estimate with the robust CI.
- Do not use global high-order polynomials as main (Gelman and Imbens 2019).
- Naive comparison: difference in means within a wide window, or the global polynomial fit,
  so the reader sees what local estimation changes.

## Raw-data figure (before any regression)

Binned means of the outcome against the running variable, with no fitted lines, plus the histogram of the running variable. The jump at the cutoff and any heaping beside it should be visible before any local polynomial.

## Required exhibits

1. RD plot: binned means with local fits on each side (R: `rdrobust::rdplot`). This is the
   central figure.
2. Density of the running variable around the cutoff (histogram with the density test).
3. Main table: estimate, robust CI, bandwidth, effective N on each side; fuzzy RD adds the
   first-stage jump.
4. Bandwidth sensitivity figure: estimate and CI from half to double the optimal bandwidth.

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `density_test` | Cattaneo, Jansson, and Ma (2020). R: `rddensity::rddensity(x, c)` then `summary()`; Stata: `rddensity`. Also look at the histogram for heaping at round numbers. | p < 0.05, or visible excess mass just on the favorable side |
| `covariate_balance` | `rdrobust` with each predetermined covariate as the outcome. | Any predetermined covariate jumps (correct for multiple tests; also report a joint test) |
| `bandwidth_sensitivity` | Estimate at 0.5, 0.75, 1, 1.5, 2 × optimal bandwidth; also local quadratic. | Sign changes, or estimates outside each other's CIs |
| `donut` | Drop observations within a small distance of the cutoff and re-estimate. Required when the density test fails or heaping exists. | Estimate moves by more than one SE |
| `placebo_cutoffs` | Same estimator at false cutoffs on each side (within the same side's data). | Jumps at false cutoffs as large as the real one |
| `rd_plot` | The figure exists and was inspected; note whether the jump is visible. | — |
| `other_policies_at_cutoff` | List any other program using the same cutoff (from the setting). | Another treatment changes at the same cutoff |

## Traps

- **Manipulation**: units just below the cutoff push themselves above it (retaking a test,
  under-reporting income). Signs: excess mass right above the cutoff, a gap right below,
  covariate jumps. Flag `running_variable_manipulation`. The plain RD estimate compares
  manipulators with non-manipulators and is biased. Make the donut estimate the main
  estimate and state the donut width and why. Report bounds (Gerard, Rokkanen, and Rothe
  2020: R `rdbounds`) when feasible.
- **Covariates jump** → flag `covariate_imbalance_at_cutoff`.
- **Discrete running variable** (age in years, integer test scores) → few mass points; use
  `rdrobust` with `masspoints` handling and cluster or use honest inference (Kolesár and
  Rothe 2018, R `RDHonest`).
- **Compound treatment** at the cutoff → the estimate is the effect of the bundle; say so.
- **No false alarms**: a smooth density and balanced covariates are reported as passing,
  and the verdict is credible. A manipulation flag needs a density test or visible sorting
  behind it.

## Verdict rules

- `credible`: density test passes, covariates balanced, estimate stable across bandwidths,
  no other policy at the cutoff.
- `fragile`: manipulation or imbalance detected, but the donut estimate or bounds give an
  informative answer; or bandwidth sensitivity is notable.
- `not_credible`: strong sorting with no defensible donut or bounds, or another policy at
  the same cutoff that cannot be separated.
