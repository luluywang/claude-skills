# EconWriter Skill

Self-contained economics paper rewriting and drafting skill powered by the fine-tuned `V12_ListwiseRL` Inkling-2-Mini Tinker model (`100%` Human Verdict on Pangram across the `v12` held-out test suite).

## Setup (One-Time per Machine)

1. **Install the skill** from `~/Research_Local/skills`:
   ```bash
   cd ~/Research_Local/skills && ./install.sh econwriter
   ```
2. **Create a Python environment outside Dropbox** with `tinker` and `tml-renderers`:
   ```bash
   uv venv ~/econwriter-env
   uv pip install --python ~/econwriter-env/bin/python tinker tml-renderers
   ```
   *(If you use a different path, export `ECONWRITER_PYTHON=/path/to/python`.)*
3. **Configure your Tinker API key** (must belong to an org/account with access to the checkpoint URIs in `config.json`):
   - Either export `TINKER_API_KEY=...`, or
   - Put the raw key in `~/Research_Local/skills/econwriter/tinker.api` (gitignored via `*.api` in `.gitignore`).

## Verify

```bash
bash ~/.claude/skills/econwriter/scripts/run_econwriter.sh --list-models
bash ~/.claude/skills/econwriter/scripts/run_econwriter.sh \
  --mode notes --journal AER --voice coauthored --level paragraph \
  --input-file <(echo "- Table 1 col. (1): +2.5% effect (Smith, 2020).") \
  --dry-run
```
