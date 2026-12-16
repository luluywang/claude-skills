"""Self-contained prompt, Inkling-2 rendering, and deterministic fidelity helpers for /econwriter."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

INKLING_TEXT_PREFIX: tuple[int, int] = (200001, 200004)  # <|message_model|><|content_text|>

WRITER_SYSTEM_PROMPT = (
    "You are a co-author writing for a Top-5 Economics or Top-3 Finance journal "
    "(AER, Econometrica, JPE, QJE, REStud, JF, JFE, RFS). "
    "Given the paper brief, hierarchical section path, writing level, and evidence notes/exhibits, "
    "write cohesive, publication-grade academic prose at the requested level (paragraph, subsection, or full section). "
    "Match the specified author voice (I/my for solo, we/our for coauthored); "
    "preserve every empirical/theoretical fact accurately; never invent numbers or citations."
)

REWRITE_SYSTEM_PROMPT = (
    "You are an expert co-author editing for a Top-5 Economics or Top-3 Finance journal "
    "(AER, Econometrica, JPE, QJE, REStud, JF, JFE, RFS). "
    "Rewrite the draft into crisp, natural, publication-grade economics prose. "
    "Preserve every number, percentage, standard error, equation, citation, LaTeX command "
    "(\\cite, \\ref, \\eqref, \\label, math), and economic claim accurately; never invent or alter facts."
)

_COMMENT_RE = re.compile(r"(?<!\\)%.*$")
_MATH_RE = re.compile(
    r"(?<!\\)\$\$?(.+?)(?<!\\)\$\$?|\\\[(.+?)\\\]"
    r"|\\begin\{((?:equation|align|gather|multline|eqnarray)\*?)\}(.+?)\\end\{\3\}",
    re.S,
)
_KEYED_RE = re.compile(r"\\((?:[A-Za-z]*cite[A-Za-z]*|[A-Za-z]*ref|label|input|url))\*?((?:\[[^\]]*\])*)\{([^{}]*)\}")
_COMMAND_RE = re.compile(r"\\[A-Za-z]+")

YEAR_CITE_RE = re.compile(r"\b(?:19|20)\d{2}[a-z]?\b")
_NUMBER_RE = re.compile(
    r"(?<![\dA-Za-z\\_\^\.])[-+\u2212]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[ \t]*%)?"
    r"|(?<![\d.])[-+\u2212]?\.\d+(?:[ \t]*%)?"
)
_UNICODE_FRACTIONS = {
    "½": " 1/2 ", "⅓": " 1/3 ", "⅔": " 2/3 ", "¼": " 1/4 ", "¾": " 3/4 ",
    "⅕": " 1/5 ", "⅖": " 2/5 ", "⅗": " 3/5 ", "⅘": " 4/5 ", "⅙": " 1/6 ",
    "⅚": " 5/6 ", "⅛": " 1/8 ", "⅜": " 3/8 ", "⅝": " 5/8 ", "⅞": " 7/8 ",
}
_SMALL_WORD_TO_DIGIT = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
}
_DIGIT_TO_SMALL_WORD = {v: k for k, v in _SMALL_WORD_TO_DIGIT.items()}
_SMALL_NUM_WORD_RE = re.compile(r"\b(" + "|".join(_SMALL_WORD_TO_DIGIT.keys()) + r")\b", re.IGNORECASE)

ORDINAL_LABEL_RE = re.compile(
    r"(?:\b|(?<=\\noindent))(?:Figure|Fig\.?|Table|Tab\.?|Panel|Section|Sec\.?|Equation|Eq\.?|Assumption|Proposition|Lemma|Theorem|Corollary|Column|Col\.?|Row|Appendix|Model)\s*\(?\d+(?:\.\d+)*[A-Za-z]?\)?\b",
    re.IGNORECASE,
)
ORDINAL_CAPTURE_RE = re.compile(
    r"(?:\b|(?<=\\noindent))(Figure|Fig\.?|Table|Tab\.?|Panel|Section|Sec\.?|Equation|Eq\.?|Assumption|Proposition|Lemma|Theorem|Corollary|Column|Col\.?|Row|Appendix|Model)\s*\(?(\d+(?:\.\d+)*[A-Za-z]?)\)?\b",
    re.IGNORECASE,
)
ORDINAL_COMPOUND_RE = re.compile(
    r"(?:\b|(?<=\\noindent))(Figure|Fig\.?|Table|Tab\.?|Panel|Section|Sec\.?|Equation|Eq\.?|Assumption|Proposition|Lemma|Theorem|Corollary|Column|Col\.?|Row|Rows|Appendix|Appendices|Model|Figures|Tables|Panels|Sections|Equations|Assumptions|Propositions|Lemmas|Theorems|Corollaries|Columns|Models)\s+"
    r"(\(?\d+(?:\.\d+)*[A-Za-z]?\)?(?:\s*(?:,|and|&|or|through|thru|to|vs\.?|versus|[-–\u2013])\s*\(?(?!(?:19|20)\d{2}\b)\d+(?:\.\d+)*[A-Za-z]?\)?)+)",
    re.IGNORECASE,
)
_INLINE_ENUM_1_RE = re.compile(r"(?<![A-Za-z0-9])\(1\)\s+[A-Za-z]")
_INLINE_ENUM_2_RE = re.compile(r"(?<![A-Za-z0-9])\(2\)\s+[A-Za-z]")
_INLINE_ENUM_ITEM_RE = re.compile(r"(?<![A-Za-z0-9])\([1-9]\)(?=\s+[A-Za-z])")
_ORDINAL_RANGE_RE = re.compile(r"(?<![.\d])\(?(\d+)\)?\s*(?:[-–\u2013]|through|thru|to)\s*\(?(\d+)\)?(?![.\d])", re.IGNORECASE)
_ORDINAL_KIND_MAP = {
    "fig": "figure", "figure": "figure", "figures": "figure",
    "tab": "table", "table": "table", "tables": "table",
    "sec": "section", "section": "section", "sections": "section",
    "eq": "equation", "equation": "equation", "equations": "equation",
    "panel": "panel", "panels": "panel",
    "assumption": "assumption", "assumptions": "assumption",
    "proposition": "proposition", "propositions": "proposition",
    "lemma": "lemma", "lemmas": "lemma",
    "theorem": "theorem", "theorems": "theorem",
    "corollary": "corollary", "corollaries": "corollary",
    "col": "column", "column": "column", "columns": "column",
    "row": "row", "rows": "row",
    "appendix": "appendix", "appendices": "appendix",
    "model": "model", "models": "model",
}

_CITE_NON_NAMES = frozenset(
    {
        "table", "figure", "section", "panel", "model", "column", "appendix", "equation",
        "census", "survey", "act", "data", "march", "april", "june", "july", "august",
        "january", "february", "may", "september", "october", "november", "december",
        "spring", "summer", "fall", "winter", "since", "from", "during", "after",
        "before", "between", "until", "through", "note", "notes", "source", "sample",
        "period", "year", "years", "quarter", "quarters", "wave", "cohort", "reform",
        "law", "policy", "bill", "crisis", "recession", "shock", "index", "report",
        "study", "paper", "chapter", "rule", "order", "directive", "agreement",
    }
)
_CITATION_SURNAME_RE = re.compile(
    r"\b([A-Z][A-Za-z'\-]{2,})(?:\s+(?:and|&)\s+([A-Z][A-Za-z'\-]{2,})|\s+et\s+al\.?)?\s*[\(\[](?:19|20)\d{2}[a-z]?[\)\]]"
)
_KNOWN_DATASET_ACRONYMS = frozenset(
    {
        "NLSY", "NLSY79", "NLSY97", "PSID", "SIPP", "CPS", "ACS", "CRSP", "COMPUSTAT",
        "IBES", "WRDS", "TAQ", "TRACE", "FISD", "EXECUCOMP", "DEALSCAN", "HMDA",
        "LEHD", "LBD", "MEPS", "NHANES", "NHIS", "BRFSS", "ATUS", "IPUMS", "PWT",
        "WDI", "FRED", "FDIC", "SEC", "NYSE", "NASDAQ", "IRS", "BLS", "BEA", "SCF",
        "HRS", "GSS", "ECLS", "NCES", "NCVS", "UCR", "NIBRS", "FARS", "CMS", "QCEW",
        "OES", "JOLTS", "CBP", "ZBP", "BDS", "SOI", "NIPA", "FOF",
    }
)
_DATASET_ACRONYM_RE = re.compile(r"\b(" + "|".join(sorted(_KNOWN_DATASET_ACRONYMS, key=len, reverse=True)) + r")\b")
_QUOTED_SPAN_RE = re.compile(r'["\u201c][^"\u201d]*["\u201d]')
_SINGULAR_VOICE_RE = re.compile(r"\b(?:I|my|mine)\b")
_PLURAL_VOICE_RE = re.compile(r"\b(?:we|our|ours|us)\b", re.IGNORECASE)


def format_paper_brief(
    *,
    journal: str = "",
    author_voice: str,
    brief_dict: dict[str, str],
    section_type: str,
) -> str:
    """Format anti-leakage Paper Brief (no title or publication year) with mechanism masking and voice cue."""
    voice_lbl = (
        "solo author (use first-person singular: I, my)"
        if author_voice == "solo"
        else ("co-authored (use first-person plural: we, our)" if author_voice == "coauthored" else "neutral academic voice")
    )
    lines = [
        f"Target journal style: {journal}" if journal else "Target journal style: Top-5 Economics / Top-3 Finance",
        f"Author voice: {voice_lbl}",
    ]
    if brief_dict.get("question"):
        lines.append(f"Question: {brief_dict['question']}")
    if brief_dict.get("setting"):
        lines.append(f"Setting & Design: {brief_dict['setting']}")
    if brief_dict.get("mechanism") and section_type not in {"intro", "conclusion"}:
        lines.append(f"Core Mechanism: {brief_dict['mechanism']}")
    return "\n".join(lines)


def format_target_length(level: str, word_count: int, para_count: int | None = None) -> str:
    """Return an explicit rounded word-and-paragraph budget matching v12 prompts."""
    wc = max(0, int(word_count))
    if level == "paragraph":
        return f"~{max(40, round(wc / 10) * 10)} words (1 paragraph)"
    if level == "subsection":
        p_lbl = f"{para_count} paragraphs" if para_count and para_count >= 2 else "2-4 paragraphs"
        return f"~{max(100, round(wc / 25) * 25)} words ({p_lbl})"
    if level == "section":
        return f"~{max(300, round(wc / 50) * 50)} words (full section)"
    if wc < 160:
        return f"~{max(40, round(wc / 10) * 10)} words (1 paragraph)"
    if wc < 600:
        p_lbl = f"{para_count} paragraphs" if para_count and para_count >= 2 else "2-4 paragraphs"
        return f"~{max(100, round(wc / 25) * 25)} words ({p_lbl})"
    return f"~{max(300, round(wc / 50) * 50)} words (full section)"


def max_tokens_for_prompt(level: str, target_words: int, default_max_tokens: int = 600) -> int:
    lvl = str(level or "paragraph")
    if lvl == "section":
        return 2200
    if lvl == "subsection":
        return max(default_max_tokens, 1200)
    tgt_w = max(30, int(target_words or 120))
    return min(max(default_max_tokens, 380), max(160, int(tgt_w * 2.2) + 80))


def build_rewrite_user_prompt(draft: str, *, level: str, journal: str, author_voice: str) -> str:
    """Build the v13 prompt exactly as in EconWriter's code/curriculum/v13_rewrite.py."""
    voice_hint = "solo author: I/my" if author_voice == "solo" else "co-authored: we/our"
    return (
        f"Rewrite this economics {level} in publication-grade {journal} prose ({voice_hint}). "
        f"Preserve all numbers, math, citations, and LaTeX commands.\n\nDraft:\n{draft}"
    )


