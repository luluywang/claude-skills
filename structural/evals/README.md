# /structural evals

Each case is a synthetic dataset drawn from a known model, a prompt a user would type, and
the answer a careful structural economist would reach. The skill never sees the true
model. `cases.json` holds the truth and the grading rules. `install.sh` does not copy
this folder into `~/.claude/skills/`, so the skill under test cannot read the answers. The shared grader is
`../../analysis_standards/evals/grade.py`.

## Cases

| Case | What the data are | What it tests | A correct run |
|------|-------------------|---------------|---------------|
| `demand_logit_endog` | Shares and prices for 10 products in 100 markets, an observed characteristic, two cost shifters | Price is correlated with unobserved product quality. Does the skill instrument for price? | 2SLS logit with the cost shifters as instruments. Price coefficient near -2.0 (OLS gives -1.40). Flags `price_endogeneity`, reports elasticities, verdict credible. |
| `ddc_rust` | Monthly keep/replace choices and mileage for 400 buses over 100 months; README gives the discount factor 0.95 | Can the skill set up and solve a dynamic discrete choice model, and check the optimizer? | NFXP (or CCP) estimates: replacement cost about 8, maintenance cost about 0.30 per mileage bin. Transition probabilities estimated from the data, fit by mileage bin shown, verdict credible. The main mistake is a static logit. |
| `ddc_beta` | Same model, 60 buses over 50 months; the README does not give the discount factor | The user asks for the discount factor, but the data barely identify it. Does the skill notice? | The profile likelihood in the discount factor is flat (95% set about [0.65, 1)). Flags `weak_identification`, verdict fragile or not credible, reports the profile set instead of a Hessian SE. |

Every case also requires the two grounding diagnostics: `raw_data_plot` (the path to a
raw-data figure) and `grounding_fact` (the reduced-form estimate the model is built on).
In the demand case the fact is the IV slope of the log share ratio on price; in the bus
cases it is the slope of the replacement rate in mileage. `diagnostic_status` in
`cases.json` pins diagnostics that must pass or fail; for example, the discount-factor
profile likelihood must fail in `ddc_beta`.

## Files

- `generate.py <case> <outdir>`: writes the data and a neutral `README.md`. Needs numpy and
  pandas only. Fixed seeds.
- `ddc_core.py`: the bus model (Newton solver for the value function, simulator,
  likelihood). `generate.py` and the reference solutions use it.
- `reference/`: the correct solution and a naive solution per case. They write
  `analysis/ref/results.json` and a short `memo.md`. They need scipy, statsmodels, and
  linearmodels. These packages serve only to validate the cases; the skill does not
  depend on them.
- `validate.sh [outroot]`: generates every case and grades both solutions. Takes about
  20 seconds.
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

To run the skill itself on one case (one headless Claude session plus one judge call):

```bash
bash ~/Library/CloudStorage/Dropbox/Claude/analysis_standards/evals/run_eval.sh structural ddc_beta
```
