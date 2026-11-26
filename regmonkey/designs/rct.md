# Randomized controlled trials

## Estimand

ITT: the effect of being assigned to treatment, for the experimental population. With
imperfect take-up, also the TOT/LATE for compliers, using assignment as the instrument
(see `iv.md` for the IV mechanics). Say which one answers the user's question.

## Identifying assumption

Random assignment makes the arms comparable in expectation, and nothing other than
assignment differs between arms after randomization (no differential attrition, no
spillovers, no differential measurement).

## Main estimator and naive comparison

- ITT: regression of the outcome on assignment with randomization-strata fixed effects and,
  optionally, pre-specified baseline covariates (including the baseline outcome, ANCOVA).
  Cluster at the level of randomization. R: `fixest::feols(y ~ treat + y0 | strata,
  cluster = ~unit_of_randomization)`. Stata: `reghdfe`. Python: `pyfixest`, `statsmodels`.
- With few clusters, randomization inference (R: `ri2`; Stata: `ritest`).
- Naive comparison: the difference in means with no strata or covariates (should be close;
  a large gap signals imbalance or a small sample).
- Multiple outcomes: name the primary outcome from the pre-analysis plan; others get
  sharpened q-values or an index.

## Raw-data figure (before any regression)

Outcome means (or the outcome distribution) by arm, with the share with an observed outcome by arm printed on the figure. Attrition differences show here first.

## Required exhibits

1. Balance table: baseline covariates by arm, with the joint test.
2. Attrition table: share with outcome observed, by arm, and attrition regressed on
   treatment interacted with baseline covariates.
3. Main table: ITT (and TOT if take-up is imperfect), with and without covariates.
4. Take-up / compliance table.

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `balance_joint_test` | Regress assignment on all baseline covariates (with strata FE), F-test; or omnibus randomization test. | p < 0.05 (by design, 5% of good trials fail; read the covariates involved) |
| `attrition_by_arm` | Difference in outcome-observed rates by arm; also whether the composition of attriters differs (treat × baseline covariates). | Rates differ significantly, or composition of attriters differs |
| `lee_bounds` | Lee (2009) bounds: trim the arm with less attrition. R: `leebounds` package or a direct implementation of the trimming; Stata: `leebounds`. Required when attrition differs. | — (report; becomes the main interval under differential attrition) |
| `compliance` | Take-up by arm; one-sided or two-sided non-compliance. | — (report; switches main estimand to ITT + LATE) |
| `spillover_check` | When units interact (villages, classrooms): outcomes of control units by exposure to treated units, if the design allows. | Controls near treated units move |
| `pap_deviations` | Compare analysis with the pre-analysis plan if one exists. | Main outcome or specification differs without a stated reason |

## Traps

- **Differential attrition**: treatment changes who is observed. Complete-case comparison is
  biased. Flag `differential_attrition`. Make Lee bounds the main interval (`ci_method:
  lee_bounds`, with `ci_low`/`ci_high` the bounds); report the complete-case ITT as `naive`.
  With baseline predictors of attrition, tighter bounds condition on them. Inverse
  probability weighting needs a missing-at-random assumption; state it if used.
- **Imbalance** beyond chance → flag `randomization_imbalance`; check the randomization code
  and the field protocol before controlling it away.
- **Spillovers** → flag `spillovers`; the ITT is then the difference between two treated
  states.
- **Controlling for post-treatment variables** → bad controls. Baseline only.
- **Subgroups chosen after seeing the data** → exploratory; say so.

## Verdict rules

- `credible`: balanced, attrition similar across arms, no spillovers, analysis follows the
  plan.
- `fragile`: differential attrition with informative Lee bounds; imbalance on a few
  covariates; unregistered main specification.
- `not_credible`: Lee bounds span zero and every economically relevant value; or the
  randomization was compromised.