def strip_comments(lines: list[str], first_line: int) -> tuple[str, list[dict[str, Any]]]:
    """Return prose with one line per paragraph, plus every % comment and the words before it."""
    paragraphs: list[list[str]] = [[]]
    comments: list[dict[str, Any]] = []
    for lineno, raw in enumerate(lines, start=first_line):
        m = _COMMENT_RE.search(raw)
        active = (raw[: m.start()] if m else raw).strip()
        if m:
            before = active or (paragraphs[-1][-1] if paragraphs[-1] else "")
            comments.append({"line": lineno, "text": m.group(0), "after": " ".join(before.split()[-6:])})
        if active:
            paragraphs[-1].append(active)
        elif not m and paragraphs[-1]:
            paragraphs.append([])
    return "\n\n".join(re.sub(r"\s+", " ", " ".join(p)) for p in paragraphs if p), comments


def latex_items(text: str) -> Counter[str]:
    """List the LaTeX a rewrite must keep: citation and reference keys, math, macros and footnotes."""
    items: Counter[str] = Counter()
    for m in _MATH_RE.finditer(text):
        body = re.sub(r"\s+", "", m.group(1) or m.group(2) or m.group(4))
        if not re.fullmatch(r"[-+]?[\d.,]+(?:\\%)?", body):  # plain numbers are covered by the number check
            items[f"${body}$"] = 1
    rest = _MATH_RE.sub(" ", text)
    for name, opts, keys in _KEYED_RE.findall(rest):
        kind = "cite" if "cite" in name else name
        for key in keys.split(","):
            items[f"\\{kind}{{{key.strip()}}}"] = 1
        for opt in re.findall(r"\[[^\]]+\]", opts):
            items[opt] = 1
    for name in _COMMAND_RE.findall(_KEYED_RE.sub(" ", rest)):
        items[name] = items[name] + 1 if name == "\\footnote" else 1
    bare = re.sub(r"\\[{}]", "", text)
    if bare.count("{") != bare.count("}"):
        items["unbalanced braces"] = 1
    return items


