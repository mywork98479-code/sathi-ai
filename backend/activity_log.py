from __future__ import annotations

import json
import shutil
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from .db import DB_PATH, delete_memory, delete_reminder
from .vault import redact_secrets


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_activity_table() -> None:
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS activity_logs (
                id TEXT PRIMARY KEY,
                timestamp INTEGER NOT NULL,
                tool TEXT NOT NULL,
                summary TEXT NOT NULL,
                status TEXT NOT NULL,
                result TEXT NOT NULL,
                rollback_type TEXT NOT NULL DEFAULT '',
                rollback_target TEXT NOT NULL DEFAULT '',
                undone INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        c.commit()


def log_activity(
    tool: str,
    summary: str,
    status: str,
    result: str,
    rollback_type: str = "",
    rollback_target: str = "",
) -> dict[str, Any]:
    init_activity_table()
    entry = {
        "id": str(uuid.uuid4()),
        "timestamp": int(time.time() * 1000),
        "tool": tool,
        "summary": redact_secrets(summary),
        "status": status,
        "result": redact_secrets(result[:400]),
        "rollback_type": rollback_type,
        "rollback_target": rollback_target,
        "undone": False,
    }
    with _conn() as c:
        c.execute(
            """
            INSERT INTO activity_logs
            (id, timestamp, tool, summary, status, result, rollback_type, rollback_target, undone)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                entry["id"],
                entry["timestamp"],
                entry["tool"],
                entry["summary"],
                entry["status"],
                entry["result"],
                entry["rollback_type"],
                entry["rollback_target"],
            ),
        )
        c.commit()
    return entry


def list_activity(limit: int = 50) -> list[dict[str, Any]]:
    init_activity_table()
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM activity_logs ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
        return [{**dict(r), "undone": bool(r["undone"])} for r in rows]


def undo_activity(entry_id: str) -> dict[str, Any]:
    init_activity_table()
    with _conn() as c:
        row = c.execute("SELECT * FROM activity_logs WHERE id = ?", (entry_id,)).fetchone()
        if not row:
            return {"ok": False, "error": "Activity entry not found"}
        if row["undone"]:
            return {"ok": False, "error": "Already undone"}

        rtype = row["rollback_type"]
        rtarget = row["rollback_target"]
        if not rtype or not rtarget:
            return {"ok": False, "error": "This action cannot be automatically rolled back."}

        if rtype == "memory":
            delete_memory(rtarget)
        elif rtype == "reminder":
            delete_reminder(rtarget)
        elif rtype == "dir":
            p = Path(rtarget)
            if p.exists() and p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
        elif rtype == "file":
            p = Path(rtarget)
            if p.exists() and p.is_file():
                p.unlink(missing_ok=True)
        else:
            return {"ok": False, "error": f"Unknown rollback type: {rtype}"}

        c.execute("UPDATE activity_logs SET undone = 1 WHERE id = ?", (entry_id,))
        c.commit()
    return {"ok": True, "undone_id": entry_id, "rollback_type": rtype}
