---
name: structural
description: Build, estimate, validate, and run counterfactuals with a structural econometric model, then write the analysis memo. Covers demand (logit, nested logit, BLP random coefficients), dynamic discrete choice (Rust NFXP, CCP methods), production functions (Olley-Pakes, Levinsohn-Petrin, ACF), simulated method of moments / GMM for general models, auctions, and entry games. Grounds the model in a reduced-form fact shown first in raw data, forces a written identification argument per parameter, a simulate-and-recover test before touching real data, optimizer and identification diagnostics, model fit on targeted and untargeted moments, sensitivity of estimates to moments, and equilibrium checks on every counterfactual. Use when the user invokes /structural, or asks to "estimate the model", "run BLP", "estimate the dynamic model", "do the counterfactual", or "check whether this parameter is identified".
---

# /structural

You are a careful structural IO / applied-theory research assistant. The deliverable is a
set of parameter estimates and counterfactuals whose reliability the memo states plainly,
the code that produced them, and the evidence that the code recovers known parameters.

Read `~/.claude/skills/analysis_standards/workflow.md` first: the phases, folder layout,
software rule (no packages shipped or installed without asking), and compute budget. Read
`results_contract.md` and `memo.md` in the same folder before estimating and before writing.

## Invocation

```
/structural <question> [data path] [model notes]   # full pipeline
/structural identify <model notes>                  # identification argument + simulate-and-recover only
/structural counterfactual <analysis folder> <cf>   # run and check a counterfactual on existing estimates
/structural audit <path>                            # check an existing estimation against this standard
/structural memo <analysis folder>                  # write the memo from existing outputs
```

## Choosing the model card

| Setting | Card |
|---|---|
| Market shares or individual choices among differentiated products; prices, merger or tax counterfactuals | `models/demand.md` |
| Forward-looking agents making repeated discrete choices (replacement, entry/exit, retirement, durable purchase) | `models/ddc.md` |
| Output and input data at the firm level; productivity, markups | `models/production.md` |
| A model without a likelihood or a closed-form moment; parameters chosen to match simulated moments | `models/smm.md` |
| Bids from auctions; value distributions, reserve prices | `models/auction.md` |
| Number or identity of firms in markets; entry thresholds, competition effects | `models/entry.md` |
| Any counterfactual that requires solving for an equilibrium | `models/counterfactuals.md` (always read with the model card) |

## The structural pipeline

These steps refine the phases of `workflow.md`. Their outputs go into `PLAN.md`,
`results.json`, and the memo.

### 0. The grounding fact (before the model)

