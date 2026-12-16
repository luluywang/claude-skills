#!/usr/bin/env python3
"""Tinker backend for /econwriter: rewrite prose from a file (v13) or draft from notes (v12)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
CONFIG_PATH = SKILL_DIR / "config.json"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from econwriter_core import (  # noqa: E402
    REWRITE_SYSTEM_PROMPT,
    WRITER_SYSTEM_PROMPT,
    build_rewrite_user_prompt,
    check_author_voice_violation,
    check_citation_surname_hallucinations,
    check_dataset_acronym_hallucinations,
    check_eligibility,
    count_repeated_ngrams,
    extract_inkling_assistant_text,
    format_paper_brief,
    format_target_length,
    get_inkling2_renderer,
    latex_items,
    max_tokens_for_prompt,
    render_completion_input,
    score_fidelity,
    stop_tokens,
    strip_comments,
)

JOURNALS = ["AER", "Econometrica", "JPE", "QJE", "REStud", "JF", "JFE", "RFS"]
NOT_PROSE_RE = re.compile(r"\\(?:(?:sub)*section\b|(?:begin|end)\{(?:document|figure|table|tabular)\*?\})")
MAX_REWRITE_WORDS = 600  # 95th percentile of the v13 training subsections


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


def resolve_api_key() -> str:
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
        "No Tinker API key found. Set TINKER_API_KEY or put the key in "
        f"{Path.home() / 'Research_Local' / 'skills' / 'econwriter' / 'tinker.api'}."
    )


def build_draft_prompt(paper_brief: dict[str, Any], chunk: dict[str, Any]) -> tuple[str, list[str]]:
    """Build the exact v12 prompt for drafting one chunk from notes, plus any scope warnings."""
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

    parts.append(f"Assignment & evidence:\n{str(chunk.get('content') or '').strip()}")
    synth_cue = (
        " Motivate each test or step from the Paper Brief's economic question and explain why the result follows "
        "economically, using only facts supported by the prompt."
        if level == "subsection"
        else ""
    )
    parts.append(f"Write the {level} in publication-grade economics prose.{synth_cue}")

    warnings: list[str] = []
    if level == "section" or target_words > 450:
        warnings.append("The drafting model works best on chunks of up to 380 words; split this one.")
    return "\n\n".join(parts), warnings


def score_candidate(
    *,
    text: str,
    ended_with_eos: bool,
    prompt_text: str,
    source: str,
    level: str,
    target_words: int,
    author_voice: str,
) -> dict[str, Any]:
    """Run the number, citation, voice and LaTeX checks on one candidate."""
    clean = (text or "").strip()
    fid_f1, num_recall, halluc_count, cite_recall = score_fidelity(prompt_text, source, clean)
    surname_hallucs = check_citation_surname_hallucinations(prompt_text, clean)
    dataset_hallucs = check_dataset_acronym_hallucinations(prompt_text, clean)
    voice_viol = check_author_voice_violation(author_voice, clean) and not check_author_voice_violation(author_voice, source)
    want, got = latex_items(source), latex_items(clean)
    tight_pass, reasons = check_eligibility(
        level=level,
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
        "latex_lost": sorted((want - got).elements()),
        "latex_added": sorted((got - want).elements()),
        "repeated_6grams": max(0, count_repeated_ngrams(clean, n=6) - count_repeated_ngrams(source, n=6)),
    }


def rank_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort candidates best-first by fidelity, LaTeX kept, EOS, non-repetition, recall, and length fit."""
    return sorted(
        candidates,
        key=lambda c: (
            bool(c["tight_pass"]),
            c["halluc_count"] == 0,
            len(c["surname_hallucs"]) == 0,
            len(c["dataset_hallucs"]) == 0,
            not bool(c["voice_violation"]),
            -len(c["latex_lost"]) - len(c["latex_added"]),
            bool(c["ended_with_eos"]),
            c["repeated_6grams"] == 0,
            round(float(c["num_recall"]), 4),
            round(float(c["cite_recall"]), 4),
            -abs((c["words"] / max(1, int(c["target_words"]))) - 1.0),
        ),
        reverse=True,
    )


