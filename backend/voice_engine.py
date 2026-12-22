from pathlib import Path
import edge_tts
import httpx

from .db import DATA_DIR

VOICE_PRESETS = {
    "swara-sweet": {"voice": "hi-IN-SwaraNeural", "rate": "+4%", "pitch": "+4Hz", "label": "Swara (Sweet Hinglish/Hindi Female)"},
    "neerja-warm": {"voice": "en-IN-NeerjaNeural", "rate": "+2%", "pitch": "+2Hz", "label": "Neerja (Warm Indian English Female)"},
    "jenny-energetic": {"voice": "en-US-JennyNeural", "rate": "+6%", "pitch": "+3Hz", "label": "Jenny (Energetic Female)"},
    "aria-calm": {"voice": "en-US-AriaNeural", "rate": "-2%", "pitch": "+0Hz", "label": "Aria (Calm Jarvis Female)"},
    "madhur-warm": {"voice": "hi-IN-MadhurNeural", "rate": "+2%", "pitch": "-2Hz", "label": "Madhur (Warm Hinglish/Hindi Male)"},
    "prabhat-calm": {"voice": "en-IN-PrabhatNeural", "rate": "+0%", "pitch": "-2Hz", "label": "Prabhat (Indian English Male)"},
    "guy-energetic": {"voice": "en-US-GuyNeural", "rate": "+3%", "pitch": "-1Hz", "label": "Guy (Energetic Male)"},
    "ryan-jarvis": {"voice": "en-GB-RyanNeural", "rate": "-2%", "pitch": "-4Hz", "label": "Ryan (Jarvis British Male)"},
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


async def check_voicestudio_health(voicestudio_url: str = "http://127.0.0.1:7860") -> dict:
    root = (voicestudio_url or "http://127.0.0.1:7860").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            res = await client.get(f"{root}/health")
            return {"ok": res.status_code < 400, "url": root}
    except Exception as exc:
        return {"ok": False, "url": root, "error": str(exc)}


async def synthesize_voicestudio_tts(
    text: str,
    voicestudio_url: str = "http://127.0.0.1:7860",
    preset_id: str = "swara-sweet",
) -> bytes:
    """Synthesize speech via local VoiceStudio (OmniVoice) with Edge-TTS fallback."""
    root = (voicestudio_url or "http://127.0.0.1:7860").rstrip("/")
    payload = {"text": text[:1500], "voice": preset_id, "language": "auto"}
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            for endpoint in (f"{root}/api/tts", f"{root}/synthesize", f"{root}/v1/audio/speech"):
                try:
                    res = await client.post(endpoint, json=payload)
                    if res.status_code == 200 and res.content:
                        return res.content
                except Exception:
                    continue
    except Exception:
        pass
    return await synthesize_edge_tts(text, preset_id)


MAX_VOICE_SAMPLE_BYTES = 10 * 1024 * 1024
MAX_STT_AUDIO_BYTES = 15 * 1024 * 1024


def detect_audio_ext(raw_bytes: bytes) -> str | None:
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE":
        return ".wav"
    if raw_bytes.startswith(b"ID3") or raw_bytes[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return ".mp3"
    if raw_bytes.startswith(b"OggS"):
        return ".ogg"
    if raw_bytes.startswith(b"\x1a\x45\xdf\xa3"):
        return ".webm"
    return None


def save_voice_sample(raw_bytes: bytes, ext: str = ".wav") -> Path:
    if len(raw_bytes) > MAX_VOICE_SAMPLE_BYTES:
        raise ValueError("Voice sample exceeds 10 MB limit")
    detected = detect_audio_ext(raw_bytes)
    if not detected:
        raise ValueError("Invalid audio content: expected WAV, MP3, OGG, or WebM")
    delete_voice_sample()
    target = DATA_DIR / f"voice_sample{detected}"
    target.write_bytes(raw_bytes)
    return target


def delete_voice_sample() -> bool:
    removed = False
    for p in DATA_DIR.glob("voice_sample*"):
        p.unlink(missing_ok=True)
        removed = True
    return removed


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


import base64


async def transcribe_with_cloud_or_local(
    raw_bytes: bytes,
    mime_type: str = "audio/webm",
    provider: str = "",
    api_key: str = "",
    base_url: str = "",
    model: str = "gemini-3.5-flash-lite",
    language: str = "en",
) -> dict:
    """Transcribe mic audio via local faster-whisper, Gemini audio, or OpenAI Whisper."""
    if len(raw_bytes) > MAX_STT_AUDIO_BYTES:
        return {"ok": False, "error": "Audio input exceeds 15 MB limit"}
    tmp = DATA_DIR / ("stt_input.webm" if "webm" in mime_type else "stt_input.wav")
    tmp.write_bytes(raw_bytes)

    local_res = transcribe_audio_if_available(tmp, language=language)
    if local_res.get("ok"):
        return local_res

    key = api_key.strip()
    if provider == "gemini" and key:
        root = (base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        b64 = base64.b64encode(raw_bytes).decode("ascii")
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                f"{root}/models/{model}:generateContent?key={key}",
                json={
                    "contents": [
                        {
                            "parts": [
                                {"text": "Transcribe this user speech accurately in Hinglish or English. Return ONLY the spoken text."},
                                {"inlineData": {"mimeType": mime_type, "data": b64}},
                            ]
                        }
                    ]
                },
            )
            if res.status_code == 200:
                parts = (res.json().get("candidates") or [{}])[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts).strip()
                return {"ok": True, "text": text, "backend": "gemini-audio"}
            return {"ok": False, "error": f"Gemini STT error ({res.status_code}): {res.text[:200]}"}

    if provider == "openai" and key:
        root = (base_url or "https://api.openai.com/v1").rstrip("/")
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                f"{root}/audio/transcriptions",
                headers={"Authorization": f"Bearer {key}"},
                files={"file": (tmp.name, raw_bytes, mime_type)},
                data={"model": "whisper-1"},
            )
            if res.status_code == 200:
                return {"ok": True, "text": res.json().get("text", "").strip(), "backend": "openai-whisper"}
            return {"ok": False, "error": f"OpenAI STT error ({res.status_code}): {res.text[:200]}"}

    return {
        "ok": False,
        "error": "Mic STT needs either local faster-whisper OR a Gemini/OpenAI API key in Settings.",
    }
