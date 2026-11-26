# Bunching at kinks and notches

## Estimand

The excess mass at a threshold relative to a counterfactual smooth density, converted to a
behavioral elasticity under an optimization model (Saez 2010 for kinks; Kleven and Waseem
2013 for notches). The elasticity is structural: the memo names the model that maps mass to
elasticity.

## Identifying assumption

Without the kink or notch, the density of the choice variable would be smooth through the
threshold, and agents bunch because of the incentive (not because of reporting, round
numbers, or other rules at the same point).

## Main estimator and naive comparison

- Fit a flexible polynomial to the binned density excluding a window around the threshold;
  excess mass b = (observed − counterfactual in the window) / counterfactual density at the
  threshold. For notches, the upper end of the excluded window is pinned where missing mass
  above equals excess mass below. R: `bunching`; Stata: `bunchbounds`, `bunching`.
- Bootstrap SEs by resampling residuals of the binned fit. With large samples these are tiny
  and the polynomial order, window, and elasticity formula matter more: the reported
  interval spans the pre-specified specifications (see phase 3 of `workflow.md`).
- Elasticity: kink e = b / (z* · log((1 − t0)/(1 − t1))). Notches: from the dominated range.
- Naive comparison: the raw count in the threshold bin vs. its neighbors.
- Partial identification without parametric counterfactual: Bertanha, McCallum, and Seegert
  (2023) bounds.

## Raw-data figure (before any regression)

The raw histogram of the choice variable around the threshold, at a fine bin width, before any counterfactual fit. Also the same histogram for a placebo year or group without the incentive.

## Required exhibits

1. Binned density with the counterfactual fit and the excluded window. The central figure.
2. Table of b and the elasticity across polynomial orders, bin widths, and window widths.

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `polynomial_order_sensitivity` | b across polynomial orders 3-9. | Estimates move by more than their SE |
| `window_sensitivity` | b across excluded-window choices; notches: report the convergence of missing and excess mass. | Window choice drives the estimate |
| `round_number_heaping` | Density at round numbers away from the threshold (include round-number dummies in the fit). | Heaping at the threshold is of the same size as at other round numbers |
| `placebo_period` | Same threshold in a year or population without the kink or notch. | Bunching also appears there |
| `frictions` | Notches: share of agents in the dominated region; it measures optimization frictions. | — (report; elasticity is a lower bound with frictions) |

## Traps

- **Round-number heaping** confused with bunching → add round-number dummies; placebo years.
- **Reporting vs. real response** (evasion, retiming) → say which the data measure.
- **Frictions** make the elasticity a lower bound; say so in the Answer paragraph.

## Verdict rules

- `credible`: sharp bunching, stable across choices, no bunching in placebo settings.
- `fragile`: sensitive to polynomial or window choice; heaping partly explains the mass.
- `not_credible`: bunching also present without the incentive.
