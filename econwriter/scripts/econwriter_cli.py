#!/usr/bin/env python3
"""Self-contained Tinker Best-of-N CLI for the /econwriter skill."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
CONFIG_PATH = SKILL_DIR / "config.json"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from econwriter_core import (  # noqa: E402
    WRITER_SYSTEM_PROMPT,
    check_author_voice_violation,
    check_citation_surname_hallucinations,
    check_dataset_acronym_hallucinations,
    check_eligibility,
    count_repeated_ngrams,
    extract_inkling_assistant_text,
    format_paper_brief,
    format_target_length,
    get_inkling2_renderer,
    max_tokens_for_prompt,
    render_completion_input,
    score_fidelity,
    stop_tokens,
)


def load_skill_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _read_dotenv_key(env_path: Path, var_name: str = "TINKER_API_KEY") -> str:
    if not env_path.is_file():
        return ""
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        if k.strip() == var_name:
            val = v.strip().strip('"').strip("'")
            if val:
                return val
    return ""


def resolve_api_key(cli_key: str | None = None) -> str:
    if cli_key and cli_key.strip():
        return cli_key.strip()
    if os.environ.get("TINKER_API_KEY", "").strip():
        return os.environ["TINKER_API_KEY"].strip()
    key_file_env = os.environ.get("TINKER_API_KEY_FILE", "").strip()
    candidates = [
        Path(key_file_env).expanduser() if key_file_env else None,
        SKILL_DIR / "tinker.api",
        Path.home() / "Research_Local" / "skills" / "econwriter" / "tinker.api",
    ]
    for cand in candidates:
        if cand is not None and cand.is_file():
            val = cand.read_text(encoding="utf-8").strip()
            if val:
                return val
    env_val = _read_dotenv_key(Path.home() / "Research_Local" / "EconWriter" / ".env")
    if env_val:
        return env_val
    raise SystemExit(
        "No Tinker API key found. Set TINKER_API_KEY, pass --api-key, or put the key in "
        f"{Path.home() / 'Research_Local' / 'skills' / 'econwriter' / 'tinker.api'}."
    )


def resolve_model_uri(model_arg: str | None, cfg: dict[str, Any]) -> tuple[str, str]:
    name = (model_arg or cfg.get("default_model") or "listwise_rl_v12").strip()
    if name.startswith("tinker://"):
        return name, name
    models = cfg.get("models") or {}
    if name not in models:
        raise ValueError(f"Unknown model {name!r}; available: {', '.join(sorted(models))}")
    return name, str(models[name])


def build_chunk_prompt(paper_brief: dict[str, Any], chunk: dict[str, Any]) -> tuple[str, list[str]]:
    """Build exact v12-style user prompt for one chunk plus any scope warnings."""
    brief_dict = {
        "question": str(paper_brief.get("question") or "").strip(),
        "setting": str(paper_brief.get("setting") or "").strip(),
        "mechanism": str(paper_brief.get("mechanism") or "").strip(),
    }
    brief_str = format_paper_brief(
        journal=str(paper_brief.get("journal") or "AER").strip(),
        author_voice=str(paper_brief.get("author_voice") or "coauthored").strip().lower(),
        brief_dict=brief_dict,
        section_type=str(paper_brief.get("section_type") or "results").strip().lower(),
    )
    parts = [f"Paper Brief:\n{brief_str}"]

    section_path = str(chunk.get("section_path") or "").strip()
    if section_path:
        parts.append(f"Section Path: {section_path}")

    prev_tail = str(chunk.get("prev_tail") or "").strip()
    if prev_tail:
        parts.append(f"Preceding context: {prev_tail}")

    level = str(chunk.get("level") or "paragraph").strip().lower()
    target_words = int(chunk.get("target_words") or 130)
    para_count = int(chunk.get("para_count") or (1 if level == "paragraph" else 2))
    parts.append(f"Target length: {format_target_length(level, target_words, para_count)}")

    mode = str(chunk.get("mode") or "notes").strip().lower()
    content = str(chunk.get("content") or "").strip()
    if mode == "copyedit":
        parts.append(f"Rough draft to tighten and copyedit:\n{content}")
        parts.append(
            "Copyedit and tighten this rough draft into publication-grade economics prose. "
            "Preserve every empirical number, citation, and economic claim accurately; do not invent facts."
        )
    else:
        parts.append(f"Assignment & evidence:\n{content}")
        synth_cue = (
            " Motivate each test or step from the Paper Brief's economic question and explain why the result follows "
            "economically, using only facts supported by the prompt."
            if level == "subsection"
            else ""
        )
        parts.append(f"Write the {level} in publication-grade economics prose.{synth_cue}")

    warnings: list[str] = []
    if level == "section" or target_words > 450:
        warnings.append(
            "V12_ListwiseRL performs best on L1/L2 chunks (<= 380 words); consider splitting long sections into smaller chunks."
        )
    return "\n\n".join(parts), warnings


def score_candidate(
    *,
    text: str,
    ended_with_eos: bool,
    ex: dict[str, Any],
    source_reference: str,
    author_voice: str,
) -> dict[str, Any]:
    """Score one generated candidate using v12 deterministic fidelity guards."""
    clean = (text or "").strip()
    prompt_text = str(ex["messages"][1]["content"])
    fid_f1, num_recall, halluc_count, cite_recall = score_fidelity(prompt_text, source_reference, clean)
    surname_hallucs = check_citation_surname_hallucinations(prompt_text, clean)
    dataset_hallucs = check_dataset_acronym_hallucinations(prompt_text, clean)
    voice_viol = check_author_voice_violation(author_voice, clean)
    target_words = max(1, int(ex.get("target_words") or 130))
    tight_pass, reasons = check_eligibility(
        level=str(ex.get("level") or "paragraph"),
        target_words=target_words,
        candidate_text=clean,
        ended_with_eos=ended_with_eos,
        num_recall=num_recall,
        halluc_count=halluc_count,
        cite_recall=cite_recall,
        surname_hallucs=surname_hallucs,
        dataset_hallucs=dataset_hallucs,
        voice_violation=voice_viol,
    )
    words = len(clean.split())
    return {
        "text": clean,
        "words": words,
        "target_words": target_words,
        "length_ratio": round(words / target_words, 3),
        "ended_with_eos": ended_with_eos,
        "tight_pass": tight_pass,
        "tight_fail_reasons": reasons,
        "fid_f1": round(fid_f1, 4),
        "num_recall": round(num_recall, 4),
        "cite_recall": round(cite_recall, 4),
        "halluc_count": halluc_count,
        "surname_hallucs": surname_hallucs,
        "dataset_hallucs": dataset_hallucs,
        "voice_violation": voice_viol,
        "repeated_6grams": count_repeated_ngrams(clean, n=6),
    }


def rank_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort candidates best-first by fidelity, EOS, non-repetition, recall, and target length fit."""
    return sorted(
        candidates,
        key=lambda c: (
            bool(c["tight_pass"]),
            c["halluc_count"] == 0,
            len(c["surname_hallucs"]) == 0,
            len(c["dataset_hallucs"]) == 0,
            not bool(c["voice_violation"]),
            bool(c["ended_with_eos"]),
            c["repeated_6grams"] == 0,
            round(float(c["num_recall"]), 4),
            round(float(c["cite_recall"]), 4),
            -abs((c["words"] / max(1, int(c["target_words"]))) - 1.0),
        ),
        reverse=True,
    )