def prepare_rewrite(path: Path, ranges: list[str], journal: str, author_voice: str) -> list[dict[str, Any]]:
    """Read each line range from the file and build one v13 prompt per range."""
    lines = path.read_text(encoding="utf-8").splitlines()
    prepared: list[dict[str, Any]] = []
    for rng in ranges or [f"1-{len(lines)}"]:
        first, _, last = rng.partition("-")
        start, end = int(first), int(last or first)
        if not 1 <= start <= end <= len(lines):
            raise SystemExit(f"Lines {rng} are outside {path} (1-{len(lines)}).")
        draft, comments = strip_comments(lines[start - 1 : end], start)
        words = len(draft.split())
        if not words:
            raise SystemExit(f"Lines {rng} hold no prose.")
        if found := NOT_PROSE_RE.search(draft):
            raise SystemExit(f"Lines {rng} contain {found.group(0)}; choose ranges without headings, figures or tables.")
        level = "subsection" if "\n\n" in draft else "paragraph"
        prepared.append(
            {
                "id": f"lines {rng}",
                "system": REWRITE_SYSTEM_PROMPT,
                "user": build_rewrite_user_prompt(draft, level=level, journal=journal, author_voice=author_voice),
                "source": draft,
                "level": level,
                "target_words": words,
                "max_tokens": max(600, len(draft) // 2),
                "comments": comments,
                "warnings": [f"{words} words; split chunks over {MAX_REWRITE_WORDS}."] if words > MAX_REWRITE_WORDS else [],
            }
        )
    return prepared


def prepare_draft(job: dict[str, Any]) -> list[dict[str, Any]]:
    """Build one v12 prompt per chunk of notes."""
    brief = job.get("paper_brief") or {}
    prepared: list[dict[str, Any]] = []
    for idx, ch in enumerate(job["chunks"]):
        user, warnings = build_draft_prompt(brief, ch)
        level = str(ch.get("level") or "paragraph").strip().lower()
        target_words = int(ch.get("target_words") or 130)
        prepared.append(
            {
                "id": str(ch.get("id") or f"chunk_{idx}"),
                "system": WRITER_SYSTEM_PROMPT,
                "user": user,
                "source": str(ch["content"]).strip(),
                "level": level,
                "target_words": target_words,
                "max_tokens": max_tokens_for_prompt(level, target_words, 600),
                "comments": [],
                "warnings": warnings,
            }
        )
    return prepared


def sample(prepared: list[dict[str, Any]], mode_cfg: dict[str, Any], cfg: dict[str, Any], author_voice: str) -> None:
    """Sample candidates for every prepared chunk and attach them, ranked best first."""
    os.environ["TINKER_API_KEY"] = resolve_api_key()
    import tinker
    from tinker import types

    renderer = get_inkling2_renderer()
    stop_list = stop_tokens(renderer)
    client = tinker.ServiceClient().create_sampling_client(model_path=mode_cfg["sampler"]).result()
    futures = [
        client.sample(
            prompt=render_completion_input(
                renderer,
                [{"role": "system", "content": p["system"]}, {"role": "user", "content": p["user"]}],
                cfg["base_model"],
            ),
            num_samples=cfg["n_samples"],
            sampling_params=types.SamplingParams(
                max_tokens=p["max_tokens"], temperature=mode_cfg["temperature"], stop=stop_list
            ),
        )
        for p in prepared
    ]
    for p, fut in zip(prepared, futures):
        candidates = []
        for seq in fut.result().sequences:
            toks = list(seq.tokens)
            candidates.append(
                score_candidate(
                    text=extract_inkling_assistant_text(renderer.tokenizer.decode(toks)),
                    ended_with_eos=bool(toks) and (toks[-1] in stop_list or len(toks) < p["max_tokens"]),
                    prompt_text=p["user"],
                    source=p["source"],
                    level=p["level"],
                    target_words=p["target_words"],
                    author_voice=author_voice,
                )
            )
        p["candidates"] = rank_candidates(candidates)


def render_text(prepared: list[dict[str, Any]]) -> str:
    """Show every chunk as plain text, so LaTeX backslashes are never JSON-escaped."""
    out: list[str] = []
    for p in prepared:
        out.append(f"##### {p['id']} ({p['level']}, {p['target_words']} words)")
        out += [f"WARNING: {w}" for w in p["warnings"]]
        out += [f"COMMENT line {c['line']}, after \"{c['after']}\": {c['text']}" for c in p["comments"]]
        if "candidates" not in p:
            out.append(f"--- PROMPT\n{p['user']}")
            continue
        out.append(f"--- SOURCE\n{p['source']}")
        for i, c in enumerate(p["candidates"], start=1):
            checks = [f"fails: {', '.join(c['tight_fail_reasons'])}"] if c["tight_fail_reasons"] else ["passes checks"]
            checks += [f"{k.replace('_', ' ')}: {' '.join(c[k])}" for k in ("latex_lost", "latex_added") if c[k]]
            if c["repeated_6grams"]:
                checks.append(f"repeated phrases: {c['repeated_6grams']}")
            out.append(f"--- CANDIDATE {i} ({c['words']} words; {'; '.join(checks)})\n{c['text']}")
    return "\n".join(out)


def main() -> None:
    cfg = load_skill_config()
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="mode", required=True)
    rw = sub.add_parser("rewrite", help="Rewrite prose from a .tex, .md or .txt file")
    rw.add_argument("file", type=Path)
    rw.add_argument("--lines", nargs="+", default=[], help="Line ranges, one chunk each, e.g. 40-43 45-52 (default: whole file)")
    rw.add_argument("--journal", choices=JOURNALS, default="AER")
    rw.add_argument("--voice", choices=["solo", "coauthored"], required=True)
    dr = sub.add_parser("draft", help="Draft prose from notes")
    dr.add_argument("job_json", type=Path)
    for cmd in (rw, dr):
        cmd.add_argument("--dry-run", action="store_true", help="Print the prompts without calling Tinker")
        cmd.add_argument("--out-json", type=Path, help="Also save prompts, candidates and checks as JSON")
    sub.add_parser("models", help="Print the model and temperature behind each command")
    args = ap.parse_args()

    if args.mode == "models":
        print(json.dumps(cfg, indent=2))
        return
    if args.mode == "rewrite":
        voice = args.voice
        prepared = prepare_rewrite(args.file, args.lines, args.journal, voice)
    else:
        job = json.loads(args.job_json.read_text(encoding="utf-8"))
        voice = str((job.get("paper_brief") or {}).get("author_voice") or "coauthored").strip().lower()
        prepared = prepare_draft(job)
    if not args.dry_run:
        sample(prepared, cfg[args.mode], cfg, voice)
    if args.out_json:
        args.out_json.write_text(json.dumps(prepared, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(render_text(prepared))


if __name__ == "__main__":
    main()
