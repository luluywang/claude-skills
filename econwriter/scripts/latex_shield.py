#!/usr/bin/env python3
"""Zero-raw-open LaTeX inventory helper for /econwriter."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

_CITE_RE = re.compile(
    r"\\(?:cite|citet|citep|citealt|citealp|citeauthor|citeyear|textcite|parencite|autocite)\*?(?:\[[^\]]*\])*\{([^}]*)\}"
)
_REF_RE = re.compile(r"\\(?:ref|eqref|autoref|cref|Cref|pageref)\{([^}]*)\}")
_LABEL_RE = re.compile(r"\\label\{([^}]*)\}")
_COMMENT_LINE_RE = re.compile(r"(?<!\\)%")


def extract_inventory(text: str, *, start_line: int = 1) -> dict[str, Any]:
    """Extract citations, refs, labels, % comment lines, and word/paragraph counts from LaTeX/text."""
    citations: list[dict[str, Any]] = []
    refs: list[str] = []
    labels: list[str] = []
    comment_lines: list[dict[str, Any]] = []
    prose_lines: list[str] = []

    for offset, raw_line in enumerate(text.splitlines()):
        lineno = start_line + offset
        stripped = raw_line.lstrip()
        if stripped.startswith("%"):
            comment_lines.append({"line": lineno, "text": raw_line})
            continue

        m_inline_comment = _COMMENT_LINE_RE.search(raw_line)
        if m_inline_comment:
            comment_lines.append({"line": lineno, "text": raw_line[m_inline_comment.start() :]})
            active_part = raw_line[: m_inline_comment.start()]
        else:
            active_part = raw_line

        prose_lines.append(active_part)

        for m in _CITE_RE.finditer(active_part):
            keys = [k.strip() for k in m.group(1).split(",") if k.strip()]
            citations.append({"line": lineno, "command": m.group(0), "keys": keys})
        for m in _REF_RE.finditer(active_part):
            for k in m.group(1).split(","):
                if k.strip():
                    refs.append(k.strip())
        for m in _LABEL_RE.finditer(active_part):
            if m.group(1).strip():
                labels.append(m.group(1).strip())

    active_text = "\n".join(prose_lines)
    paragraphs = [p for p in re.split(r"\n\s*\n", active_text.strip()) if p.strip()]
    word_count = len(active_text.split())

    return {
        "citations": citations,
        "citation_keys": sorted({k for c in citations for k in c["keys"]}),
        "refs": sorted(set(refs)),
        "labels": sorted(set(labels)),
        "comment_lines": comment_lines,
        "word_count": word_count,
        "paragraph_count": len(paragraphs),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="LaTeX inventory helper for /econwriter")
    sub = ap.add_subparsers(dest="cmd", required=True)
    inv = sub.add_parser("inventory", help="Inventory citations, refs, labels, and % comments")
    inv.add_argument("path", help="Path to .tex/.md/.txt file")
    inv.add_argument("--start-line", type=int, default=1)
    inv.add_argument("--end-line", type=int, default=0)
    args = ap.parse_args()

    lines = Path(args.path).read_text(encoding="utf-8").splitlines()
    start_idx = max(0, args.start_line - 1)
    end_idx = args.end_line if args.end_line and args.end_line > 0 else len(lines)
    slice_text = "\n".join(lines[start_idx:end_idx])
    out = extract_inventory(slice_text, start_line=start_idx + 1)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
