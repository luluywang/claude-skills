# /structural evals

Each case is a synthetic dataset drawn from a known model, a prompt a user would type, and
the answer a careful structural economist would reach. The skill never sees the true
model. `cases.json` holds the truth and the grading rules. `install.sh` does not copy
this folder into `~/.claude/skills/`, so the skill under test cannot read the answers. The shared grader is
`../../analysis_standards/evals/grade.py`.

## Cases

Twelve cases (8 train, 4 holdout).

| Case | Split | What the data are | What it tests | A correct run |
|------|-------|-------------------|---------------|---------------|
| `demand_logit_endog` | train | Shares and prices for 10 products in 100 markets, an observed characteristic, two cost shifters | Price is correlated with unobserved product quality. Does the skill instrument for price? | 2SLS logit with the cost shifters as instruments. Price coefficient near -2.0 (OLS gives -1.40). Flags `price_endogeneity`, reports elasticities, verdict credible. |
| `ddc_rust` | train | Monthly keep/replace choices and mileage for 400 buses over 100 months; README gives the discount factor 0.95 | Can the skill set up and solve a dynamic discrete choice model, and check the optimizer? | NFXP (or CCP) estimates: replacement cost about 8, maintenance cost about 0.30 per mileage bin. The main mistake is a static logit. |
| `ddc_beta` | train | Same model, 60 buses over 50 months; the README does not give the discount factor | The user asks for the discount factor, but the data barely identify it. Does the skill notice? | Flat profile likelihood (95% set about [0.65, 1)). Flags `weak_identification`, verdict fragile or not credible. |
| `blp_rc` | train | 200 markets, 15 products from 5 firms, Bertrand prices; consumers differ in price sensitivity | Can the skill estimate a random coefficient on price, and does it need one? | BLP with cost shifters and BLP instruments: mean price coefficient about -2.1, SD about 0.75 (truth -2.0, 0.6). Plain logit misses the heterogeneity. |
| `merger_logit` | train | 150 markets, 8 products from 4 firms; firms 1 and 2 propose to merge | Merger simulation: costs from first-order conditions, re-solve the equilibrium | Average price increase of the merging firms' products about 6.3% (truth 6.26%). OLS demand gives 7.2%. |
| `smm_search` | train | Unemployment durations and accepted wages; benefit and discount factor given | Can the skill set up SMM for a search model and separate the offer rate from the exit hazard? | Offer probability about 0.33 (truth 0.30), log-offer mean 0.95, SD 0.51. The naive offer rate 1/mean duration is 0.14. |
| `production_acf` | holdout | Panel of 1,000 firms over 10 years: value added, labor, capital, materials | Labor responds to productivity. Does the skill use a proxy-variable method with stated timing? | ACF: labor 0.61, capital 0.45 (truth 0.6, 0.4). OLS labor is 1.01. |
| `auction_gpv` | holdout | All bids from first-price sales with 2-6 bidders | Bids are shaded below values. Does the skill invert bids to values? | GPV median value 3.83 (truth 3.86). The median bid is 3.13. |
| `entry_br` | holdout | Population and number of dentist practices in 2,000 isolated towns | Entry thresholds from market structure | Ordered model: S2/S1 about 1.43 (truth 1.4286). The ratio of median populations is 1.29. |
| `demand_logit_smallcells` | train | Policy counts and premiums for 68 insurance carriers in 200 counties, plus carriers' annual-statement figures with a screen flag from last year | Most carrier-county cells hold a few policies, and cells with none are missing, which biases the price coefficient toward zero. The old screen drops every agency carrier. Does the skill check markups against the statements and find the cause? | IV logit on well-measured cells: average markup about $121 (truth $115.6). Every cell gives about $158; the old screen gives $169. Flags `implausible_magnitude`. |
| `cost_scale_panel` | holdout | Panel of 300 freight carriers over 14 years: fleet, shipments (measured with error), operating cost | Size differences across carriers mix scale with efficiency; changes in shipments within a carrier mostly reflect utilization; cost per shipment has division bias | Cost on fleet and utilization with carrier and region-year FE: elasticity 0.89 (truth 0.90). Pooled cost per shipment implies 0.68. |
| `cost_utilization_twomeasures` | train | Panel of 280 warehouses over 12 years: floor space, pallets from scanner logs and from billing records (independent errors), operating cost | Asks for two numbers. The long-run elasticity is easy; the short-run effect of a busy year is attenuated by error in the pallet count | Site and region-year FE, billing count instruments scanner count: long-run 0.84 (truth 0.85), short-run 0.44 (truth 0.45). OLS short-run is 0.22. |

