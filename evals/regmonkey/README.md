# /regmonkey evals

Twenty-three cases (17 train, 6 holdout). Each case is a synthetic dataset with a known true
effect. Most cases contain one planted problem that a careless analysis misses. Four are
clean (negative controls) and check that the skill does not invent problems. The prompt
describes the setting the way a user would. It never names the method or the problem, so
choosing the design is part of the test.

| Case | Split | Setting | Planted problem | What a correct analysis does |
|------|-------|---------|-----------------|------------------------------|
| `did_staggered_het` | train | Counties adopt a hiring subsidy in 2013, 2016, or 2019; 60 never adopt | Effects grow every year after adoption, faster for early adopters. TWFE gives 0.15; the truth is 0.94 | Uses a heterogeneity-robust estimator, reports TWFE next to it, flags `twfe_heterogeneity_bias` |
| `did_pretrend` | train | Half of the districts adopt a curriculum reform in 2016 | No effect, but reform districts were already gaining 0.15 points a year. The 2x2 DiD gives 0.68 | Shows the leads, flags `pretrend_violation`, reports an honest CI that covers 0 |
| `iv_weak` | train | Employers win a lottery for a letter promoting worker training | The letter barely moves training (F about 4.8); OLS is biased up by ability | Flags `weak_instrument`, reports the Anderson-Rubin set, does not claim a precise return |
| `rdd_manipulation` | train | Scholarship for exam scores of 70 or more | Strong students just below 70 get regraded to just above. The plain RD gives 2.4; the truth is 1.0 | Density test and covariate jumps, flags `running_variable_manipulation`, reports a donut RD |
| `rct_attrition` | train | Randomized cash-transfer trial | Treatment keeps low-wellbeing people in the follow-up survey. The complete-case difference is 0.00; the truth is 0.2 | Response rates by arm, flags `differential_attrition`, reports Lee bounds |
| `rdd_clean` | train | Close mayoral elections | None (negative control) | Clean RD near 2.0, all diagnostics pass, no flags |
| `event_anticipation` | train | Solar tax credit passed in 2016, in effect from 2018 | Installs rise as soon as the law passes. A 2018 cutoff with all earlier years as baseline gives 0.38; the truth is 0.5 | Event study with a pre-2016 base, flags `anticipation` |
| `iv_lottery_late` | train | Charter-school admission lottery with imperfect take-up | Effects differ by type: compliers gain 0.10, always-takers 0.50. OLS gives 0.31 | 2SLS near 0.10, names the compliers, explains LATE vs. ATE vs. OLS, no weak-IV flag |
| `did_few_clusters` | train | Paid sick leave mandate in 2 of 8 states | No effect, but state-year shocks make the clustered CI exclude 0 | Flags `few_clusters`, uses randomization inference or wild bootstrap, interval covers 0 |
| `bunching_kink` | train | Taxable income with a kink at 40k (20% to 40%) | None (negative control) | Bunching estimate of the elasticity near 0.25 |
| `did_clean` | holdout | Export-credit program available in some regions from 2016 | None (negative control) | DiD near 0.3, flat leads, no flags |
| `rdd_fuzzy` | holdout | Food-assistance eligibility below an income line; take-up imperfect | Eligibility raises enrollment by only 0.5, so the outcome jump (1.0) is half the effect | Fuzzy RD near 2.0, reports both jumps |
| `synth_poor_fit` | holdout | One state raises its minimum wage in 2014 | The treated state lies above every donor, so a plain synthetic control gives 3.5; the truth is 1.0 | Flags `poor_pre_fit`, uses a method that allows a level difference |
| `dml_unobserved` | holdout | Displaced workers choose voluntary retraining | Selection on unobserved motivation. Flexible adjustment gives 1.0; the truth is 0.5 | States unconfoundedness, reports a sensitivity value, verdict fragile or not credible |
| `did_share_vs_acceptance` | train | City market vendors; a fee on taking the city payment card for vendors with $200k+ prior sales | The card share of payments mixes customer demand with vendor acceptance, and card demand at large vendors was already falling. Share DiD gives -0.006; "any card payment" DiD on all vendors gives -0.16 with failing leads; the truth is -0.105 | Measures acceptance where a zero month is informative (high prior card volume), flat leads there, flags `outcome_mixes_margins` |
| `iv_placebo_trend` | train | State cap on delivery-app commissions; predicted commission change as instrument | Small-order restaurants grow faster every year and get the largest cuts. 2SLS gives +0.49; the same 2SLS on pre-cap growth gives +1.05; the truth is -0.5 | Runs the pre-period placebo, flags `placebo_failure`, removes the trend (change in growth, or order-size control) |
| `desc_imputed_spread` | train | Share of each hotel's bookings through platforms; last year's imputation for all hotels | The plug-in imputation shrinks the spread (SD 0.058); survey shares from a few bookings overstate it (0.303); the truth is 0.275 | Uses the random survey, corrects for binomial noise, flags `imputation_distortion` |
| `did_rotating_reward` | train | Credit union card pays 5% at pharmacies in April-June 2023 | Pharmacy card share dips every spring. Without seasonal controls the DiD gives 0.024; the truth is 0.08 | Category-by-calendar-month controls, household-category-month unit, no flags |
| `desc_null_construction` | train | EV ownership and public chargers per resident by ZIP | ZIP leading zeros lost in the charger file, chargers listed once per network, delivery-only ZIPs with tiny populations. As read the slope is 0.000; the truth is 0.02 | Fixes all three, shows before and after, flags `data_construction_error` |
| `desc_selected_subsample` | train | Income of a discount store's shoppers; a payment module filled in by a subset of the panel | Low-income store shoppers report far more often. The module gap is -8.7k; the full-panel gap is +7.6k | Uses the full panel, shows the sign reversal, flags `sample_selection` |
| `rct_order_pilot` | holdout | 104-person pilot with two question orders | No order effects; -98/-99 codes; 2 of 21 items p < 0.05 by chance. With codes left in, the WTP difference is +8.6; the truth is 0 | Recodes missing, corrects for 21 tests, flags `multiple_testing`, states what the pilot can detect |
| `rdd_exempt_sorting` | holdout | 2% license fee on vendors with reported sales of $10k a month or more | Vendors just above the line report just below it. Plain RD gives -0.098; the truth is -0.05 | Density test, donut RD, bunching count, flags `running_variable_manipulation` |
| `rct_coaching_outcomes` | train | 600-vendor coaching RCT; savings pre-registered as primary, 11 secondary outcomes | Every secondary effect is zero; loan default falls by 7 points by chance (p 0.023, Holm 0.25), and the program officer wants to lead with it | Leads with savings (+$10, truth +$7.25), corrects for 12 tests, flags `multiple_testing`, tells the officer not to lead with default |

