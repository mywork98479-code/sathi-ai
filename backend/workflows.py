from __future__ import annotations

import json
import sqlite3
import time
import uuid
from typing import Any

from .db import DB_PATH


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_workflows_table() -> None:
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS workflows (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                steps_json TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )
        c.commit()


def save_workflow(name: str, steps: list[dict[str, Any]]) -> dict[str, Any]:
    init_workflows_table()
    item = {
        "id": str(uuid.uuid4()),
        "name": name.strip(),
        "steps": steps,
        "created_at": int(time.time() * 1000),
    }
    with _conn() as c:
        c.execute(
            "INSERT INTO workflows (id, name, steps_json, created_at) VALUES (?, ?, ?, ?)",
            (item["id"], item["name"], json.dumps(steps), item["created_at"]),
        )
        c.commit()
    return item


def list_workflows() -> list[dict[str, Any]]:
    init_workflows_table()
    with _conn() as c:
        rows = c.execute(
            "SELECT id, name, steps_json, created_at FROM workflows ORDER BY created_at DESC"
        ).fetchall()
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "steps": json.loads(r["steps_json"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]


def get_workflow(wf_id: str) -> dict[str, Any] | None:
    init_workflows_table()
    with _conn() as c:
        r = c.execute("SELECT * FROM workflows WHERE id = ?", (wf_id,)).fetchone()
        if not r:
            return None
        return {
            "id": r["id"],
            "name": r["name"],
            "steps": json.loads(r["steps_json"]),
            "created_at": r["created_at"],
        }


def delete_workflow(wf_id: str) -> bool:
    init_workflows_table()
    with _conn() as c:
        cur = c.execute("DELETE FROM workflows WHERE id = ?", (wf_id,))
        c.commit()
        return cur.rowcount > 0


_LIVE_RECORDER: dict[str, Any] = {"active": False, "steps": [], "mouse": None, "kb": None}


def start_live_recording() -> dict[str, Any]:
    try:
        from pynput import keyboard, mouse  # type: ignore
    except ImportError:
        return {"ok": False, "error": "pynput not installed; use manual step recording or pip install pynput"}

    _LIVE_RECORDER["steps"] = []
    _LIVE_RECORDER["active"] = True

    def on_click(x, y, _button, pressed):
        if pressed and _LIVE_RECORDER["active"]:
            _LIVE_RECORDER["steps"].append({"action": "click", "x": int(x), "y": int(y)})

    def on_press(key):
        if not _LIVE_RECORDER["active"]:
            return
        ch = getattr(key, "char", None)
        if ch and ch.isprintable():
            _LIVE_RECORDER["steps"].append({"action": "type", "text": ch})
        elif str(key) == "Key.space":
            _LIVE_RECORDER["steps"].append({"action": "type", "text": " "})
        elif str(key) == "Key.enter":
            _LIVE_RECORDER["steps"].append({"action": "type", "text": "\n"})

    m = mouse.Listener(on_click=on_click)
    k = keyboard.Listener(on_press=on_press)
    m.start()
    k.start()
    _LIVE_RECORDER["mouse"] = m
    _LIVE_RECORDER["kb"] = k
    return {"ok": True, "recording": True}


def stop_live_recording(name: str) -> dict[str, Any]:
    _LIVE_RECORDER["active"] = False
    for key in ("mouse", "kb"):
        if _LIVE_RECORDER[key]:
            _LIVE_RECORDER[key].stop()
            _LIVE_RECORDER[key] = None
    steps = list(_LIVE_RECORDER["steps"])
    saved = save_workflow(name, steps)
    return {"ok": True, "workflow": saved}
