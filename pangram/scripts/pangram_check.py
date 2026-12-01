#!/usr/bin/env python3
"""Priority mode: fast, full-resolution AI-detection with Pangram 4.

Reads text from file arguments, --text, or stdin. Submits each document as its
own /task call (all at once, not queued behind a bulk job), polls every second,
and prints a readable report per document.

For a cheap screen over many files, use pangram_bulk.py (bulk mode, Pangram 3).
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pangram_api import MIN_WORDS, PRIORITY_MODEL, report, request, resolve_key

MAX_PARALLEL = 8


def analyze(text, key, model, dashboard, poll, timeout):
    task = request(
        "POST", "/task", key,
        {"text": text, "model": model, "public_dashboard_link": dashboard},
    )
    task_id = task.get("task_id")
    if not task_id:
        sys.exit(f"Unexpected submit response: {task}")
    deadline = time.time() + timeout
    while True:
        result = request("GET", f"/task/{task_id}", key)
        stage = result.get("stage", "")
        if stage == "STAGE_SUCCESS":
            return result
        if stage == "STAGE_FAILED":
            sys.exit(f"Pangram task failed: {json.dumps(result)[:500]}")
        if time.time() > deadline:
            sys.exit(f"Timed out after {timeout}s waiting on task {task_id}")
        time.sleep(poll)


def load_inputs(args):
    """Return [(label, text)] from --text, file arguments, or stdin."""
    if args.text is not None:
        docs = [("--text", args.text)]
    elif args.files and args.files != ["-"]:
        docs = []
        for f in args.files:
            path = Path(f)
            if not path.is_file():
                sys.exit(f"No such file: {path}")
            docs.append((str(path), path.read_text(errors="replace")))
    else:
        docs = [("stdin", sys.stdin.read())]

    out = []
    for label, text in docs:
        text = text.strip()
        words = len(text.split())
        if words < MIN_WORDS:
            sys.exit(
                f"{label}: {words} words; Pangram needs at least ~{MIN_WORDS} "
                "for a reliable verdict."
            )
        out.append((label, text))
    return out


def main():
    ap = argparse.ArgumentParser(
        description="Priority mode: fast Pangram 4 check of one or more documents.")
    ap.add_argument("files", nargs="*", help="text files ('-' or omit for stdin)")
    ap.add_argument("--text", help="inline text to check instead of a file")
    ap.add_argument("--model", default=PRIORITY_MODEL,
                    help=f"model name (default: '{PRIORITY_MODEL}')")
    ap.add_argument("--dashboard", action="store_true",
                    help="request a public dashboard link")
    ap.add_argument("--json", action="store_true", help="print raw JSON only")
    ap.add_argument("--show-human", action="store_true",
                    help="include human-labeled passages in the report")
    ap.add_argument("--models", action="store_true", help="list available models and exit")
    ap.add_argument("--api-key", help="API key (overrides env and key file)")
    ap.add_argument("--poll", type=float, default=1.0, help="poll interval seconds")
    ap.add_argument("--timeout", type=float, default=300, help="poll timeout seconds")
    args = ap.parse_args()

    key = resolve_key(args.api_key)

    if args.models:
        print(json.dumps(request("GET", "/models", key), indent=2))
        return

    docs = load_inputs(args)
    with ThreadPoolExecutor(max_workers=min(MAX_PARALLEL, len(docs))) as pool:
        futures = [
            pool.submit(analyze, text, key, args.model, args.dashboard,
                        args.poll, args.timeout)
            for _, text in docs
        ]
        results = [f.result() for f in futures]

    if args.json:
        out = results[0] if len(results) == 1 else dict(
            zip((label for label, _ in docs), results))
        print(json.dumps(out, indent=2))
        return
    for (label, _), result in zip(docs, results):
        if len(docs) > 1:
            print(f"\n##### {label}")
        report(result, show_human=args.show_human)


if __name__ == "__main__":
    main()
