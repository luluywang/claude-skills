# Synthetic control and synthetic difference-in-differences

## Estimand

The effect on the treated unit(s) in the post-period: the gap between the actual path and
the counterfactual path built from untreated donor units.

## Identifying assumption

A weighted combination of donors that tracks the treated unit before treatment would have
kept tracking it afterwards without treatment, and donors were not affected by the
treatment.

## Main estimator and naive comparison

- **One treated unit, long pre-period**: synthetic control (Abadie, Diamond, and Hainmueller
  2010). R: `tidysynth` or `Synth`; Stata: `synth`, `synth_runner`. With imperfect pre-fit,
  augmented SC (Ben-Michael, Feller, and Rothstein 2021; R: `augsynth`).
- **Several treated units or adoption dates**: synthetic DiD (Arkhangelsky et al. 2021; R:
  `synthdid`; Stata: `sdid`), which reweights both units and pre-periods.
- Naive comparison: plain DiD of the treated unit against the equally weighted donor pool.
  Report SC, DiD, and SDID side by side when using SDID.

## Raw-data figure (before any regression)

The treated unit's raw outcome path against every donor's path (thin gray lines) and the donor average. Whether the treated unit lies inside the donors' range before treatment decides whether a synthetic control can match it.

## Required exhibits

1. Treated vs. synthetic path, with the treatment date marked. The pre-period fit is the
   evidence for the design.
2. Gap plot with placebo gaps for every donor (in-space placebos).
3. Donor weights table (and time weights for SDID).
4. Predictor balance table: treated, synthetic, donor average.

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `pre_fit_rmspe` | Pre-period RMSPE, relative to the outcome's scale and to the donors' own pre-RMSPE. | Pre-RMSPE large relative to the post-period effect, or the treated unit lies outside the donors' convex hull (synthetic cannot match its level) |
| `placebo_inference` | In-space placebos: rank of the treated unit's post/pre RMSPE ratio among all units; p = rank / (donors + 1). SDID: placebo or jackknife SE. | Treated unit not in the extreme of the placebo distribution |
| `in_time_placebo` | Pretend treatment started earlier; there should be no gap in the false post-period. | Gap appears before the real treatment |
| `leave_one_out` | Drop each donor with positive weight in turn. | Estimate depends on one donor |
| `donor_pool_justification` | Written reason for each exclusion from the donor pool (spillovers, own shocks). | Donors that were plausibly affected remain |

## Traps

- **Poor pre-fit** → flag `poor_pre_fit`; use augmented SC or SDID and say the counterfactual
  relies on extrapolation.
- **Donors affected by the policy** (neighbors, competitors) → flag `spillovers`; drop them.
- **Overfitting with many pre-period lags as predictors** → do not use every lag of the
  outcome as a separate predictor together with covariates; report sensitivity.
- **Asymptotic SEs with one treated unit** → not valid; use placebo inference.

## Verdict rules

- `credible`: tight pre-fit, placebo p-value small, stable to leave-one-out and in-time
  placebos.
- `fragile`: moderate pre-fit or one influential donor; SDID and SC disagree in size but not
  sign.
- `not_credible`: poor pre-fit with no augmentation that fixes it, or the treated unit is
  unremarkable in the placebo distribution.
