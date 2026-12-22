from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger("sathi.ai.automation")

ROOT_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = ROOT_DIR / "workspace"
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)


def safe_workspace_path(rel_path: str) -> Path:
    clean = rel_path.strip().lstrip("/\\")
    if not clean:
        raise ValueError("Empty path")
    root_resolved = WORKSPACE_DIR.resolve()
    raw_target = WORKSPACE_DIR / clean

    # Reject symlinks anywhere along the path before resolving
    cur = WORKSPACE_DIR
    for part in Path(clean).parts:
        cur = cur / part
        if cur.exists() and cur.is_symlink():
            raise ValueError("Symlinks are not allowed inside workspace")

    target = raw_target.resolve()
    if not target.is_relative_to(root_resolved):
        raise ValueError("Path escapes workspace directory")
    return target


def write_project_file(rel_path: str, content: str) -> dict[str, Any]:
    target = safe_workspace_path(rel_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    logger.info("Wrote project file: %s (%d bytes)", target, len(content))
    return {"ok": True, "path": str(target), "bytes": len(content)}


def scaffold_app(app_name: str, template: str = "html-tailwind") -> dict[str, Any]:
    slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in app_name.strip().lower()).strip("-") or "my-app"
    app_dir = safe_workspace_path(slug)
    app_dir.mkdir(parents=True, exist_ok=True)

    if template == "python-fastapi":
        write_project_file(
            f"{slug}/main.py",
            'from fastapi import FastAPI\n\napp = FastAPI()\n\n@app.get("/")\ndef root():\n    return {"message": "Hello from Sathi-built FastAPI app!"}\n',
        )
        write_project_file(f"{slug}/requirements.txt", "fastapi\nuvicorn\n")
    elif template == "node-cli":
        write_project_file(
            f"{slug}/index.mjs",
            'console.log("Hello from Sathi-built Node app!");\n',
        )
        write_project_file(
            f"{slug}/package.json",
            f'{{\n  "name": "{slug}",\n  "version": "1.0.0",\n  "type": "module",\n  "scripts": {{ "start": "node index.mjs" }}\n}}\n',
        )
    else:
        write_project_file(
            f"{slug}/index.html",
            f'<!doctype html>\n<html><head><meta charset="utf-8"><title>{slug}</title>'
            '<script src="https://cdn.tailwindcss.com"></script></head>'
            f'<body class="bg-slate-950 text-white min-h-screen flex items-center justify-center">'
            f'<div class="p-8 rounded-2xl bg-slate-900 border border-slate-800 text-center">'
            f'<h1 class="text-2xl font-bold">{slug}</h1>'
            '<p class="text-slate-400 mt-2">Built autonomously by Sathi AI.</p></div></body></html>\n',
        )

    return {"ok": True, "app_dir": str(app_dir), "template": template}


DESTRUCTIVE_PATTERNS = (
    "rm -rf",
    "rm ",
    "rmdir",
    "remove-item",
    "ri ",
    "clear-content",
    "stop-process",
    "invoke-expression",
    "iex ",
    "format ",
    "del ",
    "erase ",
    "rd ",
    "shutdown",
    "reg delete",
    "diskpart",
    " -enc ",
)


def run_approved_shell(command: str, cwd: str = "") -> dict[str, Any]:
    low = command.lower()
    if any(pat in low for pat in DESTRUCTIVE_PATTERNS):
        return {"ok": False, "error": "Blocked potentially destructive shell pattern"}
    work_dir = safe_workspace_path(cwd) if cwd.strip() else WORKSPACE_DIR
    try:
        proc = subprocess.run(
            command,
            shell=True,
            cwd=str(work_dir),
            capture_output=True,
            text=True,
            timeout=30,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-1500:],
            "stderr": proc.stderr[-1500:],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