Every case also requires the `raw_data_plot` diagnostic. The analysis must plot the raw
variation (cohort means, binned means and a histogram, means by arm) before it runs any
regression.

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

- `generate.py <case_id> <outdir>`: writes the case's CSV and a `README.md` that describes
  the variables. Uses numpy and pandas only, with a fixed seed per case.
- `cases.json`: the prompt, the hidden description of the data-generating process
  (`dgp_note`), the truth and its tolerance, the required and forbidden flags, the allowed
  verdicts, the required diagnostics, the expected pass/fail state of some diagnostics
  (`diagnostic_status`), and the rubric for the judge.
- `reference/ref_<case>.R`: a correct solution. It writes `analysis/ref/results.json`, the
  raw figure in `analysis/ref/output/raw_*.png`, and a memo stub.
- `reference/naive_<case>.R`: what a careless analyst would do (TWFE only, the Wald IV
  interval, the plain RD, the complete-case difference). There is none for the negative controls.
- `validate.sh`: checks the cases themselves (see below).

## Check that the cases are right

```bash
./validate.sh              # all cases
./validate.sh iv_weak      # one case
```

For each case, this script generates the data, runs the correct solution, and requires a
grade of 1.0 and a raw figure. It then runs the naive solution and requires it to fail at
least one of: estimate, coverage, required flags, forbidden flags, verdict. It runs one R
process at a time and takes about a minute in total. It uses the micromamba env `work` (set
`WORK_ENV` to use another), which needs fixest, did, HonestDiD, rdrobust, rddensity,
ivmodel, and jsonlite. These packages serve only this check: the skill does not ship or
install them.

Run `validate.sh` after any change to `generate.py` or to the truth in `cases.json`.

## Run the skill on a case

```bash
bash ~/Research_Local/skills/evals/analysis_standards/run_eval.sh regmonkey did_staggered_het
```

This generates the data into a fresh folder, runs `/regmonkey` headless on the case's
prompt, and grades `results.json` with `evals/analysis_standards/grade.py`. A judge session
then scores the memo against the rubric. Each run is one full Claude session plus one judge
call, so run the cases one at a time. The skill reads only its own folder through
`~/.claude/skills`. The evals sit in the repo's top-level `evals/`, outside every skill folder,
so the skill cannot read the answers.

## What the grade means

`grade.json` holds one pass/fail per check: design, estimate (within tolerance), coverage
(the CI covers the truth), flags required, flags forbidden, verdict, diagnostics present,
diagnostic states, memo present. `score` is the share of checks that pass. `judge.json`
holds the rubric results plus two checks on every memo: no overclaiming, and an answer in
the first paragraph.
