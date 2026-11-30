"""Parse the choice dialog at the bottom of a Claude Code screen (stdlib only).

Claude Code writes an AskUserQuestion call to the transcript only after it is
answered, so an open question, like a permission prompt, exists only on screen.
The dialog is a block between a full-width rule and a footer with "Esc to
cancel" (the review screen has none), with numbered options; a multi-select
question shows [ ] / [✔].
"""
import hashlib
import json
import re

OPT_RE = re.compile(r"^\s*(?:❯\s*)?(\d)\.\s+(?:\[([ ✔])\]\s+)?(.*\S)\s*$")
TAB_RE = re.compile(r"([☐☒])\s+(.+?)(?=\s+[☐☒✔]|\s*→|$)")
RULE = "────"


def parse(screen):
    """The open dialog as {sig, tabs, text, options, multi, review}, or None."""
    lines = screen.rstrip().splitlines()
    foot = next((i for i in range(len(lines) - 1, max(-1, len(lines) - 5), -1) if "Esc to cancel" in lines[i]), None)
    if foot is None:  # the review screen of a multi-question dialog has no footer
        if not any("Ready to submit your answers?" in l for l in lines[-8:]):
            return None
        foot = len(lines)
    first = next((i for i in range(foot - 1, -1, -1) if (m := OPT_RE.match(lines[i])) and m.group(1) == "1"), None)
    if first is None:
        return None
    top = next((i for i in range(first - 1, -1, -1) if lines[i].strip().startswith(RULE)), -1)
    head, tabs = [], []
    for line in lines[top + 1:first]:
        if line.startswith("←"):
            tabs = [{"label": t.strip(), "done": box == "☒"} for box, t in TAB_RE.findall(line)]
        elif line.strip():
            head.append(line.rstrip())
    options = []
    for line in lines[first:foot]:
        m = OPT_RE.match(line)
        if m:
            options.append({"n": int(m.group(1)), "label": m.group(3), "checked": m.group(2) == "✔" if m.group(2) else None, "desc": ""})
        elif options and line.strip() and not line.strip().startswith(RULE) and line.strip() != "Submit":
            o = options[-1]
            o["desc"] = (o["desc"] + " " + line.strip()).strip()
    for o in options:
        o["free"] = o["label"].startswith("Type something")
    options = [o for o in options if not o["label"].startswith("Chat about this")]
    d = {
        "tabs": tabs,
        "text": "\n".join(head),
        "options": options,
        "multi": any(o["checked"] is not None for o in options),
        "review": any("Ready to submit your answers?" in h for h in head),
    }
    d["sig"] = hashlib.sha1(json.dumps([d["text"], [(o["n"], o["label"], o["checked"]) for o in options]]).encode()).hexdigest()[:12]
    return d
