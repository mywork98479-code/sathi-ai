from pathlib import Path
from typing import Optional
import httpx

from .db import DATA_DIR

ALLOWED_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_AVATAR_BYTES = 5 * 1024 * 1024


def detect_image_ext(raw_bytes: bytes) -> str | None:
    if len(raw_bytes) > MAX_AVATAR_BYTES:
        raise ValueError("Avatar image exceeds 5 MB limit")
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return ".webp"
    return None


def get_saved_avatar_path() -> Optional[Path]:
    for ext in ALLOWED_EXTS:
        p = DATA_DIR / f"avatar{ext}"
        if p.exists():
            return p
    return None


def save_uploaded_avatar(raw_bytes: bytes, filename: str) -> Path:
    ext = detect_image_ext(raw_bytes)
    if not ext:
        raise ValueError("Invalid image content: only PNG, JPG, or WEBP magic bytes are accepted")
    for old_ext in ALLOWED_EXTS:
        old = DATA_DIR / f"avatar{old_ext}"
        if old.exists():
            old.unlink(missing_ok=True)
    target = DATA_DIR / f"avatar{ext}"
    target.write_bytes(raw_bytes)
    return target


def delete_saved_avatar() -> bool:
    removed = False
    for ext in ALLOWED_EXTS:
        p = DATA_DIR / f"avatar{ext}"
        if p.exists():
            p.unlink(missing_ok=True)
            removed = True
    return removed


async def render_liveportrait_if_configured(
    audio_bytes: bytes, liveportrait_url: str = ""
) -> Optional[dict]:
    """
    Modular hook for optional local LivePortrait / MuseTalk GPU server.
    If no GPU server URL is configured, frontend uses CSS/canvas breathing + audio-reactive glow.
    """
    if not liveportrait_url.strip():
        return None
    avatar_path = get_saved_avatar_path()
    if not avatar_path:
        return None
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            files = {
                "image": (avatar_path.name, avatar_path.read_bytes(), "image/png"),
                "audio": ("speech.mp3", audio_bytes, "audio/mpeg"),
            }
            res = await client.post(liveportrait_url.rstrip("/") + "/animate", files=files)
            if res.status_code == 200:
                return res.json()
    except Exception:
        return None
    return None