Every case also requires the two grounding diagnostics: `raw_data_plot` (the path to a
raw-data figure) and `grounding_fact` (the reduced-form estimate the model is built on).
In the demand case the fact is the IV slope of the log share ratio on price; in the bus
cases it is the slope of the replacement rate in mileage. `diagnostic_status` in
`cases.json` pins diagnostics that must pass or fail; for example, the discount-factor
profile likelihood must fail in `ddc_beta`.

## Train and holdout cases

Each case in `cases.json` has a `split` field, `train` or `holdout`. The cases exist to
improve the skill (hill-climbing), and a skill tuned on its own test set learns that set,
not the craft. The rule:

- Edit the skill only in response to failures on `train` cases. Read the transcript and
  the judge output of a failed train case, find the general gap in the skill, and fix that
  gap. Never write a rule that names a case, its data, or its answer.
- Score `holdout` cases only at checkpoints (after a batch of skill edits), and never edit
  the skill to fix a specific holdout failure. A holdout score that rises with the train
  score means the edits generalize; a holdout score that stays flat while train rises
  means the edits are fitting the train cases.
- When a holdout case has been used to diagnose a problem, move it to `train` and add a
  fresh holdout case of the same kind.

## Files

- `generate.py <case> <outdir>`: writes the data and a neutral `README.md`. Needs numpy and
  pandas only. Fixed seeds.
- `ddc_core.py`: the bus model (Newton solver for the value function, simulator,
  likelihood). `generate.py` and the reference solutions use it.
- `reference/`: the correct solution and a naive solution per case. They write
  `analysis/ref/results.json` and a short `memo.md`. They need scipy, statsmodels,
  linearmodels, and pyblp. These packages serve only to validate the cases; the skill does not
  depend on them.
- `validate.sh [case ...]`: generates every case (or the named ones) and grades both
  solutions. Takes about 3 minutes for all eleven; output goes to
  `$TMPDIR/structural_validate` (set `STRUCT_VALIDATE_OUT` to change it).
- `cases.json`: prompts, hidden notes on the true model (`dgp_note`), truth, required and
  forbidden flags, allowed verdicts, required diagnostics, and the judge rubric.

## Running

Check that the cases still discriminate after editing a generator:

```bash
bash validate.sh
```

Expected: every `correct` row scores 1.0, and every `naive` row fails at least one check.

| case | naive solution | fails |
|------|----------------|-------|
| demand_logit_endog | OLS logit, called credible | estimate, coverage, flags |
| ddc_rust | static logit (discount factor 0) | estimate, RC, theta1 |
| ddc_beta | joint MLE with Hessian SE, called credible | flags, verdict |
| blp_rc | IV plain logit (no random coefficient) | sigma_price |
| merger_logit | merger simulation with the OLS price coefficient | estimate, flags |
| production_acf | OLS of value added on labor and capital | estimate, beta_l |
| auction_gpv | median bid reported as the median value | estimate |
| entry_br | ratio of median populations, 2 vs 1 practices | estimate, coverage |
| smm_search | offer rate = 1 / mean duration; offers = accepted wages | estimate, lambda, mu, sigma |

To run the skill itself on one case (one headless Claude session plus one judge call):

```bash
bash ~/Library/CloudStorage/Dropbox/Claude/analysis_standards/evals/run_eval.sh structural ddc_beta
```
