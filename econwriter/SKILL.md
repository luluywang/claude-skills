---
name: econwriter
description: |
  Standalone economics paper rewriting & drafting skill powered by the fine-tuned
  V12_ListwiseRL Inkling-2-Mini model (100% Human Verdict on Pangram) in a 3-stage
  hybrid pipeline: host agent plans & extracts -> Tinker Best-of-4 renders with
  deterministic fidelity gating -> host agent semantically audits and restores LaTeX.
  Activate when the user invokes '/econwriter', asks to "rewrite with EconWriter",
  or asks to "humanize/de-AI this econ prose with EconWriter".
---

# EconWriter Skill

Rewrites or drafts publication-grade Top-5 Economics / Top-3 Finance prose using the fine-tuned `V12_ListwiseRL` Tinker checkpoint (`listwise_rl_v12` in `config.json`) wrapped in a 3-stage hybrid pipeline so human cadence comes from `V12_ListwiseRL` while LaTeX hygiene, chunking, and semantic auditing are handled by the host agent.

```
SKILL_DIR = path to this skill directory (resolve at runtime; e.g. ~/.claude/skills/econwriter)
```

## Commands

```
/econwriter rewrite <file>[:start-end|"Section"] [--apply] [--model <name>]
    Default mode. Distills draft chunks into v12 evidence bullets (breaking AI sentence
    cadence), generates Best-of-4 candidates via Tinker, runs semantic audit + LaTeX
    re-hydration, and shows a paragraph-by-paragraph diff (or applies with --apply).

/econwriter copyedit <file>[:start-end|"Section"] [--apply] [--model <name>]
    Direct copyedit crutch mode. Passes the cleaned draft text straight to Tinker
    Best-of-4 without bullet distillation, then runs semantic audit + diff.

/econwriter draft <file> ["Section"] --notes <notes_or_file> [--apply]
    Drafts new prose from research notes/bullets into publication-grade economics prose.

/econwriter models
    Prints configured Tinker checkpoints from config.json (--list-models).
```

## Runtime & Environment Rules

- Always execute the Tinker backend using the portable launcher:
  ```bash
  bash {SKILL_DIR}/scripts/run_econwriter.sh ...
  ```
  (Use `ECONWRITER_PYTHON=/path/to/python` to override Python outside Dropbox.)
- **NEVER** create a `.venv`, `uv`, or conda environment inside the user's paper directory or Dropbox.
- **NEVER** invoke Pangram automatically during `/econwriter`; only run Pangram if the user explicitly asks for `/pangram`.

## 3-Stage Hybrid Workflow (Mandatory)

### Stage 1 — Plan, Inventory & Chunk (Host Agent)

1. **LaTeX Inventory (for `.tex` files):** Before touching anything, run:
   ```bash
   python3 {SKILL_DIR}/scripts/latex_shield.py inventory <file> [--start-line S --end-line E]
   ```
   Record every citation key (`\cite*`), cross-reference (`\ref`, `\eqref`, `\autoref`, `\cref`), `\label{}`, and `%` comment line.
2. **Paper Brief (Zero Numbers, No Title/Year):** Read the paper's abstract/intro once and construct `paper_brief`:
   - `journal`: `AER`, `Econometrica`, `JPE`, `QJE`, `REStud`, `JF`, `JFE`, or `RFS`
   - `author_voice`: `solo` (`I`/`my`) or `coauthored` (`we`/`our`)
   - `question`: 1 concise sentence (no numbers)
   - `setting`: 1 concise sentence (no numbers)
   - `mechanism`: 1 concise sentence (no numbers; omitted automatically on `intro`/`conclusion`)
   - `section_type`: `intro`, `model`, `data`, `empirical`, `results`, `robustness`, `discussion`, or `conclusion`
   - Never include the paper's title or publication year inside `paper_brief`.
3. **Chunk at L1/L2 Scale:** Never send a full `L3` section (`> 450` words) in one call. Split long text into:
   - `L1` (`level: "paragraph"`): 1 paragraph, `~60–180` words, or
   - `L2` (`level: "subsection"`): 2–3 closely linked paragraphs, `~150–380` words.
   Pass `prev_tail` (the final 1–2 sentences of the preceding paragraph) for smooth transitions across adjacent chunks.
4. **Prepare Chunk `content`:**
   - **`rewrite` mode (default):** Distill each chunk into telegraphic `v12`-style evidence bullets (`Assignment & evidence` style): preserve 100% of numbers, signs, table/column/equation/section labels, cited author surnames + years, and key economic intuition beats, while stripping AI-sounding framing and prose cadence. Strip raw LaTeX commands (`\citet{smith2020}` → `Smith (2020)`, `Table~\ref{tab:main}` → `Table 1`) into readable inline text for the model, keeping a mapping to restore exact LaTeX keys in Stage 3. Put the **original prose** in `source_reference` so the fidelity gate checks recall against the full original text.
   - **`copyedit` mode:** Set `"mode": "copyedit"` and pass the draft chunk with LaTeX citations/refs normalized to plain author-year / label form, keeping the original prose in `source_reference`.
   - **`draft` mode:** Set `"mode": "notes"` and pass the user's bulleted notes/exhibits as `content`.

### Stage 2 — Tinker Best-of-4 Generation + Deterministic Gate

Write a temporary job JSON (e.g. under `/tmp/econwriter_job.json`, never inside Dropbox) and invoke:
```bash
bash {SKILL_DIR}/scripts/run_econwriter.sh --job-json /tmp/econwriter_job.json --n 4
```
The CLI samples 4 candidates per chunk in one Tinker batch, scores each against `V12` deterministic fidelity guards (`tight_pass`, `halluc_count`, `surname_hallucs`, `dataset_hallucs`, `voice_violation`, `ended_with_eos`, `repeated_6grams`, `num_recall`, `cite_recall`, and target length fit), and returns ranked JSON with `best` and all `candidates`.

### Stage 3 — Semantic Audit & LaTeX Re-hydration (Host Agent)

Read every selected `best.text` **untruncated** against the original draft (or notes) and the Stage 1 LaTeX inventory:
1. **Check for semantic flips** that regex checks cannot catch: reversed direction/distance (`distant` vs `close`, `increase` vs `decrease`), mislabeled variables/columns (`WW index` vs `leverage`), or invented formalisms (`Proposition` / inequalities not in source).
2. **Check for self-repetition** (`repeated_6grams > 0` or repeated clauses) and check `tight_pass` / `tight_fail_reasons`. If `best` has a slip, inspect `candidates[1..3]` for a clean alternative or fix surgically.
3. **Restore LaTeX & Comments:** Re-insert exact `\citet{}`/`\citep{}` keys, `\ref{}`/`\eqref{}`, `\label{}`, math macros, and `%` comment lines from the Stage 1 inventory. Verify 100% of inventoried keys, refs, labels, and `%` comments are accounted for.
4. **Show Diff & Wait for Approval:** Present a clean paragraph-by-paragraph diff and highlight any `tight_pass == false` warning or manual semantic fix. Only write changes to disk if `--apply` was passed or the user approves.
