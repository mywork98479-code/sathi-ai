from __future__ import annotations

from typing import Any


def check_wake_word_support(wake_phrase: str = "hey sathi") -> dict[str, Any]:
    """
    Checks optional local wake-word engines (openwakeword / pvporcupine).
    Falls back to continuous Call Mode / Alt+M hotkey when native models aren't installed.
    """
    oww = False
    porcupine = False
    try:
        import openwakeword  # type: ignore  # noqa: F401

        oww = True
    except ImportError:
        pass
    try:
        import pvporcupine  # type: ignore  # noqa: F401

        porcupine = True
    except ImportError:
        pass
    return {
        "wake_phrase": wake_phrase,
        "openwakeword": oww,
        "porcupine": porcupine,
        "fallback": "Call Mode + Alt+M",
    }
