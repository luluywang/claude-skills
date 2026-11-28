#!/usr/bin/env python3
"""Collapse a Codex/Cursor/Claude/agy JSONL event stream into a compact progress digest.

Reads events.jsonl (codex `item.completed` / cursor `tool_call` / claude `tool_use`
inside `assistant` messages / agy `step_update` shapes) and
prints one line per meaningful action. Thinking deltas are dropped -- they are the
bulk of the stream and none of the signal.
"""
import argparse
import json
import sys


def truncate(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def parse(path, root=None):
    """Yield (kind, text) per event. Unparseable lines are skipped, not fatal."""
    def rel(p):
        p = str(p)
        if root and p.startswith(root):
            return p[len(root) :].lstrip("/") or "."
        return p

    session = None
    agent = None
    usage = {}
    turns_done = 0
    lines = []
    # Index into `lines` where each exec/resume process began appending. One
    # process = one turn, so lines[markers[-1]:] is the latest turn's activity.
    markers = [0]

    with open(path) as fh:
        for raw in fh:
            raw = raw.strip()
            if not raw:
                continue
            try:
                e = json.loads(raw)
            except json.JSONDecodeError:
                continue
            t = e.get("type")

            # --- codex ---
            if t == "thread.started":
                agent, session = "codex", e.get("thread_id")
                markers.append(len(lines))
            elif t == "turn.completed":
                turns_done += 1
                for k, v in (e.get("usage") or {}).items():
                    usage[k] = usage.get(k, 0) + v
            elif t == "turn.failed":
                lines.append(("fail", truncate(e.get("error", "turn failed"), 200)))
            elif t == "item.completed":
                it = e.get("item") or {}
                ity = it.get("type")
                if ity == "agent_message":
                    lines.append(("msg", it.get("text", "")))
                elif ity == "command_execution":
                    code = it.get("exit_code")
                    cmd = truncate(it.get("command", ""), 100)
                    lines.append(("cmd", f"{cmd}  (exit {code})"))
                elif ity == "file_change":
                    for c in it.get("changes") or []:
                        lines.append(("edit", f"{c.get('kind','change')} {rel(c.get('path','?'))}"))

            # --- cursor and claude (claude -p shares cursor's stream-json shape) ---
            elif t == "system" and e.get("subtype") == "init":
                agent = "claude" if "claude_code_version" in e else "cursor"
                session = e.get("session_id")
                markers.append(len(lines))
            elif t == "assistant":
                for c in (e.get("message") or {}).get("content") or []:
                    if c.get("type") == "text" and c.get("text", "").strip():
                        lines.append(("msg", c["text"]))
                    elif c.get("type") == "tool_use":  # claude only
                        args = c.get("input") or {}
                        name = c.get("name", "?")
                        if "command" in args:
                            lines.append(("cmd", truncate(args["command"], 100)))
                        elif "file_path" in args and name in ("Edit", "Write", "NotebookEdit"):
                            lines.append(("edit", f"{name} {rel(args['file_path'])}"))
                        else:
                            lines.append(("tool", truncate(name, 60)))
            elif t == "tool_call" and e.get("subtype") == "completed":
                tc = e.get("tool_call") or {}
                # Real calls are dict-valued *ToolCall keys; siblings like toolCallId
                # and startedAtMs are metadata and must be skipped.
                for name, body in tc.items():
                    if not name.endswith("ToolCall") or not isinstance(body, dict):
                        continue
                    args = body.get("args") or {}
                    kind = name[: -len("ToolCall")]
                    if "command" in args:
                        lines.append(("cmd", truncate(args["command"], 100)))
                    elif "path" in args:
                        lines.append(("edit", f"{kind} {rel(args['path'])}"))
                    else:
                        lines.append(("tool", truncate(kind, 60)))
            elif t == "result":
                turns_done += 1
                u = e.get("usage") or {}
                for k, v in u.items():
                    if isinstance(v, int):
                        usage[k] = usage.get(k, 0) + v
                if isinstance(e.get("total_cost_usd"), (int, float)):  # claude
                    usage["cost_usd"] = round(usage.get("cost_usd", 0) + e["total_cost_usd"], 4)
                # claude: tool calls the permission mode refused. The agent keeps
                # going without them, so they are the silent failure to show.
                for d in e.get("permission_denials") or []:
                    lines.append(("fail", truncate(f"denied {d.get('tool_name', '?')}: {d.get('tool_input', '')}", 200)))
                if e.get("is_error"):
                    lines.append(("fail", truncate(e.get("result", "error"), 200)))

            # --- agy (Antigravity CLI): keyed on "event", not "type" ---
            elif e.get("event") == "init":
                agent, session = "agy", e.get("conversation_id")
                markers.append(len(lines))
            elif e.get("event") == "step_update":
                st = e.get("step_update") or {}
                if st.get("step_type") != "tool" or st.get("state") != "DONE":
                    continue
                name = st.get("tool_name", "?")
                params = (st.get("tool_info") or {}).get("parameters") or {}
                if "CommandLine" in params:
                    lines.append(("cmd", truncate(params["CommandLine"], 100)))
                elif "TargetFile" in params:
                    lines.append(("edit", f"{name} {rel(params['TargetFile'])}"))
                else:
                    lines.append(("tool", truncate(name, 60)))
            elif e.get("event") == "result":
                r = e.get("result") or {}
                turns_done += 1
                for k, v in (r.get("usage") or {}).items():
                    if isinstance(v, int):
                        usage[k] = usage.get(k, 0) + v
                # The response carries the turn's full text; per-step text arrives
                # only as deltas, so this is the one place to read the message.
                if r.get("response", "").strip():
                    lines.append(("msg", r["response"]))
                if r.get("status") != "SUCCESS":
                    lines.append(("fail", truncate(r.get("status", "error"), 200)))

    return agent, session, usage, turns_done, lines, markers


def print_reply(agent, session, usage, turns, lines, markers):
    """Print the latest turn: agent message(s) in full, then an activity footer."""
    seg = lines[markers[-1]:]
    msgs = [t for k, t in seg if k == "msg"]
    fails = [t for k, t in seg if k == "fail"]
    edits = [t for k, t in seg if k == "edit"]
    cmds = [t for k, t in seg if k == "cmd"]

    print(f"session={session or '?'} turn={max(turns, 1)}")
    if fails:
        for f in fails:
            print(f"[FAILED] {f}")
    if msgs:
        for m in msgs:
            print(m)
    elif not fails:
        print("(no agent message in this turn yet)")
    print("---")
    print(f"files: {', '.join(edits) if edits else 'none'}")
    print(f"commands: {len(cmds)}")
    if usage:
        bits = ", ".join(f"{k}={v}" for k, v in sorted(usage.items()))
        print(f"tokens: {bits}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("events")
    ap.add_argument("--tail", type=int, default=40, help="show last N action lines")
    ap.add_argument("--full", action="store_true", help="do not truncate agent messages")
    ap.add_argument("--root", default=None, help="strip this prefix from file paths")
    ap.add_argument("--reply", action="store_true",
                    help="print only the latest turn: full agent message + activity footer")
    a = ap.parse_args()

    try:
        agent, session, usage, turns, lines, markers = parse(a.events, a.root)
    except FileNotFoundError:
        print(f"no event log at {a.events}", file=sys.stderr)
        return 1

    if a.reply:
        return print_reply(agent, session, usage, turns, lines, markers)

    print(f"agent={agent or '?'} session={session or '?'} turns_completed={turns} events={len(lines)}")
    shown = lines if a.tail <= 0 else lines[-a.tail :]
    if len(shown) < len(lines):
        print(f"... {len(lines) - len(shown)} earlier lines omitted ...")
    for kind, text in shown:
        body = text if (a.full and kind == "msg") else truncate(text, 160)
        print(f"  [{kind}] {body}")
    if usage:
        bits = ", ".join(f"{k}={v}" for k, v in sorted(usage.items()))
        print(f"tokens: {bits}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
