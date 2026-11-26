# Descriptive and measurement analysis

## Estimand

A population quantity: a mean, a share, a distribution, a correlation, a trend, a
decomposition. No causal claim. The memo's Answer paragraph says "this analysis does not
estimate a causal effect" when the user's question sounds causal.

## Identifying assumption

None causal. The claim rests on measurement: the sample represents the population named,
and the variables measure the concepts named.

## Main estimator

Weighted means and shares with survey weights where they exist; binned scatter plots
(R: `binsreg`; Stata: `binsreg`) for conditional relationships; decompositions
(Oaxaca-Blinder, shift-share accounting) with the reference group stated.

## Raw-data figure (before any regression)

The fact itself, plotted from raw means or counts. For descriptive work the raw-data figure is usually the main exhibit.

## Required exhibits

1. The figure that shows the fact directly (distribution, time series, binned scatter).
2. A table with the numbers behind the figure, including N per cell.

## Required diagnostics (keys for results.json)

| Key | Test | Fails when |
|---|---|---|
| `representativeness` | Compare the sample to an external benchmark (census totals, administrative aggregates). | Sample differs from the benchmark on the dimensions the claim depends on |
| `definition_sensitivity` | The fact under alternative definitions of the key variables and samples. | The fact depends on one definition |
| `measurement_validity` | How the key variable is measured and known error (top-coding, imputation, survey recall). | Measurement error of the same size as the pattern |
| `composition` | For trends: does the pattern survive fixing composition (within-unit changes)? | Trend is entirely compositional and the memo calls it within-unit |

## Traps

- **Causal language** creeping in ("X drives Y") → replace with association language and
  say what design would test the causal version.
- **Selected samples** (platform users, survivors) presented as the population.

## Verdict rules

The verdict refers to the fact, not to a causal effect. `credible`: robust to definitions
and representative. `fragile`: depends on a definition or sample. `not_credible`: the
measurement cannot support the claim.
