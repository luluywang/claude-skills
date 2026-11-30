"""Shared config and HTTP for the dashboard hook and relay (stdlib only, Python 3.8+).

Config file ~/.config/claude-dash/config.json (mode 600):
  {"url": "https://.../content/<guid>/", "key": "<Connect API key>", "host": "mbp"}
"""
import json
import urllib.request
from pathlib import Path

CONFIG = Path.home() / ".config" / "claude-dash" / "config.json"


def load_config():
    return json.loads(CONFIG.read_text()) if CONFIG.exists() else None


def call(cfg, method, path, body=None, timeout=10):
    req = urllib.request.Request(
        cfg["url"].rstrip("/") + "/" + path,
        data=None if body is None else json.dumps(body).encode(),
        method=method,
        headers={"Authorization": "Key " + cfg["key"], "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"null")
