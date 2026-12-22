from __future__ import annotations

import ctypes
import subprocess
import sys
from pathlib import Path
from typing import Any

from .db import DATA_DIR

_DPI_AWARE = False


def ensure_dpi_aware() -> None:
    global _DPI_AWARE
    if _DPI_AWARE or sys.platform != "win32":
        return
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    set_ctx = getattr(user32, "SetProcessDpiAwarenessContext", None)
    if set_ctx and set_ctx(ctypes.c_void_p(-4)):
        _DPI_AWARE = True


def get_screen_info() -> dict[str, Any]:
    if sys.platform != "win32":
        return {"ok": True, "width": 1920, "height": 1080, "active_window": "unknown"}
    ensure_dpi_aware()
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    width = user32.GetSystemMetrics(0)
    height = user32.GetSystemMetrics(1)
    hwnd = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, buf, 256)
    return {
        "ok": True,
        "width": int(width),
        "height": int(height),
        "active_window": buf.value or "Desktop",
    }


def capture_screen_png() -> dict[str, Any]:
    out_path = DATA_DIR / "screen_latest.png"
    if sys.platform != "win32":
        return {"ok": False, "error": "Screen capture currently implemented for Windows"}
    ps_script = (
        "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
        "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$bmp=New-Object System.Drawing.Bitmap($b.Width,$b.Height); "
        "$g=[System.Drawing.Graphics]::FromImage($bmp); "
        "$g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size); "
        f"$bmp.Save('{str(out_path)}',[System.Drawing.Imaging.ImageFormat]::Png); "
        "$g.Dispose(); $bmp.Dispose()"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if proc.returncode != 0 or not out_path.exists():
        return {"ok": False, "error": proc.stderr or "Failed to capture screen"}
    return {"ok": True, "path": str(out_path), "bytes": out_path.stat().st_size}


def perform_gui_action(
    action: str,
    x: int = 0,
    y: int = 0,
    text: str = "",
    dry_run: bool = True,
) -> dict[str, Any]:
    act = action.strip().lower()
    if act not in {"click", "move", "type", "scroll"}:
        return {"ok": False, "error": f"Unsupported GUI action: {action}"}

    if dry_run:
        return {
            "ok": True,
            "mode": "dry_run",
            "action": act,
            "x": x,
            "y": y,
            "text": text,
            "message": f"Dry-run planned: {act} at ({x}, {y})",
        }

    if sys.platform != "win32":
        return {"ok": False, "error": "Native Win32 GUI input only runs on Windows"}

    ensure_dpi_aware()
    user32 = ctypes.WinDLL("user32", use_last_error=True)

    if act in {"move", "click"}:
        user32.SetCursorPos(int(x), int(y))
        if act == "click":
            user32.mouse_event(0x0002, 0, 0, 0, 0)  # LEFTDOWN
            user32.mouse_event(0x0004, 0, 0, 0, 0)  # LEFTUP
    elif act == "scroll":
        user32.mouse_event(0x0800, 0, 0, int(y or -120), 0)  # WHEEL

    return {"ok": True, "mode": "executed", "action": act, "x": x, "y": y}