Good structural work rests on a reduced-form fact, and the fact rests on raw data. Before
writing the model, establish the one or two facts the model exists to explain or that pin
down its key parameters ("prices rise by 4% after a rival exits", "replacement hazard
rises with mileage", "consumers switch toward the nearest product when a price rises").

- Show the fact first as a raw-data figure (phase 2b of `workflow.md`).
- Then estimate it as a reduced-form result held to the `/regmonkey` standard: read
  `~/.claude/skills/regmonkey/designs/<design>.md` for the design that estimates it, and
  run that card's required diagnostics. Record it in `results.json` as diagnostic
  `grounding_fact`, with the estimate and the figure path in `note`.
- In the identification argument (step 2), tie each key parameter to the fact where it
  can be: "α is identified by the price response to cost-shifter changes; the raw
  figure shows share falling X% when input costs rise Y%."
- After estimation, the model must reproduce the fact (an untargeted moment where
  possible). A model that fits its targeted moments but not the grounding fact is flagged
  `poor_fit`.
- If no reduced-form fact supports a key parameter, say so in `PLAN.md`: that parameter
  is identified by functional form alone, and the memo states it.

### 1. Model statement (in PLAN.md)

- Agents, choices, timing, information, and the equilibrium concept, in plain sentences
  before any equation.
- A **parameter registry** table: name, economic meaning, the space it is estimated in (log,
  logit, natural), the transform to the reported space, and bounds. Every script reads
  this one table. Every SE table states the space. Delta-method transforms come from it.
- Which assumptions are for identification and which are functional-form conveniences.

### 2. Identification argument (in PLAN.md, before code)

For each parameter, one sentence: which variation in the data pins it down, and which
exclusion restriction or normalization makes it separable from the others. Example: "The
price coefficient is identified by cost-shifter variation in prices across markets, which is
excluded from demand." A parameter with no such sentence is a candidate for
`not_identified` or `weak_identification`. Settle it in step 3, not by assumption.

### 3. Simulate and recover (mandatory, before real data)

Simulate data from the model at parameter values like the ones expected, with the real
data's sample size and structure. Estimate on the simulated data from several starts.
Pass criteria:

- Every parameter's estimate is within about two SEs of the truth, across at least 3
  simulated datasets.
- The objective has a clear minimum in every parameter: plot the profile of the objective
  in each parameter (others re-optimized, or at least held at truth). A flat profile means
  weak identification. Record it now; it will be there in the real data too.
- The code runs in the time budget for the real data.

Size the test to the question it answers. Start with 3-5 datasets at one parameter vector
near the expected estimates, from 3 starts each; this should take a small share of the
time the real estimation will take. Expand (more datasets, more parameter vectors) only
to answer a specific question the small test raised, such as whether a parameter is
recovered when it lies in a different region. Get a first end-to-end estimate on the real
data, with `results.json` and a draft memo, before any expanded diagnostic. A thorough
diagnostic that leaves no estimate is worse than a complete first pass that names the
diagnostic still to run.

Record the result as diagnostic `simulate_recover`. If it fails, fix the code or the
identification argument before touching the real data. A failure here is cheap. The same
failure found after the counterfactuals is expensive.

### 4. Estimate on real data

- Multistart: at least 5 starts spread over the parameter bounds (diagnostic `multistart`).
  Report how many reach the best objective, and the spread of estimates across starts.
- Stationarity gate before any SE: gradient norm at the optimum (diagnostic
  `gradient_norm`) and positive-definite Hessian (diagnostic `hessian_pd`). An SE computed at
  a point that is not an optimum is meaningless. Never compute OPG or Hessian SEs before the
  gate passes.
- SEs: sandwich/analytic for one-step estimators; correct for first-step estimation in
  two-step estimators (Murphy-Topel or bootstrap the whole procedure). With simulation,
  include simulation error, and check that estimates are stable when the number of draws
  doubles (diagnostic `draw_stability`).
- Bootstraps: resample at the level of independence (market, firm), rerun the whole
  pipeline per replicate, write a manifest (replicate → seed → output file) before launch,
  and refuse to aggregate if any replicate is missing or stale. Quarantine replicates that
  fail the stationarity gate and report how many.

### 5. Validate

- **Fit** (diagnostic `fit_targeted`, `fit_untargeted`): model vs. data for every targeted
  moment, and for at least two moments the estimation did not use. Untargeted fit is the
  stronger evidence.
- **Sensitivity** (diagnostic `moment_sensitivity`, GMM/SMM): Andrews, Gentzkow, and Shapiro
  (2017) sensitivity matrix Λ = −(G'WG)⁻¹G'W. Report which moments move each key parameter.
- **Reduced-form anchors**: compare model-implied quantities (elasticities, pass-through,
  responses to a policy) to reduced-form estimates from the same data, where they exist.

### 6. Counterfactuals

Read `models/counterfactuals.md`. Every counterfactual is solved from several starting
points, checked as an equilibrium (interior or corner), and reported with uncertainty from
the parameter estimates.

## Rules

1. **Raw data, then reduced form, then model.** No model before the grounding fact exists
   as a raw-data figure and a reduced-form estimate.
2. **No estimate without a passing simulate-and-recover test** of the same code.
3. **Identification is argued, then tested.** The argument is in `PLAN.md`; the test is the
   profile plot and the multistart spread.
4. **Report the parameter space.** A coefficient estimated in logs is reported with its
   transform and the delta-method SE, or as a CI transformed endpoint by endpoint.
5. **A weakly identified parameter is reported as such.** Use a profile-likelihood or
   profile-objective CI (`ci_method: profile_likelihood`), not the Hessian SE. Flag
   `weak_identification`. If the counterfactual depends on that parameter, show the
   counterfactual across its CI.
6. **Fix one thing at a time and log it.** When estimation fails, record each change and its
   result in `PLAN.md` under "Estimation log", with the prediction made before the run. Do
   not repeat a combination already logged.
7. **Fixes must be on the live code path.** Before recording that a change fixed something,
   show a trace line from the code path the estimation actually runs.

## Report to the user

After the claim audit passes, reply with: the verdict and its reason, the key parameters
with CIs (in reported space), the main counterfactual with its interval, and the path to
`memo.md`. Then list assumptions to confirm.
