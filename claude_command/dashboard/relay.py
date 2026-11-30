#!/usr/bin/env python3
"""Dashboard relay: one per machine, run inside tmux session "dash-relay".

Every POLL seconds it fetches queued commands and runs them in tmux, and sends
the current turn of each session whose transcript changed; every HEARTBEAT
seconds it reports tmux sessions (with screen tails) and, where SLURM exists,
running and recently failed jobs.
"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dialog  # noqa: E402
import turns  # noqa: E402
from dashlib import call, load_config  # noqa: E402

POLL = 3
HEARTBEAT = 60
SELF = "dash-relay"
SCRIPTS = Path.home() / "claude_command"
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
KEYS = {"Escape", "Enter", "Up", "Down", "1", "2", "3"}
FAILED = "FAILED,TIMEOUT,OUT_OF_MEMORY,NODE_FAIL,CANCELLED"
MODEL_RE = re.compile(r"^(opus|sonnet|fable|haiku)(\[1m\])?$")
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
SETTINGS = Path.home() / ".claude" / "settings.json"  # /model and /effort also save themselves here as defaults
SAVED = Path.home() / ".config" / "claude-dash" / "saved.json"  # backup of page choices: projects, seen marks


def sh(args, timeout=30):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).strip()


def panes():
    """Session name -> (pane id, last activity, current path, pane pid), first pane of each session."""
    _, out = sh(["tmux", "list-panes", "-a", "-F", "#S\t#{pane_id}\t#{session_activity}\t#{pane_current_path}\t#{pane_pid}"])
    found = {}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) == 5 and parts[0] != SELF:
            found.setdefault(parts[0], (parts[1], int(parts[2]), parts[3], int(parts[4])))
    return found


def screen_state(screen):
    tail = "\n".join(screen.splitlines()[-15:]).lower()
    if "esc to interrupt" in tail:
        return "working"
    if "do you want to" in tail or "❯ 1." in tail:
        return "needs_you"
    return "ready"


def launch_args(pid, kids, cmds):
    """{"model", "effort"} from the command line of the claude process under a pane (None where not given)."""
    todo = [pid]
    while todo:
        p = todo.pop()
        args = cmds.get(p, "").split()
        if args and args[0].endswith("/claude"):
            get = lambda flag: args[args.index(flag) + 1] if flag in args[:-1] else None
            return {"model": get("--model"), "effort": get("--effort")}
        todo.extend(kids.get(p, []))
    return None


def tmux_report():
    out = []
    kids = turns.children()
    _, ps = sh(["ps", "-A", "-o", "pid=,command="])
    cmds = {int(l.split(None, 1)[0]): l.split(None, 1)[1] for l in ps.splitlines() if len(l.split(None, 1)) == 2}
    for name, (pane, activity, path, pid) in panes().items():
        _, screen = sh(["tmux", "capture-pane", "-p", "-t", pane])
        screen = "\n".join(screen.rstrip().splitlines()[-30:])
        ctx = re.search(r"(\d+)% context remaining", screen)
        out.append({"name": name, "activity": activity, "path": path, "screen": screen, "dialog": dialog.parse(screen), "launch": launch_args(pid, kids, cmds),
                    "screen_state": screen_state(screen), "context": int(ctx.group(1)) if ctx else None})
    return out


def slurm_report():
    if not shutil.which("squeue"):
        return None, None
    _, q = sh(["squeue", "--me", "-h", "-o", "%i|%j|%T|%M|%l|%R"])
    jobs = [dict(zip(("id", "name", "state", "elapsed", "limit", "reason"), l.split("|"))) for l in q.splitlines() if l]
    _, a = sh(["sacct", "-X", "-n", "-P", "-S", "now-24hours", "--state", FAILED, "-o", "JobID,JobName,State,Elapsed,End"])
    failed = [dict(zip(("id", "name", "state", "elapsed", "end"), l.split("|"))) for l in a.splitlines() if l]
    return jobs, failed


def send_turns(cfg, sent):
    """Post the current turn of every session whose transcript changed since `sent` (name -> rev)."""
    kids = turns.children()
    for name, (_, _, _, pid) in panes().items():
        p, cwd = turns.transcript(pid, kids)
        if not p:
            continue
        rev = f"{p.name}:{p.stat().st_mtime_ns}:{len(turns.background_agents(p))}"
        if sent.get(name) != rev:
            call(cfg, "POST", "api/turn", {"host": cfg["host"], "session": name, "rev": rev, "cwd": cwd, "turn": turns.current_turn(p)}, timeout=20)
            sent[name] = rev


def send_dialogs(cfg, seen):
    """Post each session's open dialog when it appears, changes or closes (`seen`: name -> sig)."""
    for name, (pane, _, _, _) in panes().items():
        _, screen = sh(["tmux", "capture-pane", "-p", "-t", pane])
        d = dialog.parse(screen)
        sig = d and d["sig"]
        if seen.get(name, "") != sig:
            call(cfg, "POST", "api/dialog", {"host": cfg["host"], "session": name, "dialog": d}, timeout=20)
            seen[name] = sig


def run(cmd):
    action, name, text = cmd["action"], cmd.get("session") or "", cmd.get("text") or ""
    if action == "spawn":
        return spawn(cmd["host"], json.loads(text))
    live = panes()
    if not NAME_RE.match(name) or name not in live:
        return False, f"no tmux session named {name!r}"
    pane = live[name][0]
    if action == "send":
        return type_line(pane, text)
    if action == "keys":
        if text not in KEYS:
            return False, f"key {text!r} not allowed"
        code, out = sh(["tmux", "send-keys", "-t", pane, text])
        return code == 0, out
    if action == "tune":
        return tune(pane, json.loads(text))
    if action == "answer":
        return answer(pane, json.loads(text))
    if action in ("clear", "kill"):
        return run_script(f"{action}.sh", [name])
    return False, f"unknown action {action!r}"