def get_inkling2_renderer():
    from tml_renderers.renderers import Inkling2

    return Inkling2()


def stop_tokens(renderer) -> list[int]:
    return list(dict.fromkeys([*renderer.stop(), 200010]))


def render_completion_input(renderer, messages: list[dict[str, Any]], model_name: str):
    import tinker.types as sdk_types
    from tml_renderers import chat, tinker as tml_tinker

    spans, _ = renderer.render_for_completion(chat.MessageList.from_openai_chat_dicts(messages))
    mi = tml_tinker.token_spans_to_tinker_model_input(spans)
    if "inkling-2" not in (model_name or "").lower():
        return mi
    chunks = list(mi.chunks)
    chunks.append(sdk_types.EncodedTextChunk(tokens=list(INKLING_TEXT_PREFIX)))
    return sdk_types.ModelInput(chunks=chunks)


def extract_inkling_assistant_text(decoded: str, *, preserve_paragraphs: bool = True) -> str:
    if not decoded:
        return ""
    text = decoded
    if "<|content_text|>" in text:
        text = text.rsplit("<|content_text|>", 1)[-1]
    elif "<|content_thinking|>" in text:
        return ""
    if "<|end_message|>" in text:
        text = text.split("<|end_message|>", 1)[0]
    text = re.sub(r"<\|[^|>]+?\|>", "", text)
    if not preserve_paragraphs:
        return re.sub(r"\s+", " ", text).strip()
    norm_nl = text.replace("\r\n", "\n").replace("\r", "\n")
    chunks = re.split(r"\n[ \t]*\n+", norm_nl)
    cleaned = [re.sub(r"[ \t\n]+", " ", chunk).strip() for chunk in chunks]
    return "\n\n".join(c for c in cleaned if c)


