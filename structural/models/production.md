# Production functions and markups

## Model

y_it = β_l l_it + β_k k_it (+ β_m m_it) + ω_it + η_it, with productivity ω following a
first-order Markov process, ω_it = g(ω_it-1) + ξ_it. Firms observe ω before choosing flexible
inputs, so OLS overstates flexible-input coefficients.

## Estimators

- **Olley and Pakes (1996)**: investment as the proxy for ω; corrects selection on exit.
- **Levinsohn and Petrin (2003)**: intermediate inputs as the proxy.
- **Ackerberg, Caves, and Frazer (2015)**: first stage only removes η; all coefficients come
  from the second stage moments E[ξ_it · (k_it, l_it-1)] = 0. Use ACF as the default.
- **Gandhi, Navarro, and Rivers (2020)**: identifies flexible-input elasticities from
  first-order conditions when gross output is the measure.
- Stata: `prodest`, `acfest`; R: `prodest` (archived) or write the ACF GMM directly (two
  stages, small, well documented); Python: write it directly with `scipy.optimize`.
- Markups (De Loecker and Warzynski 2012): μ = θ_v / α_v, the output elasticity of a flexible
  input over its revenue share.

## Grounding fact and raw-data figure

Output against inputs in raw data, and how input choices move with lagged output or the proxy (materials, investment). Also the raw revenue share of the flexible input, which the markup formula uses directly.

## Identification

- Timing assumptions do the work: which inputs are chosen before ω is seen (capital, chosen
  at t − 1) and which after (materials). The memo states the timing and why it fits the
  industry.
- Flexible inputs in gross-output functions are not identified by proxy methods alone
  (Gandhi, Navarro, and Rivers 2020).
- Revenue data instead of quantities: price variation contaminates ω and the coefficients;
  say so.

## Naive comparison

OLS and fixed-effects estimates. OLS labor coefficient biased up; FE biased down.

## Required diagnostics (keys)

| Key | Test | Fails when |
|---|---|---|
| `simulate_recover` | Simulate firms under the stated timing; recover coefficients. | Outside 2 SEs |
| `returns_to_scale` | Sum of coefficients and its CI. | Implausible (well below 0.8 or above 1.3) without a story |
| `proxy_monotonicity` | The proxy rises with ω (positive investment share for OP). | Many zeros in the proxy |
| `markup_distribution` | Markups: share below 1, median, trend. | Many markups below 1 |
| `multistart` | Second-stage GMM from several starts. | Different optima |
| `bootstrap_se` | Firm-level bootstrap of both stages. | — |

## Traps

- **Collinearity in the first stage** (Ackerberg, Caves, and Frazer 2015) → use ACF.
- **Revenue vs. quantity** → markups and productivity mixed with prices.
- **Input measurement** (wage bill vs. hours) changes the labor coefficient's meaning.