def type_line(pane, text):
    sh(["tmux", "send-keys", "-t", pane, "C-u"])
    sh(["tmux", "send-keys", "-t", pane, "-l", "--", " ".join(text.split())])
    time.sleep(0.3)
    code, out = sh(["tmux", "send-keys", "-t", pane, "Enter"])
    return code == 0, out


def answer(pane, req):
    """Press keys in an open dialog, then type free text, if the dialog on screen is still the one the page drew."""
    _, screen = sh(["tmux", "capture-pane", "-p", "-t", pane])
    d = dialog.parse(screen)
    if not d or d["sig"] != req.get("sig"):
        return False, "the dialog changed on screen; look again"
    keys = req.get("keys") or []
    if not keys or not all(k == "Tab" or (len(k) == 1 and k in "123456789") for k in keys):
        return False, f"bad keys {keys!r}"
    for k in keys:
        sh(["tmux", "send-keys", "-t", pane, k])
        time.sleep(0.5)
    if req.get("text"):
        return type_line(pane, req["text"])
    return True, "answered"


def tune(pane, req):
    """Switch a session's model and/or effort with /model and /effort, keeping the saved defaults.

    Both commands also write themselves into settings.json as the default for new
    sessions, so the file is put back afterwards. Only at an idle prompt: typed while
    Claude works, the command would run later, after the file is restored."""
    model, effort = req.get("model"), req.get("effort")
    if (model and not MODEL_RE.match(model)) or (effort and effort not in EFFORTS) or not (model or effort):
        return False, f"bad model or effort: {req!r}"
    _, screen = sh(["tmux", "capture-pane", "-p", "-t", pane])
    if screen_state(screen) == "working" or dialog.parse(screen):
        return False, "the session is busy; change the model when it is idle"
    before = SETTINGS.read_bytes() if SETTINGS.exists() else None
    try:
        for cmd in ([f"/model {model}"] if model else []) + ([f"/effort {effort}"] if effort else []):
            type_line(pane, cmd)
            time.sleep(2.5)
    finally:
        if before is not None and SETTINGS.read_bytes() != before:
            SETTINGS.write_bytes(before)
    _, screen = sh(["tmux", "capture-pane", "-p", "-t", pane])
    done = [l.strip(" ⎿") for l in screen.splitlines() if "Set model to" in l or "Set effort level to" in l]
    return bool(done), " · ".join(d.split(" (saved")[0].split(" and saved")[0] for d in done[-2:]) or "no confirmation on screen"


def spawn(host, req):
    """A folder or shortcut goes to spawn.sh; anything else (a sentence, a wrong name) goes to <host>-control."""
    target = (req.get("dir") or "").strip()
    args = [target] + [x for k in ("name", "model", "effort") if req.get(k) for x in (f"--{k}", req[k].strip())]
    code, check = sh(["bash", str(SCRIPTS / "spawn.sh"), *args, "--dry-run"])
    if code == 0:
        return run_script("spawn.sh", args, timeout=120)
    control = f"{host}-control"
    live = panes()
    if control not in live:
        return False, check
    extra = "".join(f" {k.capitalize()}: {req[k].strip()}." for k in ("name", "model", "effort") if req.get(k))
    ok, out = type_line(live[control][0], f"Dashboard spawn request: {target}.{extra}")
    if not ok:
        return False, out
    return True, f"Not a folder or shortcut, so {control} got the request. Watch {control} for the new session."


def run_script(script, args, timeout=60):
    code, out = sh(["bash", str(SCRIPTS / script), *args], timeout=timeout)
    return code == 0, out[-2000:]


def main():
    cfg = load_config()
    last_beat, sent, seen = 0, {}, {}
    while True:
        try:
            if time.time() - last_beat > HEARTBEAT:
                jobs, failed = slurm_report()
                saved = json.loads(SAVED.read_text()) if SAVED.exists() else None
                r_tmux = tmux_report()
                r = call(cfg, "POST", "api/heartbeat", {"host": cfg["host"], "tmux": r_tmux, "jobs": jobs, "failed": failed, "saved": saved}, timeout=20)
                SAVED.write_text(json.dumps(r["saved"]))
                sent = r["turn_revs"]  # the server's view, so a restarted app gets every turn again
                seen = {t["name"]: t["dialog"] and t["dialog"]["sig"] for t in r_tmux}
                last_beat = time.time()
            send_turns(cfg, sent)
            send_dialogs(cfg, seen)
            for cmd in call(cfg, "GET", "api/commands?host=" + cfg["host"]):
                try:
                    ok, out = run(cmd)
                except Exception as e:  # a timeout or bad request must still reach the page
                    ok, out = False, f"relay error: {e}"
                print(time.strftime("%H:%M:%S"), cmd["action"], cmd.get("session"), "ok" if ok else "FAILED", out[:200], flush=True)
                call(cfg, "POST", f"api/commands/{cmd['id']}", {"ok": ok, "output": out})
                last_beat = 0  # report the new state at once
        except Exception as e:
            print(time.strftime("%H:%M:%S"), "error:", e, flush=True)
            time.sleep(15)
        time.sleep(POLL)


if __name__ == "__main__":
    main()