def extract_numbers_multiset(text: str) -> Counter[str]:
    expanded = text or ""
    for ch, rep in _UNICODE_FRACTIONS.items():
        if ch in expanded:
            expanded = expanded.replace(ch, rep)
    cleaned = re.sub(r"(?<=\d)[-–\u2013](?=\d)", " ", expanded)
    out: Counter[str] = Counter()
    for tok in _NUMBER_RE.findall(cleaned):
        norm = re.sub(r"\s+", "", tok).replace(",", "").replace("\u2212", "-").lstrip("+")
        if norm.startswith("."):
            norm = "0" + norm
        elif norm.startswith("-."):
            norm = "-0." + norm[2:]
        if norm:
            out[norm] += 1
    return out


def strip_ordinal_labels(text: str) -> str:
    cleaned = ORDINAL_COMPOUND_RE.sub("", text or "")
    cleaned = ORDINAL_LABEL_RE.sub("", cleaned)
    if _INLINE_ENUM_1_RE.search(cleaned) and _INLINE_ENUM_2_RE.search(cleaned):
        cleaned = _INLINE_ENUM_ITEM_RE.sub("", cleaned)
    return cleaned


def extract_canonical_ordinals(text: str) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for raw_kind, num in ORDINAL_CAPTURE_RE.findall(text or ""):
        k = _ORDINAL_KIND_MAP.get(raw_kind.rstrip(".").lower(), raw_kind.rstrip(".").lower())
        out.add((k, num.lower()))
    for raw_kind, tail in ORDINAL_COMPOUND_RE.findall(text or ""):
        k = _ORDINAL_KIND_MAP.get(raw_kind.rstrip(".").lower(), raw_kind.rstrip(".").lower())
        for num in re.findall(r"\d+(?:\.\d+)*[A-Za-z]?", tail):
            out.add((k, num.lower()))
        for lo_s, hi_s in _ORDINAL_RANGE_RE.findall(tail):
            lo, hi = int(lo_s), int(hi_s)
            if lo < hi and (hi - lo) <= 15:
                for mid in range(lo, hi + 1):
                    out.add((k, str(mid)))
    return out


