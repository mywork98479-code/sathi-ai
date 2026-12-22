import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / ".data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "sathi.db"
SETTINGS_PATH = DATA_DIR / "settings.json"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                fact TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'general',
                include_in_prompt INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL
            )
            """
        )
        cols = {r[1] for r in conn.execute("PRAGMA table_info(memories)").fetchall()}
        if "include_in_prompt" not in cols:
            conn.execute("ALTER TABLE memories ADD COLUMN include_in_prompt INTEGER NOT NULL DEFAULT 1")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                id TEXT PRIMARY KEY,
                text TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
            )
            """
        )
        conn.commit()


def list_memories() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, fact, category, include_in_prompt, created_at FROM memories ORDER BY created_at DESC"
        ).fetchall()
        return [{**dict(r), "include_in_prompt": bool(r["include_in_prompt"])} for r in rows]


def add_memory(fact: str, category: str = "general") -> dict[str, Any]:
    item = {
        "id": str(uuid.uuid4()),
        "fact": fact.strip(),
        "category": category,
        "include_in_prompt": True,
        "created_at": int(time.time() * 1000),
    }
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO memories (id, fact, category, include_in_prompt, created_at) VALUES (?, ?, ?, 1, ?)",
            (item["id"], item["fact"], item["category"], item["created_at"]),
        )
        conn.commit()
    return item


def toggle_memory_prompt(mem_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE memories SET include_in_prompt = CASE WHEN include_in_prompt = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (mem_id,),
        )
        conn.commit()
        return cur.rowcount > 0


def update_memory(mem_id: str, fact: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE memories SET fact = ? WHERE id = ?", (fact.strip(), mem_id)
        )
        conn.commit()
        return cur.rowcount > 0


def delete_memory(mem_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM memories WHERE id = ?", (mem_id,))
        conn.commit()
        return cur.rowcount > 0


def wipe_all_memories() -> int:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM memories")
        conn.commit()
        return cur.rowcount


def list_reminders() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, text, done, created_at FROM reminders ORDER BY created_at DESC"
        ).fetchall()
        return [{**dict(r), "done": bool(r["done"])} for r in rows]


def add_reminder(text: str) -> dict[str, Any]:
    item = {
        "id": str(uuid.uuid4()),
        "text": text.strip(),
        "done": False,
        "created_at": int(time.time() * 1000),
    }
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO reminders (id, text, done, created_at) VALUES (?, ?, 0, ?)",
            (item["id"], item["text"], item["created_at"]),
        )
        conn.commit()
    return item


def toggle_reminder(rem_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE reminders SET done = CASE WHEN done = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (rem_id,),
        )
        conn.commit()
        return cur.rowcount > 0


def delete_reminder(rem_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM reminders WHERE id = ?", (rem_id,))
        conn.commit()
        return cur.rowcount > 0


def load_settings() -> dict[str, Any]:
    if not SETTINGS_PATH.exists():
        return {}
    try:
        return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(data: dict[str, Any]) -> dict[str, Any]:
    SETTINGS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data
