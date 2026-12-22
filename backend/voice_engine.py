from pathlib import Path
import edge_tts
import httpx

from .db import DATA_DIR

VOICE_PRESETS = {
    "swara-sweet": {"voice": "hi-IN-SwaraNeural", "rate": "+4%", "pitch": "+4Hz", "label": "Swara (Sweet Hinglish/Hindi Female)"},
    "neerja-warm": {"voice": "en-IN-NeerjaNeural", "rate": "+2%", "pitch": "+2Hz", "label": "Neerja (Warm Indian English Female)"},
    "jenny-energetic": {"voice": "en-US-JennyNeural", "rate": "+6%", "pitch": "+3Hz", "label": "Jenny (Energetic Female)"},
    "aria-calm": {"voice": "en-US-AriaNeural", "rate": "-2%", "pitch": "+0Hz", "label": "Aria (Calm Jarvis Female)"},
}

VOICE_SAMPLE_PATH = DATA_DIR / "voice_sample.wav"


async def synthesize_edge_tts(text: str, preset_id: str = "swara-sweet") -> bytes:
    preset = VOICE_PRESETS.get(preset_id, VOICE_PRESETS["swara-sweet"])
    communicate = edge_tts.Communicate(
        text=text[:1500],
        voice=preset["voice"],
        rate=preset["rate"],
        pitch=preset["pitch"],
    )
    chunks: list[bytes] = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.append(chunk["data"])
    return b"".join(chunks)


async def synthesize_openai_tts(
    text: str, api_key: str, base_url: str = "https://api.openai.com/v1", voice: str = "nova"
) -> bytes:
    root = base_url.rstrip("/")
    async with httpx.AsyncClient(timeout=30.0) as client:
        res = await client.post(
            f"{root}/audio/speech",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            json={
                "model": "tts-1",
                "voice": voice,
                "input": text[:1500],
                "response_format": "mp3",
            },
        )
        res.raise_for_status()
        return res.content


def save_voice_sample(raw_bytes: bytes, ext: str = ".wav") -> Path:
    target = DATA_DIR / f"voice_sample{ext}"
    target.write_bytes(raw_bytes)
    return target


def transcribe_audio_if_available(audio_path: Path, language: str = "en") -> dict:
    """
    Optional faster-whisper local STT hook.
    Gracefully reports unavailable if faster-whisper is not installed yet.
    """
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        return {
            "ok": False,
            "error": "faster-whisper not installed. Browser mic STT is active, or pip install faster-whisper for offline Whisper.",
        }

    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(audio_path), language=language)
    text = " ".join(seg.text.strip() for seg in segments).strip()
    return {"ok": True, "text": text, "language": info.language}