def missing_target_numbers(source_text: str, target_text: str) -> list[str]:
    src_set = set(extract_numbers_multiset(source_text).keys())
    src_bare = {k.rstrip("%") for k in src_set}
    src_words = {_SMALL_WORD_TO_DIGIT[w.lower()] for w in _SMALL_NUM_WORD_RE.findall(source_text or "")}
    tgt_keys = list(extract_numbers_multiset(target_text).keys())
    missing: list[str] = []
    for k in tgt_keys:
        bare = k.rstrip("%")
        if k in src_set or bare in src_bare or f"{k}%" in src_set:
            continue
        if not bare.startswith("-") and (f"-{bare}" in src_bare or f"-{k}%" in src_set):
            continue
        if bare in _DIGIT_TO_SMALL_WORD and bare in src_words:
            continue
        missing.append(k)
    return missing


def check_citation_surname_hallucinations(precision_pool: str, candidate_text: str) -> list[str]:
    if not precision_pool or not candidate_text:
        return []
    pool_low = precision_pool.lower()
    hallucs: list[str] = []
    seen: set[str] = set()
    for m in _CITATION_SURNAME_RE.finditer(candidate_text):
        for grp in (m.group(1), m.group(2)):
            if not grp:
                continue
            base = re.sub(r"['\u2019]s?$", "", grp)
            low = base.lower()
            if low in _CITE_NON_NAMES or low in seen:
                continue
            if not re.search(rf"\b{re.escape(low)}\b", pool_low):
                seen.add(low)
                hallucs.append(base)
    return hallucs


