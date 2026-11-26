# Improving /regmonkey and /structural against the evals

The evals exist to make the skills better on real projects, not to make them pass these
cases. Every rule below protects against tuning a skill to the case list.

## Splits

Each case in `<skill>/evals/cases.json` has `"split": "train"` or `"split": "holdout"`.

- Read transcripts, memos, and grades of **train** cases only.
- Run **holdout** cases only at a checkpoint (after a batch of edits). Record their scores.
  Do not open their transcripts or memos to diagnose; if a holdout score drops, revert the
  batch instead of studying the holdout case.
- When a holdout case has been used to diagnose anything, move it to train and write a new
  holdout case.

## One round

1. **Run** the train cases (`run_eval.sh <skill> <case>`, one at a time).
2. **Diagnose** each failed check or judge FAIL from the transcript: at which phase did the
   skill go wrong, and what instruction was missing, unclear, or ignored? Write the
   diagnosis before writing any edit.
3. **Edit** the skill with a general rule. The test: would this edit help a real project
   with a different dataset and question? Never name a case, a variable, a value, or a DGP
   detail in a skill file. Prefer sharpening an existing rule over adding a new one; delete
   rules that the transcripts show are never followed or never matter.
4. **Predict** which failed checks the edit should fix, and record the prediction before
   rerunning.
5. **Rerun** the failed cases and at least two cases that passed before (regression check).
   An edit that breaks a passing case is reverted, whatever it fixed.
6. **Log** the round in `<skill>/evals/LEDGER.md`: date, case, diagnosis, edit (file and
   one-line summary), prediction, result. Do not repeat an edit the ledger shows failed.

## Checkpoints

After every 3 rounds, or after a large edit: run all holdout cases, add one line to the
ledger with train and holdout pass rates. If holdout falls while train rises, the edits are
overfitting; revert to the last checkpoint where both rose.

## Scoring

A case's score is the share of deterministic checks passed (`grade.json`). The judge's
rubric items are reported separately as PASS counts. Report both, by split. Runs are
noisy: before calling an edit a regression, rerun the case once.
