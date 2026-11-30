"""Claude session dashboard on Posit Connect.

Relays POST tmux/SLURM heartbeats and each session's turn and state (read from
its transcript), and poll for commands; the page reads /api/state. State lives
in memory: run the app as a single process. After a restart the relays refill
it within a minute.
"""
import hashlib
import itertools
import json
import os
import re
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse

# Connect reports the owner's one account under either name: the API key gives
# the NetID form, a browser login the Kellogg email form.
OWNERS = {"kdb5009@ads.northwestern.edu", "lulu.wang@kellogg.northwestern.edu"}
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
ACTIONS = {"send", "keys", "clear", "kill", "spawn", "answer", "tune"}
KEYS = {"Escape", "Enter", "Up", "Down", "1", "2", "3"}
MAX_TEXT = 20_000  # longer messages are refused, never cut
COMMAND_TTL = 600  # queued commands expire after 10 min undelivered


def owner_only(request: Request):
    """Connect has already authenticated the caller; allow only the owner."""
    cred = request.headers.get("RStudio-Connect-Credentials")
    if cred is None:
        if os.environ.get("DASH_DEV") == "1":
            return
        raise HTTPException(401, "no Connect credentials")
    user = json.loads(cred).get("user")
    if user not in OWNERS:
        raise HTTPException(403, f"not the owner: {user!r}")


app = FastAPI(dependencies=[Depends(owner_only)])
PAGE = (Path(__file__).parent / "index.html").read_text()
VERSION = hashlib.sha1(PAGE.encode()).hexdigest()[:12]  # open pages reload when this changes
PAGE = PAGE.replace("__PAGE_VERSION__", VERSION)
sessions = {}  # "host/name" -> session dict
hosts = {}  # host -> {"at", "jobs", "failed"}
# Choices made on the page, shared by every device. Relays keep a copy and send
# it back after a restart, when these dicts start empty.
groups = {}  # "host/name" -> {"id", "label"}: projects chosen by drag and drop
seen = {}  # "host/name" -> done_at of the finished turn marked seen
saved_loaded = False
turns = {}  # "host/name" -> current turn {"prompt", "items", ...}; sessions[...]["turn_rev"] marks its version
commands = []
next_id = itertools.count(1)


def session(host, name):
    return sessions.setdefault(f"{host}/{name}", {"host": host, "name": name, "state": "ready"})


@app.get("/", response_class=HTMLResponse)
def page():
    return PAGE


@app.post("/api/heartbeat")
async def heartbeat(request: Request):
    global saved_loaded
    hb = await request.json()
    host = hb["host"]
    if not saved_loaded and hb.get("saved") is not None:
        groups.update(hb["saved"].get("groups", {}))
        seen.update(hb["saved"].get("seen", {}))
        saved_loaded = True
    hosts[host] = {"at": time.time(), "jobs": hb.get("jobs"), "failed": hb.get("failed")}
    live = set()
    for t in hb["tmux"]:
        live.add(t["name"])
        s = session(host, t["name"])
        s.update(activity=t["activity"], screen=t["screen"], screen_state=t["screen_state"], context=t.get("context"), dialog=t.get("dialog"), launch=t.get("launch"))
        s.setdefault("cwd", t["path"])  # until the turn brings the session's own folder
    for key in [k for k, s in sessions.items() if s["host"] == host and s["name"] not in live]:
        del sessions[key]
        turns.pop(key, None)
        seen.pop(key, None)
    revs = {s["name"]: s["turn_rev"] for s in sessions.values() if s["host"] == host and "turn_rev" in s}
    return {"saved": {"groups": groups, "seen": seen}, "turn_revs": revs}


def snippet(turn):
    """One plain line for a phone tile: the newest text or tool step, else the prompt."""
    for it in reversed(turn["items"]):
        if it["k"] == "text":
            text = it["text"]
        elif it["k"] == "tool":
            text = f"{it['name']}: {it.get('sum', '')}"
        else:
            continue
        return " ".join(re.sub(r"[*_`#>|]+", "", text).split())[:220]
    return (turn.get("prompt") or "")[:220]


@app.post("/api/turn")
async def turn(request: Request):
    t = await request.json()
    s = session(t["host"], t["session"])
    turn = t["turn"]
    turns[f"{t['host']}/{t['session']}"] = turn
    s.update(turn_rev=t["rev"], cwd=t.get("cwd") or s.get("cwd"), state=turn["state"],
             done_at=turn["done_at"], last_at=turn["last_at"], agents=turn["agents"], model=turn.get("model"), snippet=snippet(turn))
    return {"ok": True}


@app.post("/api/dialog")
async def post_dialog(request: Request):
    d = await request.json()
    session(d["host"], d["session"])["dialog"] = d.get("dialog")
    return {"ok": True}


@app.get("/api/turn")
def get_turn(key: str):
    return turns.get(key)


@app.post("/api/group")
async def group(request: Request):
    """Move a session into a project; project null returns it to its folder's project."""
    global saved_loaded
    g = await request.json()
    if g.get("project"):
        groups[g["key"]] = {"id": g["project"], "label": g.get("label") or g["project"]}
    else:
        groups.pop(g["key"], None)
    saved_loaded = True
    return {"ok": True}


@app.post("/api/seen")
async def mark_seen(request: Request):
    """Mark a session's finished turn (its done_at) as seen, for every device."""
    global saved_loaded
    m = await request.json()
    seen[m["key"]] = m["done_at"]
    saved_loaded = True
    return {"ok": True}


@app.get("/api/state")
def state():
    now = time.time()
    for c in commands:
        if c["status"] == "queued" and now - c["created"] > COMMAND_TTL:
            c["status"] = "expired"
    return {"version": VERSION, "now": now, "sessions": list(sessions.values()), "hosts": hosts, "groups": groups, "seen": seen, "commands": commands[-30:]}


@app.post("/api/command")
async def command(request: Request):
    c = await request.json()
    if c.get("host") not in hosts:
        raise HTTPException(400, "unknown host")
    if c.get("action") not in ACTIONS:
        raise HTTPException(400, "unknown action")
    if c["action"] != "spawn" and not NAME_RE.match(c.get("session") or ""):
        raise HTTPException(400, "bad session name")
    if c["action"] == "keys" and c.get("text") not in KEYS:
        raise HTTPException(400, "key not allowed")
    if len(c.get("text") or "") > MAX_TEXT:
        raise HTTPException(400, f"message too long: {len(c['text'])} characters, limit {MAX_TEXT}")
    cmd = {
        "id": next(next_id), "host": c["host"], "session": c.get("session"), "action": c["action"],
        "text": c.get("text") or "", "status": "queued", "created": time.time(), "output": "",
    }
    commands.append(cmd)
    del commands[:-200]
    return cmd


@app.get("/api/commands")
def pending(host: str):
    out = [c for c in commands if c["host"] == host and c["status"] == "queued"]
    for c in out:
        c["status"] = "sent"
    return out


@app.post("/api/commands/{cid}")
async def ack(cid: int, request: Request):
    r = await request.json()
    for c in commands:
        if c["id"] == cid:
            c.update(status="done" if r.get("ok") else "failed", output=(r.get("output") or "")[:2000])
            s = sessions.get(f"{c['host']}/{c['session']}")
            if c["action"] == "tune" and r.get("ok") and s:  # what the menus show until the session restarts
                s["tuned"] = {**(s.get("tuned") or {}), **{k: v for k, v in json.loads(c["text"]).items() if v}}
    return {"ok": True}
