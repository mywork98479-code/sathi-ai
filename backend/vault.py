from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import json
import logging
import os
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("sathi.ai.vault")

SUPPORTED_PROVIDERS = (
    "openai",
    "gemini",
    "anthropic",
    "groq",
    "openrouter",
    "elevenlabs",
    "custom",
)


class _DataBlob(ctypes.Structure):
    _fields_ = [
        ("cbData", ctypes.wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _dpapi_protect(raw: bytes) -> str:
    if os.name != "nt":
        return base64.b64encode(raw).decode("ascii")
    blob_in = _DataBlob(len(raw), ctypes.create_string_buffer(raw, len(raw)))
    blob_out = _DataBlob()
    if not ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(blob_in), "SathiAIVault", None, None, None, 0, ctypes.byref(blob_out)
    ):
        raise RuntimeError("Windows DPAPI CryptProtectData failed")
    try:
        return base64.b64encode(ctypes.string_at(blob_out.pbData, blob_out.cbData)).decode("ascii")
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def _dpapi_unprotect(b64_text: str) -> bytes:
    raw = base64.b64decode(b64_text.encode("ascii"))
    if os.name != "nt":
        return raw
    blob_in = _DataBlob(len(raw), ctypes.create_string_buffer(raw, len(raw)))
    blob_out = _DataBlob()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    ):
        raise RuntimeError("Windows DPAPI CryptUnprotectData failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def redact_secrets(text: str) -> str:
    s = re.sub(r"sk-[A-Za-z0-9_-]{8,}", "sk-••••", text)
    s = re.sub(r"AIza[A-Za-z0-9_-]{8,}", "AIza••••", s)
    return s


def mask_secret(secret: str) -> str:
    s = secret.strip()
    if len(s) <= 6:
        return "••••••"
    return f"{s[:3]}••••{s[-4:]}"


class ApiKeyVault:
    def __init__(self, vault_path: Path) -> None:
        self.vault_path = vault_path
        self.vault_path.parent.mkdir(parents=True, exist_ok=True)

    def _read_raw(self) -> dict[str, Any]:
        if not self.vault_path.exists():
            return {"providers": {}}
        try:
            return json.loads(self.vault_path.read_text(encoding="utf-8"))
        except Exception:
            return {"providers": {}}

    def set_key(
        self, provider: str, api_key: str, enabled: bool = True, base_url: str = "", model: str = ""
    ) -> dict[str, Any]:
        if provider not in SUPPORTED_PROVIDERS:
            raise ValueError(f"Unsupported provider: {provider}")
        data = self._read_raw()
        encrypted = _dpapi_protect(api_key.strip().encode("utf-8")) if api_key.strip() else ""
        existing = data["providers"].get(provider, {})
        data["providers"][provider] = {
            "encrypted_key": encrypted or existing.get("encrypted_key", ""),
            "enabled": enabled,
            "base_url": base_url.strip(),
            "model": model.strip(),
        }
        self.vault_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return self.get_masked_summary().get(provider, {})

    def delete_key(self, provider: str) -> bool:
        data = self._read_raw()
        if provider in data["providers"]:
            del data["providers"][provider]
            self.vault_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            return True
        return False

    def get_secret(self, provider: str) -> dict[str, Any] | None:
        data = self._read_raw()
        entry = data["providers"].get(provider)
        if not entry or not entry.get("enabled") or not entry.get("encrypted_key"):
            return None
        key = _dpapi_unprotect(entry["encrypted_key"]).decode("utf-8")
        return {
            "provider": provider,
            "api_key": key,
            "base_url": entry.get("base_url", ""),
            "model": entry.get("model", ""),
        }

    def get_masked_summary(self) -> dict[str, Any]:
        data = self._read_raw()
        out: dict[str, Any] = {}
        for prov, entry in data.get("providers", {}).items():
            enc = entry.get("encrypted_key", "")
            masked = ""
            if enc:
                try:
                    masked = mask_secret(_dpapi_unprotect(enc).decode("utf-8"))
                except Exception:
                    masked = "••••••"
            out[prov] = {
                "provider": prov,
                "has_key": bool(enc),
                "masked_key": masked,
                "enabled": bool(entry.get("enabled", False)),
                "base_url": entry.get("base_url", ""),
                "model": entry.get("model", ""),
            }
        return out
