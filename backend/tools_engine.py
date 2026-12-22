import os
import subprocess
from pathlib import Path
from typing import Any
import httpx

SAFE_APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "explorer": "explorer.exe",
    "chrome": "chrome",
    "edge": "msedge",
    "vscode": "code",
    "code": "code",
    "spotify": "spotify",
}


def open_local_app(app_name: str) -> dict[str, Any]:
    key = app_name.strip().lower()
    target = SAFE_APPS.get(key)
    if not target:
        return {
            "ok": False,
            "error": f"App '{app_name}' is not in the safe-launch list ({', '.join(sorted(SAFE_APPS.keys()))}).",
        }
    try:
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", "", target], shell=False)
        else:
            subprocess.Popen([target])
        return {"ok": True, "message": f"Launched {app_name}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def search_local_files(query: str, limit: int = 8) -> dict[str, Any]:
    q = query.strip().lower()
    if not q:
        return {"ok": False, "results": []}
    home = Path.home()
    roots = [home / "Desktop", home / "Documents", home / "Downloads"]
    matches: list[str] = []
    for root in roots:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if len(matches) >= limit:
                break
            if q in p.name.lower():
                matches.append(str(p))
        if len(matches) >= limit:
            break
    return {"ok": True, "results": matches}


async def web_search(query: str) -> dict[str, Any]:
    q = query.strip()
    if not q:
        return {"ok": False, "summary": "Empty query"}
    url = "https://api.duckduckgo.com/"
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(
            url, params={"q": q, "format": "json", "no_html": 1, "skip_disambig": 1}
        )
        data = res.json()
    abstract = data.get("AbstractText") or ""
    related = " | ".join(
        t.get("Text", "") for t in (data.get("RelatedTopics") or [])[:3] if isinstance(t, dict) and t.get("Text")
    )
    return {
        "ok": True,
        "summary": abstract or related or "No instant summary found.",
        "sourceUrl": data.get("AbstractURL") or "",
    }
