# EconWriter skill

Rewrites economics prose with the fine-tuned EconWriter v13 model (`econwriter_sft_v13_bracefix_mini`,
temperature 0.3) and drafts from notes with the older v12 model. Both run on Tinker.

Test results for v13 at temperature 0.3, from the EconWriter repo (`data/intermediate_data/evaluation/`):

| Check | Result | Source |
|---|---|---|
| Pangram human verdict | 44 of 44 outputs | `v13_bracefix_test/pangram_t03.csv` |
| Number and citation check | 98.5% of 582 outputs | `v13_bracefix_test/V13_BraceFix_SFT_T03/` |
| Meaning error confirmed by the judge | 8.6% of outputs | `meaning_judge_pilot_20261215/full582.jsonl` |

## Setup (once per machine)

1. Install: `cd ~/Research_Local/skills && ./install.sh econwriter`
2. Create a Python environment outside Dropbox, or set `ECONWRITER_PYTHON` to an existing one:
   ```bash
   uv venv ~/econwriter-env
   uv pip install --python ~/econwriter-env/bin/python tinker tml-renderers
   ```
3. Export `TINKER_API_KEY`, or put the key in `~/Research_Local/skills/econwriter/tinker.api` (git-ignored).
   The key's account must have access to the checkpoints in `config.json`.

## Verify

```bash
bash ~/.claude/skills/econwriter/scripts/run_econwriter.sh models
bash ~/.claude/skills/econwriter/scripts/run_econwriter.sh rewrite paper.tex --lines 40-43 --voice coauthored --dry-run
```

Tests: `tests/test_econwriter_skill.py` in the EconWriter repo, run against the installed copy.
