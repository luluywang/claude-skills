---
name: analysis_standards
description: Shared reference for the empirical analysis skills (regmonkey, structural). Holds the common workflow, the results.json format, and the analysis memo format. Not invoked directly — read by those skills.
---

# Analysis Standards Reference

This folder is a reference library, not a workflow. `/regmonkey` (reduced-form designs) and
`/structural` (structural estimation) read these files so that both skills plan, check, and
report the same way. When a rule here changes, both skills change with it.

| File | Purpose |
|------|---------|
| `workflow.md` | The five phases every analysis goes through: plan, data audit, estimate, diagnostics gate, memo. The folder layout. The compute budget. |
| `results_contract.md` | The `results.json` file each analysis writes: main estimate, the naive comparison, diagnostics, flags, verdict. The evals grade this file. |
| `memo.md` | The analysis memo: section order, what each section must contain, the claim audit. |

Prose in memos also follows `~/.claude/skills/writing_standards/voice_spec.md` (lead with
the verdict, commit to a sign) and the user's plain-English rules in `~/.claude/CLAUDE.md`.
