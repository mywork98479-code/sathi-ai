from __future__ import annotations

import ctypes
import re
import sys
from typing import Any

from .db import add_memory, add_reminder
from .tools_engine import SAFE_APPS, open_local_app, search_local_files


def send_media_key(vk_code: int) -> dict[str, Any]:
    if sys.platform != "win32":
        return {"ok": False, "error": "Windows only"}
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.keybd_event(vk_code, 0, 0, 0)
    user32.keybd_event(vk_code, 0, 2, 0)
    return {"ok": True}


def handle_direct_jarvis_intent(text: str, memory_paused: bool = False) -> dict[str, Any] | None:
    """
    Deterministic Hinglish/English Jarvis intent router so common PC tasks
    execute reliably without depending on LLM tag formatting.
    """
    low = text.strip().lower()

    # 1. Volume & Media controls (VK_VOLUME_MUTE=0xAD, DOWN=0xAE, UP=0xAF, PLAY_PAUSE=0xB3)
    if re.search(r"\b(mute|chup|awaaz band)\b", low):
        send_media_key(0xAD)
        return {"handled": True, "reply": "Volume mute toggle kar diya hai.", "tool": "volume_mute", "emotion": "focused"}
    if re.search(r"\b(volume up|awaaz badha|increase volume|louder)\b", low):
        for _ in range(3):
            send_media_key(0xAF)
        return {"handled": True, "reply": "Volume badha diya hai.", "tool": "volume_up", "emotion": "happy"}
    if re.search(r"\b(volume down|awaaz kam|decrease volume|quieter)\b", low):
        for _ in range(3):
            send_media_key(0xAE)
        return {"handled": True, "reply": "Volume kam kar diya hai.", "tool": "volume_down", "emotion": "caring"}
    if re.search(r"\b(play|pause|gaana|music)\b", low) and re.search(r"\b(play|pause|rok|chala)\b", low):
        send_media_key(0xB3)
        return {"handled": True, "reply": "Media play/pause toggle kar diya.", "tool": "media_play_pause", "emotion": "playful"}

    # 2. Open local apps
    for app_key in SAFE_APPS:
        if re.search(rf"\b(open|khol|kholo|launch|start)\b.*\b{re.escape(app_key)}\b", low) or re.search(
            rf"\b{re.escape(app_key)}\b.*\b(open|khol|kholo|chala)\b", low
        ):
            res = open_local_app(app_key)
            if res.get("ok"):
                return {"handled": True, "reply": f"{app_key} open kar diya hai!", "tool": f"open_app:{app_key}", "emotion": "happy"}

    # 3. Direct reminder
    rem_match = re.search(r"(?:remind me to|reminder (?:set karo|lagao|add)[: ]+)\s*(.+)", text, re.I)
    if rem_match:
        rem_text = rem_match.group(1).strip()
        add_reminder(rem_text)
        return {"handled": True, "reply": f'Reminder set kar diya: "{rem_text}"', "tool": "remind", "emotion": "caring"}

    # 4. Direct memory save
    mem_match = re.search(r"(?:yaad rakhna|remember that)\s+(.+)", text, re.I)
    if mem_match and not memory_paused:
        fact = mem_match.group(1).strip()
        add_memory(fact)
        return {"handled": True, "reply": f'Theek hai, yaad rakhungi: "{fact}"', "tool": "remember", "emotion": "caring"}

    # 5. Direct file search
    file_match = re.search(r"(?:search files?|file dhoondo|find file)\s+(.+)", text, re.I)
    if file_match:
        q = file_match.group(1).strip()
        res = search_local_files(q)
        files = res.get("results") or []
        msg = "Mil gayi files:\n" + "\n".join(files) if files else f'"{q}" naam ki koi file Desktop/Documents/Downloads me nahi mili.'
        return {"handled": True, "reply": msg, "tool": "search_files", "emotion": "focused"}

    return None