def _load_job_from_args(args: argparse.Namespace) -> dict[str, Any]:
    if args.job_json:
        raw = sys.stdin.read() if args.job_json == "-" else Path(args.job_json).read_text(encoding="utf-8")
        return json.loads(raw)

    if not args.input_file:
        raise ValueError("Provide either --job-json or --input-file.")
    content = sys.stdin.read() if args.input_file == "-" else Path(args.input_file).read_text(encoding="utf-8")
    source_ref = Path(args.source_file).read_text(encoding="utf-8") if args.source_file else content
    return {
        "paper_brief": {
            "journal": args.journal,
            "author_voice": args.voice,
            "question": args.question,
            "setting": args.setting,
            "mechanism": args.mechanism,
            "section_type": args.section_type,
        },
        "chunks": [
            {
                "id": "chunk_0",
                "mode": args.mode,
                "level": args.level,
                "section_path": args.section_path,
                "prev_tail": args.prev_tail,
                "target_words": args.target_words or max(60, len(content.split())),
                "para_count": args.para_count or (1 if args.level == "paragraph" else 2),
                "content": content,
                "source_reference": source_ref,
            }
        ],
    }


def run_job(
    job: dict[str, Any],
    *,
    model_arg: str | None = None,
    n_samples: int = 4,
    temperature: float = 0.7,
    dry_run: bool = False,
    api_key: str | None = None,
) -> dict[str, Any]:
    cfg = load_skill_config()
    model_name, sampler_uri = resolve_model_uri(model_arg, cfg)
    base_model = str(cfg["base_model"])
    paper_brief = job.get("paper_brief") or {}
    author_voice = str(paper_brief.get("author_voice") or "coauthored").strip().lower()
    chunks = job.get("chunks") or []

    prepared: list[dict[str, Any]] = []
    for idx, ch in enumerate(chunks):
        cid = str(ch.get("id") or f"chunk_{idx}")
        user_prompt, warnings = build_chunk_prompt(paper_brief, ch)
        level = str(ch.get("level") or "paragraph").strip().lower()
        target_words = int(ch.get("target_words") or 130)
        ex = {
            "example_id": cid,
            "level": level,
            "target_words": target_words,
            "author_voice": author_voice,
            "messages": [
                {"role": "system", "content": WRITER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        }
        m_toks = max_tokens_for_prompt(level, target_words, 600)
        prepared.append(
            {
                "id": cid,
                "ex": ex,
                "user_prompt": user_prompt,
                "warnings": warnings,
                "max_tokens": m_toks,
                "source_reference": str(ch.get("source_reference") or ch.get("content") or "").strip(),
            }
        )

    if dry_run:
        return {
            "model": model_name,
            "sampler_uri": sampler_uri,
            "dry_run": True,
            "n_samples": n_samples,
            "temperature": temperature,
            "results": [
                {
                    "id": p["id"],
                    "max_tokens": p["max_tokens"],
                    "user_prompt": p["user_prompt"],
                    "warnings": p["warnings"],
                }
                for p in prepared
            ],
        }

    os.environ["TINKER_API_KEY"] = resolve_api_key(api_key)
    import tinker
    from tinker import types

    renderer = get_inkling2_renderer()
    stop_list = stop_tokens(renderer)
    stop_set = set(stop_list)
    sc = tinker.ServiceClient()
    samp_client = sc.create_sampling_client(model_path=sampler_uri)

    futs = [
        (
            p,
            samp_client.sample(
                prompt=render_completion_input(renderer, p["ex"]["messages"], base_model),
                num_samples=n_samples,
                sampling_params=types.SamplingParams(
                    max_tokens=p["max_tokens"],
                    temperature=temperature,
                    stop=stop_list,
                ),
            ),
        )
        for p in prepared
    ]

    results: list[dict[str, Any]] = []
    for p, fut in futs:
        res = fut.result()
        scored_cands: list[dict[str, Any]] = []
        for seq in res.sequences or []:
            c_toks = list(seq.tokens)
            txt = extract_inkling_assistant_text(renderer.tokenizer.decode(c_toks), preserve_paragraphs=True)
            ended_with_eos = bool(c_toks) and ((c_toks[-1] in stop_set) or (len(c_toks) < p["max_tokens"]))
            scored_cands.append(
                score_candidate(
                    text=txt,
                    ended_with_eos=ended_with_eos,
                    ex=p["ex"],
                    source_reference=p["source_reference"],
                    author_voice=author_voice,
                )
            )
        ranked = rank_candidates(scored_cands)
        results.append(
            {
                "id": p["id"],
                "best": ranked[0] if ranked else None,
                "candidates": ranked,
                "warnings": p["warnings"],
            }
        )

    return {
        "model": model_name,
        "sampler_uri": sampler_uri,
        "dry_run": False,
        "n_samples": n_samples,
        "temperature": temperature,
        "results": results,
    }


def main() -> None:
    cfg = load_skill_config()
    ap = argparse.ArgumentParser(description="EconWriter Tinker Best-of-N CLI")
    ap.add_argument("--list-models", action="store_true", help="List configured model checkpoints and exit")
    ap.add_argument("--job-json", help="Batch job JSON path (or '-' for stdin)")
    ap.add_argument("--mode", choices=["notes", "copyedit"], default="notes")
    ap.add_argument("--journal", default="AER")
    ap.add_argument("--voice", choices=["solo", "coauthored", "neutral"], default="coauthored")
    ap.add_argument("--level", choices=["paragraph", "subsection", "section"], default="paragraph")
    ap.add_argument("--section-path", default="")
    ap.add_argument("--question", default="")
    ap.add_argument("--setting", default="")
    ap.add_argument("--mechanism", default="")
    ap.add_argument("--section-type", default="results")
    ap.add_argument("--prev-tail", default="")
    ap.add_argument("--target-words", type=int, default=0)
    ap.add_argument("--para-count", type=int, default=0)
    ap.add_argument("--input-file", help="Input text file (or '-' for stdin) for single-chunk mode")
    ap.add_argument("--source-file", help="Optional original source text for fidelity checking")
    ap.add_argument("--model", default=cfg.get("default_model", "listwise_rl_v12"))
    ap.add_argument("--n", type=int, default=int(cfg.get("default_n_samples", 4)))
    ap.add_argument("--temperature", type=float, default=float(cfg.get("default_temperature", 0.7)))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--api-key", help="Tinker API key (overrides env and tinker.api)")
    ap.add_argument("--out-json", help="Optional path to write JSON output")
    args = ap.parse_args()

    if args.list_models:
        print(json.dumps({"default_model": cfg.get("default_model"), "models": cfg.get("models")}, indent=2))
        return

    job = _load_job_from_args(args)
    out = run_job(
        job,
        model_arg=args.model,
        n_samples=args.n,
        temperature=args.temperature,
        dry_run=args.dry_run,
        api_key=args.api_key,
    )
    rendered = json.dumps(out, indent=2, ensure_ascii=False)
    if args.out_json:
        Path(args.out_json).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
