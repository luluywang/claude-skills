---
name: econwriter
description: |
  Rewrites economics prose into publication-grade Top-5 Econ / Top-3 Finance style with the
  fine-tuned EconWriter v13 model. Sends the LaTeX draft directly, checks numbers, citations
  and LaTeX in code, then the host agent audits the meaning against the source. Can also draft
  prose from research notes. Activate when the user invokes '/econwriter', asks to "rewrite
  with EconWriter", or asks to "humanize/de-AI this econ prose with EconWriter".
---

# EconWriter

```
SKILL_DIR = path to this skill directory (resolve at runtime; e.g. ~/.claude/skills/econwriter)
```

## Commands

```
/econwriter rewrite <file>[:start-end|"Section"] [--apply]    (default)
/econwriter draft <file> ["Section"] --notes <notes_or_file> [--apply]
/econwriter models
```

`rewrite` uses the v13 model at temperature 0.3. `draft` uses the older v12 model at 0.7, because
v13 was trained only to rewrite drafts. Both sample 4 candidates. Settings are in `config.json`.

## Rules

- Run the backend only through `bash {SKILL_DIR}/scripts/run_econwriter.sh`. Set `ECONWRITER_PYTHON` to override Python.
- Never create a Python environment inside the paper's folder or Dropbox.
- Never run Pangram unless the user asks for `/pangram`.
- The text is sent to Tinker (Thinking Machines) for sampling.

## Rewrite

### 1. Choose the chunks

Read the file. Pick line ranges that hold only prose: one to four adjacent paragraphs, about 50 to
600 words. Leave out headings, figures and tables (the script refuses them). Displayed equations
inside a paragraph are fine. For pasted text, write it to a temporary `.tex` file first.

```bash
bash {SKILL_DIR}/scripts/run_econwriter.sh rewrite paper.tex --lines 40-43 45-52 \
  --journal AER --voice coauthored
```

- `--voice` is `solo` (I/my) or `coauthored` (we/our). Take it from the paper.
- `--journal` is one of AER, Econometrica, JPE, QJE, REStud, JF, JFE, RFS.
- `--dry-run` prints the prompts without calling the model.

Send the LaTeX as it is. Do not turn the draft into bullets or replace citation keys. The script
joins wrapped lines, removes `%` comments and lists each one with the words before it.

### 2. Read what comes back

Each chunk shows the source and 4 candidates, best first. Each candidate lists failed checks
(numbers, citations, voice, truncation), `latex lost` and `latex added` (citation and reference
keys, math, macros, footnotes), and repeated phrases.

### 3. Audit the meaning (mandatory)

The checks cannot see meaning. On 582 test drafts at temperature 0.3, 98.5% passed the number and
citation check, yet a separate judge confirmed a meaning error in 8.6%. Compare the best candidate with the
source **sentence by sentence, untruncated**, and look for:

- **Changed strength:** "leaves much of the pattern unexplained" became "does not explain much of the pattern".
- **Dropped claims:** the topic sentence "Most private spells end within two weeks" disappeared.
- **Narrowed or widened scope:** "an opportunity for product k" became "an opportunity to switch product k".
- **Reversed direction, swapped variables, invented causes, lost hedges or lost named concepts.**

If the best candidate has a problem, take another candidate's sentence or restore the source's
wording for that sentence. Do not re-polish sentences that are correct: that puts your own style
back in.

### 4. Return it to the file

- Put every `%` comment back beside the number or sentence it documents. Break the line after each
  comment, so that it hides no prose.
- Match the file's line style (one sentence per line, or one line per paragraph).
- Check that no citation key, reference, label, macro or comment is missing.
- Show a paragraph-by-paragraph diff. Name every meaning fix you made and every check that still
  fails. Write to the file only if the user passed `--apply` or approves.

## Draft from notes

Write a job file outside Dropbox with the Write tool, then run
`bash {SKILL_DIR}/scripts/run_econwriter.sh draft /tmp/econwriter_job.json`.

```json
{
  "paper_brief": {
    "journal": "AER", "author_voice": "coauthored", "section_type": "results",
    "question": "one sentence, no numbers", "setting": "one sentence, no numbers",
    "mechanism": "one sentence, no numbers"
  },
  "chunks": [
    {"id": "p1", "level": "paragraph", "section_path": "Results > Baseline", "target_words": 120,
     "prev_tail": "last sentence or two before this paragraph",
     "content": "- Table 1 col. (1): -4.2% investment after a 1 SD shock (Smith, 2020)."}
  ]
}
```

- `section_type`: intro, model, data, empirical, results, robustness, discussion or conclusion.
- `level`: `paragraph` (60 to 180 words) or `subsection` (2 to 3 paragraphs, 150 to 380 words, with `para_count`).
- Leave the paper's title and year out of `paper_brief`.
- Write citations and references as plain text ("Smith (2020)", "Table 1"), and put the LaTeX keys back afterwards.

Audit the result against the notes as in step 3, and delete every claim the notes do not contain.
The drafting model adds facts that pass the checks: from notes on Walmart's card transfer it wrote that
"Capital One did not have a large presence in the Walmart consumer segment", which the notes never say.
