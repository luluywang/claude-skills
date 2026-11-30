# Shared Analysis Workflow

Every analysis goes through six phases in order: plan, data audit, raw-data figure,
estimate, diagnostics gate, memo. Each phase writes a file, so a later
session (or the user) can see what was decided and why.

## Folder layout

All work for one question lives in one folder, `analysis/<slug>/` under the project root
(or the folder the user names):

```
analysis/<slug>/
  PLAN.md            # phase 1: question, estimand, design, pre-specified specifications
  data_audit.md      # phase 2: what the data are, problems found
  output/raw_*.pdf   # phase 2b: the raw-data figure(s), made before any regression
  code/              # phase 3: numbered scripts, 01_clean.R, 02_main.R, ...
  output/            # tables (.tex/.csv) and figures (.pdf/.png) the scripts write
  results.json       # phase 3-4: machine-readable results (see results_contract.md)
  memo.md            # phase 5: the analysis memo (see memo.md)
```

If the project already has a layout (for example `code/`, `output/tables/`), put scripts and
outputs there and keep only `PLAN.md`, `data_audit.md`, `results.json`, and `memo.md` in
`analysis/<slug>/`. Do not create a second copy of the project's data.

## Software

- Use the language the project already uses. If there is none, use R for reduced-form work
  and Python for structural work. Stata runs on Quest only.
- The skills do not ship or install packages. Each design card names the estimator and the
  usual command for it. Check that the package loads before writing the script. If it is
  missing, say which package and where it would come from, and ask before installing.
  Never write a local replacement for an established estimator to avoid an install.
- Scripts run end to end from raw inputs: `Rscript code/02_main.R` must regenerate its
  outputs with no manual step. Set seeds.

## Compute budget

At most 8 threads across all local Julia, Python, and R processes, and at most 2 heavy
processes at a time. Count what is running before a launch
(`ps -Ao pid,command | grep -E '[j]ulia|[p]ython|[R]script'`). Run parameter scans and
bootstrap replications sequentially inside one process. Long jobs go to Quest.

## Phase 1: Plan (before estimating anything)

Write `PLAN.md` with these parts. Write it before you see any estimate, so the main
specification is not chosen after the results.

1. **Question** in one sentence, with the outcome, the treatment or parameter, and the
   population.
