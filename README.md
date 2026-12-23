# Sathi AI

> A customizable, voice-first AI companion with user-created avatars, editable memory, and optional assistant tools — built for **Hinglish & English**.

## Demo & Workflow Walkthrough

1. **Floating Desktop Widget:** Transparent, always-on-top Electron window (`Ctrl+Shift+Space` to show/hide, `Alt+M` for Push-to-Talk mic, right-click tray icon to mute/unmute).
2. **Safety-First Tool Approval & Undo:** Low-risk actions (`open_app`, `web_search`) run smoothly; high-risk actions (`scaffold_app`, `create_video`, `screen_capture`, `shell`, `delete_file`, `send_email`) require explicit **Allow Once / Allow for Session / Deny** confirmation and are recorded in the **Activity Log & Undo** panel.
3. **Full Privacy & Memory Control:** View, edit, pause, or wipe all SQLite memories, and delete uploaded photos or voice samples anytime in Settings.

## Prerequisites & Supported Versions

- **OS:** Windows 10 / Windows 11 (x64)
- **Python:** 3.10+ (tested on Python 3.12.10)
- **Node.js:** 20+ (tested on Node.js 26.15.1)
- **Optional Local LLM:** [Ollama](https://ollama.com) (`ollama pull llama3.2`) for zero-key offline usage
- **Optional Video/GPU:** `ffmpeg` on `PATH` for MP4 rendering; NVIDIA CUDA GPU for MuseTalk

## Features

- **Voice-First Companion (Male & Female):** Free **Edge-TTS Neural Voices** (`Swara`, `Neerja`, `Jenny`, `Aria`, `Madhur`, `Prabhat`, `Guy`, `Ryan`), optional OpenAI TTS, MediaRecorder + Whisper/Gemini/OpenAI STT, and instant **Barge-in** playback cancellation.
- **Photo-to-Avatar:** Upload any PNG/JPG/WEBP photo in Settings (stored locally in `.data/avatar.*`) with animated breathing, blinking, emotion-colored aura rings, and optional MuseTalk GPU hook (`scripts/setup_musetalk.ps1`).
- **Emotions & Personas:** 7 live emotions (`caring`, `happy`, `playful`, `excited`, `focused`, `empathy`, `neutral`), presets, and Mood/Warmth slider.
- **Encrypted API Key Vault & Provider Status:** Windows DPAPI encrypted local vault (`vault.json`, gitignored, masked in UI, never logged) for Gemini, OpenAI, Anthropic, Groq, OpenRouter, ElevenLabs, or Ollama, with live Online/Offline & Backend Health status.
- **Jarvis PC, Coding, Video & Screen Tools:** App launcher, file search, HTML/FastAPI/Node app scaffolder, HyperFrames/Remotion/Manim/MoneyPrinter video project creator, and Win32 DPI-aware screen agent.

## Repository Structure

```text
sathi-ai/
├── .github/workflows/ci.yml   # Automated Node + Python CI
├── backend/                   # FastAPI, Voice, Avatar, SQLite, DPAPI Vault, MCP Guard
├── electron/                  # Transparent always-on-top Electron widget & tray
├── scripts/                   # Dev runner & MuseTalk GPU setup script
├── src/                       # React + TypeScript HUD, Settings, Memory & Activity UI
├── tests/                     # Node & Pytest automated test suites
├── .env.example               # Optional environment configuration
├── Run-Sathi-AI.bat           # One-click Windows launcher
└── README.md
```

## Architecture

```mermaid
graph LR
  UI[Electron and React Sathi AI HUD] --> API[FastAPI Backend]
  API --> LLM[Gemini, OpenAI, or Ollama]
  API --> VOICE[Edge-TTS and Whisper STT]
  API --> AVATAR[Photo Avatar and MuseTalk Hook]
  API --> DB[SQLite Memory, Activity Log, DPAPI Vault]
  API --> TOOLS[Coding, Video, Screen, and MCP Guard]
```

## Quickstart & API Key Setup

```powershell
# 1. Install frontend & Electron dependencies
npm install

# 2. Create Python venv & install FastAPI + Edge-TTS
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt

# 3. Optional: copy .env.example to .env
Copy-Item .env.example .env

# 4. Build & launch desktop widget (or double-click Run-Sathi-AI.bat)
npm run desktop
```

To add an API key, open **Settings → AI Brain** (or store it in the encrypted DPAPI Vault) — keys are stored locally and never committed to git.

## Privacy & Consent Notice

Sathi AI is local-first by design. Uploaded photos (`.data/avatar.*`) and voice samples (`.data/voice_sample.*`) remain on your PC and can be deleted anytime from Settings. Only upload media you own or have explicit consent to use.

## License

MIT

## Demo Video
- [Watch Sathi AI Promo Video (MP4)](docs/demo/sathi-ai-promo.mp4)

