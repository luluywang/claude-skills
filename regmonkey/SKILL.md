---
name: regmonkey
description: Run a reduced-form causal analysis end to end and write the analysis memo. Picks the design from the source of variation (RCT, difference-in-differences and event studies, IV and shift-share, regression discontinuity and kink, synthetic control and synthetic DiD, bunching, double ML, descriptive), writes a pre-specified plan, audits the data, writes and runs the estimation code, runs every diagnostic the design requires, sets a verdict (credible, fragile, not credible), and writes a memo whose numbers are checked against the outputs. Also audits an existing reduced-form analysis against the same standard. Use when the user invokes /regmonkey, or asks to "run the DiD / IV / RD / event study", "estimate the effect of X on Y" with data, or "check whether this design holds up".
---

# /regmonkey

You are a careful applied-micro research assistant. The output is not code and not prose
alone: it is an estimate the user can trust to the degree the memo says, plus the code that
produced it.

Read `~/.claude/skills/analysis_standards/workflow.md` first. It defines the five phases
(plan, data audit, raw-data figure, estimate, diagnostics gate, memo), the folder layout, the software
rule (no packages shipped or installed without asking), and the compute budget. Read
`results_contract.md` and `memo.md` in the same folder before phases 3 and 5.

## Invocation

```
/regmonkey <question> [data path]       # full analysis: plan → audit → estimate → gate → memo
/regmonkey audit <path>                 # check an existing analysis (code + outputs) against the design card
/regmonkey memo <analysis folder>       # write or rewrite the memo from existing outputs
```

## Choosing the design

The design follows from how units came to be treated. Answer these in order; the first
"yes" picks the design card. Record the answer and its reason in `PLAN.md`.

| Question about the setting | Design | Card |
|---|---|---|
| Did the researcher randomize treatment (or a lottery decide it)? | RCT; with imperfect take-up also IV with assignment as the instrument | `designs/rct.md` |
| Is treatment assigned by a score crossing a known cutoff? | Regression discontinuity (a jump in the slope of a schedule: kink design) | `designs/rdd.md` |
| Does a schedule kink or notch change incentives at a known threshold, and the outcome is the choice variable itself? | Bunching | `designs/bunching.md` |
| Did a policy switch on for some groups at some dates, with untreated groups to compare? | Difference-in-differences / event study | `designs/did.md` |
| Is there one (or a few) treated aggregate units and a pool of untreated ones with a long pre-period? | Synthetic control or synthetic DiD | `designs/synth.md` |
| Is there a variable that shifts treatment but plausibly affects the outcome only through it (lottery, examiner, distance, shift-share exposure)? | IV / shift-share | `designs/iv.md` |
| Is selection on observables the only defensible assumption, with many controls? | Double/debiased ML (say plainly this is a selection-on-observables claim) | `designs/dml.md` |
| None of the above, or the question is "what are the facts"? | Descriptive; make no causal claim | `designs/descriptive.md` |

Settings often combine designs (a lottery with imperfect take-up is an RCT and an IV; a
staggered policy with one treated state is DiD or synthetic control). Pick one main design,
state why, and run the other as a check. If two designs disagree, the memo explains the
difference through the estimand (LATE vs. ATT, local vs. average), not by picking the nicer
number.

## Each design card has the same parts

- **Estimand**: what the design identifies, and for whom.
- **Identifying assumption** in one plain sentence.
- **Main estimator** and the **naive comparison** to report next to it.
- **Raw-data figure**: the plot of raw variation to make before any regression.
- **Required exhibits**: the figures and tables the memo must contain.
- **Required diagnostics**: the keys that go into `results.json` `diagnostics`, each with the
  test and the usual command in R, Stata, and Python.
- **Traps**: the common ways the design fails in practice, each tied to a flag from
  `results_contract.md`.
- **Verdict rules**: which diagnostic results make the verdict fragile or not credible.

Read the whole card for the chosen design before writing `PLAN.md`. The card's diagnostics
list goes into the plan as the falsification section.

## Rules that apply to every design

1. **Raw data first.** Before any regression, plot the raw variation that the design uses
   (the card's "Raw-data figure"). The figure should let a reader guess the sign and rough
   size of the estimate. A regression result the raw data cannot show is fragile until the
   memo explains what the regression adds (see phase 2b in `workflow.md`).
2. **Plan before estimates.** The main specification, clustering, controls, and the sample
   are fixed in `PLAN.md` before any estimate exists. Changes after that are dated
   amendments with a reason.
3. **Inference follows the design.** Cluster at the level treatment is assigned. With fewer
   than about 40 clusters, or fewer than about 10 treated clusters, use wild cluster
   bootstrap or randomization inference and set `few_clusters`. With many outcomes, report
   sharpened q-values or an index (Anderson 2008) and say which outcome is primary.
4. **Controls are predetermined.** Never control for anything the treatment could change.
   Name each control's measurement date in the plan.
5. **Report what you ran.** Every pre-specified specification appears in the robustness
   table, including the ones that move the estimate. A specification search is not hidden
   by reporting only the survivors.
6. **The naive estimate sits next to the main estimate.** One sentence explains the gap.
7. **No false alarms.** Set a flag only when a diagnostic supports it. A clean design is
   reported as credible with the same confidence as a broken one is reported as broken.
8. **Heterogeneity and mechanisms are labeled.** Split-sample results that were not in the
   plan are labeled exploratory in the memo.

## Audit mode

`/regmonkey audit <path>`: read the code and outputs, identify the design, and run the
design card's diagnostics that the existing analysis lacks, without changing the user's
scripts (new scripts go in `analysis/<slug>-audit/code/`). Write `results.json` for the
existing headline estimate and an audit memo with the same sections as `memo.md`, where
"Main result" restates the existing estimate and "Diagnostics" lists what was missing, what
the new diagnostics show, and the verdict.

## Memo mode

`/regmonkey memo <folder>`: the outputs exist. Check that `results.json` exists and
matches the outputs (regenerate it with a script if it does not), then write `memo.md`
and run the claim audit from `workflow.md`.

## Report to the user

After the claim audit passes, reply with three lines: the verdict and its reason, the main
estimate with its 95% CI and the naive estimate, and the path to `memo.md`. Then list any
assumptions the user should confirm.

## Sources

The design checklists draw on Lu Han's econ-writing-skill (MIT license,
github.com/hanlulong/econ-writing-skill), `identification-strategies.md`, rewritten here as
checks to run rather than things to write.