2. **Design** chosen from the source of variation. Name it and give the reason in one
   sentence ("the scholarship goes to students who score 80 or more, so the design is a
   sharp regression discontinuity at 80"). Read the matching design card.
3. **Estimand**: which parameter, for which units (ATE, ATT, LATE for compliers, effect at
   the cutoff, structural elasticity). Say how it differs from the parameter the user asked
   about, if it does. List what else the outcome moves with besides the estimand (for
   example, a payment share moves with both consumer choice and merchant acceptance), and
   say how the design separates them or that it cannot.
4. **Identifying assumption** in one plain sentence, then the specific threats to it in this
   setting.
5. **Specifications**: the one main specification, then a numbered list of robustness
   specifications. Fix clustering and controls here.
6. **Falsification tests and the result that would make us drop the design** (for example,
   "if the density test rejects at the cutoff, the RD estimate is not credible and the memo
   says so").

Ask the user only about choices that change the direction of the work and are expensive to
redo: the estimand, the sample, the outcome definition. Ask at most three questions, in one
AskUserQuestion call, with the recommended answer first. Decide everything else, and record
each decision in `PLAN.md` under "Assumptions made".

## Phase 2: Data audit

Write `data_audit.md`. It must state:

- The unit of observation and the check that it is unique (`n` rows equals `n` distinct keys).
- The sample: number of units, periods, and observations. Report the row count after each
  filter and each merge, split by the groups the analysis compares (size, year, treated
  or not). A filter or merge that drops one group much more than another changes who is
  in the sample; say whether that can move the estimate.
- When the analysis uses a subsample (only respondents who answered a module, only units
  with complete metadata), compare it with the full data on the variables the question
  depends on. A gap that differs in size or sign between the subsample and the full data
  is a result, not a footnote.
- Imputed or predicted variables: check them against observed values in data held out
  from the imputation model. Compare means and also spread (standard deviation, key
  quantiles). If a later step uses the spread, an imputation that shrinks it biases that
  step; keep the method whose spread matches the observed data, even if its noise is
  higher. When observed values are noisy because cells are small, correct the observed
  spread for sampling variance before comparing.
- Missing values in the outcome, the treatment, and the key controls.
- The treatment table: who is treated and when (cohort sizes for staggered timing; share
  treated; the distribution of the running variable near the cutoff; first-stage cells).
- Anything strange: duplicate keys, units that switch treatment off, outliers, heaping.

A data problem that changes the plan goes into `PLAN.md` as an amendment with the date and
the reason. Do not edit the original plan text.

## Phase 2b: Raw-data figure (before any regression)

Plot the raw data so the key variation is visible before any model touches it. A reader
should be able to guess the sign, and roughly the size, of the main estimate from this
figure alone. The design card names the figure for each design (mean outcomes by group
and period for DiD; binned outcome against the running variable for RD; outcome and
treatment by instrument value for IV; means by arm for an RCT).

- Raw means or binned means only: no controls, no fixed effects, no fitted model. If a
  transformation is needed to see anything (logs, per-capita), say so on the axis.
- Show the number of observations behind each point or bin somewhere on the figure or
  in its note.
- Write two sentences under the figure in `data_audit.md`: what variation it shows and
  what estimate it predicts. Record it as diagnostic `raw_data_plot`.
- If the raw figure shows no variation, or variation of the opposite sign to the eventual
  estimate, the memo must explain what the regression adds that the raw data do not show.
  An estimate that the raw data cannot show is fragile until that is explained.

## Phase 3: Estimate

- Run the main specification and the naive comparison the design card names (TWFE next to
  the heterogeneity-robust DiD, OLS next to IV, OLS logit next to IV logit). The naive number
  is not a straw man. It shows the reader how much the design matters.
- Run every robustness specification in `PLAN.md`. Report all of them, including the ones
  that look bad.
- Every table and figure comes from a script. No number is typed by hand.
- With fixed effects or many controls, add them one at a time and report the estimate and
  the within R-squared (or the residual variance of the treatment) after each. Say how
  much variation is left to identify the coefficient once all are in.
- When a rule applies above or below a size threshold, compare units in a narrow band
  around the threshold as well as the full sample, and test whether units sort to the
  favorable side.
- When a result disagrees with another source (a replication, an earlier run, a published
  number), do not guess the reason. Find it with evidence: rerun the two pipelines step by
  step on the same input and report the first step where they differ.
- Compare the sampling interval with the spread across the pre-specified specifications.
  With large samples, sampling error can be much smaller than the effect of choices such
  as bandwidth, polynomial order, window, or formula. When the specification range is
  wider than the sampling CI, the reported interval covers both (for example, the union
  of the specifications' CIs), and the memo says that specification choice, not sampling
  noise, limits the precision. Never call the narrower sampling CI "the interval to use"
  when pre-specified specifications land outside it.

## Phase 4: Diagnostics gate

Go through the design card's "Required diagnostics" list. Each item ends in one of three
states in `results.json`: passed, failed, or not applicable with a reason. An item may not be
skipped silently. A failed diagnostic is a result. It goes into the memo and lowers the
verdict. It is never a reason to change the specification without saying so.

Three checks before the verdict:

- **Magnitude.** Put a bound from theory or an outside source on each headline number (a
  published estimate, an aggregate statistic, an accounting identity, what the effect
  implies at the extremes of the data). State the bound and whether the estimate is inside
  it. An estimate far outside it points to a problem in the data or the design until
  shown otherwise; it is never reported as a surprising finding without that work.
- **Nulls.** Before reporting a zero or insignificant estimate, rule out a data error:
  missing values created during construction, duplicated or double-counted units, a
  regressor with almost no variation left after the fixed effects, or a mismeasured
  denominator. Report what you checked.
- **Every number you tell the reader to use.** A secondary parameter, a subgroup estimate,
  or a split of the sample gets the same scrutiny as the headline: an interval, the bias
  checks that applied to the headline (measurement error, selection, the fixed effects),
  and, for subgroups, a test that they differ beyond noise. If a number has not had these,
  report it as descriptive and do not recommend it. Subgroup estimates that do not differ
  significantly are reported as one pooled number.

Then set the verdict (see `results_contract.md`): `credible`, `fragile`, or `not_credible`.
Apply the design card's verdict rules. Do not soften them.

## Phase 5: Memo, then claim audit

Write `memo.md` following `memo.md` in this folder. Then run the claim audit: hand a fresh
subagent `memo.md`, `results.json`, and the `output/` folder, with this brief:

> For each number and each causal claim in memo.md, find the output file or results.json
> field that supports it. List every number that does not match its source, every claim
> with no source, and every failed diagnostic in results.json that the memo does not
> mention. Do not judge the writing.

Fix every item the audit lists. Then report to the user: the verdict, the main estimate with
its confidence interval, and the path to the memo.
