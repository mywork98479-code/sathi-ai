from io import BytesIO
from pathlib import Path
from typing import Optional
import zipfile
import httpx

from .db import DATA_DIR

ALLOWED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm", ".vrm", ".glb"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_AVATAR_BYTES = 30 * 1024 * 1024


def detect_image_ext(raw_bytes: bytes, filename: str = "") -> str | None:
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Avatar image exceeds 5 MB limit")
        return ".png"
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Avatar image exceeds 5 MB limit")
        return ".jpg"
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Avatar image exceeds 5 MB limit")
        return ".webp"
    if len(raw_bytes) > MAX_AVATAR_BYTES:
        raise ValueError("Avatar file exceeds 30 MB limit")
    lower = filename.lower()
    if (len(raw_bytes) >= 8 and raw_bytes[4:8] == b"ftyp") or lower.endswith(".mp4"):
        return ".mp4"
    if raw_bytes.startswith(b"\x1a\x45\xdf\xa3") or lower.endswith(".webm"):
        return ".webm"
    if lower.endswith(".vrm"):
        return ".vrm"
    if lower.endswith(".glb") or raw_bytes[:4] == b"glTF":
        return ".glb"
    return None


def get_saved_avatar_path() -> Optional[Path]:
    for ext in ALLOWED_EXTS:
        p = DATA_DIR / f"avatar{ext}"
        if p.exists():
            return p
    return None


def save_uploaded_avatar(raw_bytes: bytes, filename: str) -> Path:
    if len(raw_bytes) > MAX_AVATAR_BYTES:
        raise ValueError("Avatar file exceeds 30 MB limit")
    lower = filename.lower()
    if lower.endswith(".zip") or raw_bytes[:2] == b"PK":
        with zipfile.ZipFile(BytesIO(raw_bytes)) as zf:
            for name in zf.namelist():
                if name.endswith("/"):
                    continue
                low_entry = name.lower()
                for cand in (".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm", ".vrm", ".glb"):
                    if low_entry.endswith(cand):
                        extracted = zf.read(name)
                        if len(extracted) > MAX_AVATAR_BYTES:
                            raise ValueError("Extracted avatar exceeds 30 MB limit")
                        delete_saved_avatar()
                        target = DATA_DIR / f"avatar{'.jpg' if cand == '.jpeg' else cand}"
                        target.write_bytes(extracted)
                        return target
        raise ValueError("ZIP contains no supported avatar (.png, .jpg, .webp, .mp4, .webm, .vrm)")

    ext = detect_image_ext(raw_bytes, filename)
    if not ext:
        raise ValueError("Invalid avatar: only PNG, JPG, WEBP, MP4, WEBM, VRM, or ZIP are accepted")
    delete_saved_avatar()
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
