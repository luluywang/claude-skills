"""Read a Claude Code session's state and current turn from its transcript (stdlib only).

A turn is everything from the user's last prompt onward: the prompt, then
Claude's text blocks and tool calls (with status and a short output), in order.
The state (working, your turn, idle) comes from the same entries; an open question
or permission prompt is not in the transcript, so dialog.py reads it from the screen.
"""
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
REGISTRY = Path.home() / ".claude" / "sessions"  # <pid>.json -> {"sessionId", "cwd"}, kept by Claude Code
TAIL = 4_000_000  # bytes of transcript to read
AGENT_LIVE = 120  # a background agent whose log changed this many seconds ago counts as running
MAX_ITEMS = 200
MAX_TEXT = 30_000
MAX_OUT = 1_500


def children():
    """pid -> list of child pids, for the whole machine."""
    out = os.popen("ps -A -o pid=,ppid=").read().split()
    kids = {}
    for pid, ppid in zip(out[::2], out[1::2]):
        kids.setdefault(int(ppid), []).append(int(pid))
    return kids


def transcript(pane_pid, kids):
    """(transcript, start folder) of the Claude process under a tmux pane, from Claude Code's registry.

    The registry follows /clear and /resume to the new session id."""
    todo = [pane_pid]
    while todo:
        pid = todo.pop()
        rec = REGISTRY / f"{pid}.json"
        if rec.exists():
            r = json.loads(rec.read_text())
            p = PROJECTS / re.sub(r"[^A-Za-z0-9]", "-", r.get("cwd", "")) / f"{r['sessionId']}.jsonl"
            p = p if p.exists() else next(PROJECTS.glob(f"*/{r['sessionId']}.jsonl"), None)
            return (p, r.get("cwd")) if p else (None, None)
        todo.extend(kids.get(pid, []))
    return None, None


def background_agents(path):
    """Descriptions of background agents whose logs are still being written."""
    now, out = time.time(), []
    for log in (path.parent / path.stem / "subagents").glob("*.jsonl"):
        if now - log.stat().st_mtime < AGENT_LIVE:
            meta = log.with_name(log.stem + ".meta.json")
            out.append(json.loads(meta.read_text()).get("description", "agent") if meta.exists() else "agent")
    return out


def epoch(e):
    ts = e.get("timestamp")
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp() if ts else None


def status(es, items):
    """(state, done_at): the newest decisive entry says whether Claude is working or the turn ended."""
    for e in reversed(es):
        t, content = e.get("type"), (e.get("message") or {}).get("content")
        if t == "system" and e.get("subtype") == "turn_duration":
            return "your_turn", epoch(e)
        if t == "user" and isinstance(content, str) and (
            content.startswith(("[Request interrupted", "<local-command")) or "<command-name>" in content
        ):
            return "ready", epoch(e)  # an interrupt, or a slash command that ran locally
        if t == "assistant" or (t == "user" and (prompt_text(e) is not None or isinstance(content, list))):
            return "working", None
    return "ready", None


def entries(path):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(max(0, size - TAIL))
        lines = f.read().decode("utf-8", "replace").splitlines()
    if size > TAIL:
        lines = lines[1:]  # first line is partial
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def prompt_text(e):
    """The user's typed prompt in entry `e`, or None if `e` is not one."""
    if e.get("type") != "user" or e.get("isMeta") or e.get("isCompactSummary") or e.get("isSidechain"):
        return None
    c = e.get("message", {}).get("content")
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return None
        c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    if not isinstance(c, str) or not c.strip() or c.startswith(("<local-command", "[Request interrupted", "<system-reminder")):
        return None
    cmd = re.search(r"<command-name>(.*?)</command-name>", c)
    if cmd:
        args = re.search(r"<command-args>(.*?)</command-args>", c, re.S)
        return (cmd.group(1) + " " + (args.group(1) if args else "")).strip()
    return c


def summary(name, inp):
    if name == "AskUserQuestion" and inp.get("questions"):
        return str(inp["questions"][0].get("question", ""))[:200]
    for k in ("description", "command", "file_path", "notebook_path", "pattern", "query", "url", "skill", "prompt"):
        v = inp.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip().splitlines()[0][:200]
    return ""


def detail(name, inp):
    if name == "Bash" and inp.get("command"):
        return inp["command"][:MAX_OUT]
    return json.dumps(inp, ensure_ascii=False)[:MAX_OUT]


def result_text(content):
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return (content or "")[:MAX_OUT] if isinstance(content, str) else ""


def current_turn(path):
    """State plus the last turn with content; prompts after it that produced nothing (slash commands) become notes."""
    es = [e for e in entries(path) if not e.get("isSidechain")]
    turn = last_turn(es)
    turn["state"], turn["done_at"] = status(es, turn["items"])
    turn["last_at"] = next((epoch(e) for e in reversed(es) if e.get("timestamp")), None)
    turn["agents"] = background_agents(path)
    turn["model"] = next((e["message"]["model"] for e in reversed(es) if e.get("type") == "assistant" and (e.get("message") or {}).get("model", "").startswith("claude-")), None)
    return turn


def last_turn(es):
    starts = [(i, prompt_text(e)) for i, e in enumerate(es)]
    starts = [(i, p) for i, p in starts if p is not None]
    if not starts:
        return build(es, 0, None)
    empty = []
    for i, p in reversed(starts[-4:]):
        turn = build(es, i + 1, p)
        if turn["items"]:
            turn["items"] += [{"k": "note", "text": "You: " + q[:300]} for q in empty]
            return turn
        empty.insert(0, p)
    return build(es, starts[-1][0] + 1, starts[-1][1])


def build(es, start, prompt):
    items, tools = [], {}
    for e in es[start:]:
        content = e.get("message", {}).get("content")
        if e.get("type") == "assistant" and isinstance(content, list):
            for b in content:
                if b.get("type") == "text" and b.get("text", "").strip():
                    items.append({"k": "text", "text": b["text"][:MAX_TEXT]})
                elif b.get("type") == "tool_use":
                    inp = b.get("input") or {}
                    it = {"k": "tool", "name": b.get("name", "?"), "sum": summary(b.get("name"), inp), "detail": detail(b.get("name"), inp), "st": "run"}
                    tools[b.get("id")] = it
                    items.append(it)
        elif e.get("type") == "user":
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in tools:
                        it = tools[b["tool_use_id"]]
                        it.update(st="err" if b.get("is_error") else "ok", out=result_text(b.get("content")))
            if isinstance(content, str) and content.startswith("[Request interrupted"):
                items.append({"k": "note", "text": "Interrupted"})
    return {"prompt": (prompt or "")[:MAX_TEXT], "items": items[-MAX_ITEMS:], "dropped": max(0, len(items) - MAX_ITEMS)}