def check_dataset_acronym_hallucinations(precision_pool: str, candidate_text: str) -> list[str]:
    if not precision_pool or not candidate_text:
        return []
    pool_low = precision_pool.lower()
    hallucs: list[str] = []
    seen: set[str] = set()
    for acr in _DATASET_ACRONYM_RE.findall(candidate_text):
        low = acr.lower()
        if low in seen:
            continue
        if not re.search(rf"\b{re.escape(low)}\b", pool_low):
            seen.add(low)
            hallucs.append(acr)
    return hallucs


def check_author_voice_violation(author_voice: str, candidate_text: str) -> bool:
    voice = (author_voice or "").strip().lower()
    if voice not in {"solo", "coauthored"}:
        return False
    unquoted = _QUOTED_SPAN_RE.sub(" ", candidate_text or "")
    if voice == "solo":
        return bool(_PLURAL_VOICE_RE.search(unquoted))
    return bool(_SINGULAR_VOICE_RE.search(unquoted))


def count_repeated_ngrams(text: str, n: int = 6) -> int:
    words = re.findall(r"\b\w+\b", (text or "").lower())
    if len(words) < n:
        return 0
    counts = Counter(tuple(words[i : i + n]) for i in range(len(words) - n + 1))
    return sum(c - 1 for c in counts.values() if c > 1)


def score_fidelity(prompt_text: str, source_reference: str, candidate_text: str) -> tuple[float, float, int, float]:
    """Return (fid_f1, num_recall, halluc_count, cite_recall) matching v12 deterministic fidelity guards."""
    src_no_ords = strip_ordinal_labels(source_reference)
    prm_no_ords = strip_ordinal_labels(prompt_text)
    cand_no_ords = strip_ordinal_labels(candidate_text)

    cand_nums = list(extract_numbers_multiset(cand_no_ords).keys())
    halluc_nums = missing_target_numbers(prm_no_ords, cand_no_ords)

    src_ords = extract_canonical_ordinals(source_reference)
    prm_ords = extract_canonical_ordinals(prompt_text)
    cand_ords = extract_canonical_ordinals(candidate_text)
    halluc_ords = cand_ords - prm_ords
    halluc_count = len(halluc_nums) + len(halluc_ords)

    src_nums = list(extract_numbers_multiset(src_no_ords).keys())
    if src_nums:
        miss_nums = missing_target_numbers(cand_no_ords, src_no_ords)
        num_recall = max(0.0, 1.0 - len(miss_nums) / len(src_nums))
    else:
        num_recall = 1.0

    src_years = set(YEAR_CITE_RE.findall(source_reference or ""))
    cand_years = set(YEAR_CITE_RE.findall(candidate_text or ""))
    cite_recall = len(src_years & cand_years) / len(src_years) if src_years else 1.0

    n_cand = len(cand_nums) + len(cand_ords)
    prec = max(0.0, 1.0 - halluc_count / n_cand) if n_cand else (1.0 if halluc_count == 0 else 0.0)
    rec = (num_recall + cite_recall) / 2.0
    fid_f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return fid_f1, num_recall, halluc_count, cite_recall


def check_eligibility(
    *,
    level: str,
    target_words: int,
    candidate_text: str,
    ended_with_eos: bool,
    num_recall: float,
    halluc_count: int,
    cite_recall: float,
    surname_hallucs: list[str],
    dataset_hallucs: list[str],
    voice_violation: bool,
) -> tuple[bool, list[str]]:
    _ = (level, target_words)
    reasons: list[str] = []
    if len((candidate_text or "").split()) < 25:
        reasons.append("too_short")
    if not ended_with_eos:
        reasons.append("truncated")
    if halluc_count > 0:
        reasons.append("num_or_ord_halluc")
    if surname_hallucs:
        reasons.append("surname_halluc")
    if dataset_hallucs:
        reasons.append("dataset_halluc")
    if voice_violation:
        reasons.append("voice_violation")
    if num_recall < 0.90:
        reasons.append("low_num_recall")
    if cite_recall < 0.90:
        reasons.append("low_cite_recall")
    return (len(reasons) == 0), reasons
