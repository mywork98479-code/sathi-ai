from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")


def resolve_data_dir() -> Path:
    env_dir = os.getenv("SATHI_DATA_DIR", "").strip()
    if env_dir:
        p = Path(env_dir)
    elif os.name == "nt" and os.getenv("APPDATA"):
        p = Path(os.environ["APPDATA"]) / "SathiAI"
    else:
        p = REPO_ROOT / ".data"
    p.mkdir(parents=True, exist_ok=True)
    return p


DATA_DIR = resolve_data_dir()
OLLAMA_URL = os.getenv("SATHI_OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("SATHI_OLLAMA_MODEL", "llama3.2")
HARDWARE_TIER = os.getenv("SATHI_HARDWARE_TIER", "cpu").strip().lower()
PORT = int(os.getenv("PORT", "3001"))


def setup_logging() -> None:
    log_dir = DATA_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "sathi.log"
    root = logging.getLogger("sathi")
    if root.handlers:
        return
    root.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")
    fh = RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    root.addHandler(fh)
