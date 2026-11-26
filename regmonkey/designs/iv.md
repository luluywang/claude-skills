# Instrumental variables, shift-share, and judge designs

## Estimand

With heterogeneous effects and monotonicity: the LATE for compliers, the units whose
treatment the instrument moves. Describe the compliers (Abadie kappa weights, or complier
means of covariates) so the reader knows whose effect this is. It is not the ATE, and it
differs from OLS for reasons beyond bias.

## Identifying assumption

The instrument is as good as randomly assigned (independence), it affects the outcome only
through the treatment (exclusion), it moves the treatment (relevance), and it moves
everyone's treatment in the same direction (monotonicity).

## Main estimator and naive comparison

- 2SLS. R: `fixest::feols(y ~ controls | fe | d ~ z, cluster = ~c)` or `ivreg::ivreg`.
  Stata: `ivreghdfe` / `ivreg2`. Python: `linearmodels.iv.IV2SLS`.
- Naive: OLS of y on d with the same controls. Explain the gap: selection, measurement
  error (attenuation), or LATE ≠ ATE.
- Always show the first stage and the reduced form. The reduced form is the
  intention-to-treat effect of the instrument and has no weak-instrument problem.

## Raw-data figure (before any regression)

Binned means of the treatment and of the outcome against the instrument (or by instrument value for a discrete instrument), side by side. The ratio of the two jumps or slopes is the Wald estimate the reader should expect.

## Required exhibits

1. First stage and reduced form (figures for binned or discrete instruments).
2. Main table: OLS, first stage, reduced form, 2SLS, with the effective F.
3. Complier characteristics table when the estimand is a LATE.

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `first_stage_f_effective` | Montiel Olea and Pflueger (2013) effective F (Stata: `weakivtest`; R: compute from the cluster-robust first stage, `ivmodel`/`fixest` `fitstat(~ivwald)` as a fallback). Report Kleibergen-Paap F with multiple instruments. | Effective F below the 10% worst-case bias critical value (about 23 for one instrument); F < 10 is clearly weak |
| `anderson_rubin_ci` | Anderson-Rubin CI, valid at any instrument strength. R: `ivmodel::AR.test()` / `ivmodel()`; Stata: `weakiv`, `rivtest`. With one instrument also the tF adjustment (Lee, McCrary, Moreira, and Porter 2022). | — (always report; it becomes the main CI when F is weak) |
| `ols_vs_iv` | Both estimates side by side; the direction of the gap matches a stated story. | IV far from OLS with no story, or IV implausibly large |
| `reduced_form` | Reduced-form coefficient and CI. | Reduced form indistinguishable from zero while 2SLS claims an effect |
| `exclusion_checks` | Placebo outcomes the instrument should not move; instrument vs. predetermined covariates (balance). | Instrument predicts predetermined covariates or placebo outcomes |
| `monotonicity_check` | Judge designs: first stage positive within subgroups (Frandsen, Leslie, and McIntyre 2023 test). | Sign flips across subgroups |

## Variants

- **Shift-share (Bartik)**: state which part is assumed exogenous. Shares exogenous
  (Goldsmith-Pinkham, Sorkin, and Swift 2020): report Rotemberg weights and test the top-weight
  industries' shares for pre-trends. Shocks exogenous (Borusyak, Hull, and Jaravel 2022):
  run the shock-level regression (`ssaggregate` in Stata/R), report the effective number of
  shocks, and use exposure-robust SEs (Adão, Kolesár, and Morales 2019). Leave-one-out
  estimates dropping each large shock.
- **Judge / examiner leniency**: leave-one-out leniency, random assignment within court-time
  cells (test it), monotonicity check.
- **Lottery with imperfect take-up**: see `rct.md`; the IV is the TOT for compliers.

## Traps

- **Weak instrument** → 2SLS is biased toward OLS and the Wald CI undercovers. Flag
  `weak_instrument`; the main CI becomes the AR set (`ci_method: anderson_rubin`); say if it
  is unbounded. Never present the Wald CI as the main interval with a weak instrument.
- **Exclusion fails** (distance to college also affects wages through local labor markets)
  → flag `exclusion_doubt` with the specific channel. Plausibly exogenous bounds (Conley,
  Hansen, and Rossi 2012) show how much direct effect the result can take.
- **Many instruments** → bias toward OLS; use LIML or JIVE and compare.
- **Controls that are outcomes of the instrument** → bad controls; drop them.
- **IV estimate many times OLS** → check weak first stage, a small complier group, or an
  exclusion violation before telling a LATE story.

## Verdict rules

- `credible`: effective F above the critical value, exclusion argued with a specific
  economic reason plus passing placebo/balance checks, reduced form clearly non-zero.
- `fragile`: weak or borderline F with an informative AR interval; or one exclusion
  channel that bounds analysis can absorb.
- `not_credible`: AR set unbounded or covers all economically relevant values; the
  instrument predicts predetermined covariates; or a clear exclusion violation.
