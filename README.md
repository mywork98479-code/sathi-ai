# Sathi AI (Jarvis-Her)

> A customizable, local-first, voice-first AI companion with one-click Photo-to-Avatar, Neural Female Voices, Editable SQLite Memory, and Jarvis PC/MCP Tools — built for **Hinglish & English**.

<!-- Demo GIF placeholder: record a 15-20s clip showing photo upload -> live talking avatar -->
![Sathi AI Demo](./docs/demo-placeholder.gif)

## Features

- **AuraOS / Jarvis-Her Floating Widget:** Transparent, glassmorphic, always-on-top Electron desktop widget with drag-to-move and Windows System Tray icon.
- **One-Click Photo → Live Avatar:** Upload any PNG/JPG/WEBP photo in Settings; renders idle breathing/glow + talking waveform, with an optional **LivePortrait / MuseTalk** GPU hook.
- **Realistic Expressive Female Voice + Barge-in:**
  - Free **Edge-TTS Neural Voices** (`Swara` Hinglish/Hindi, `Neerja` Indian English, `Jenny`, `Aria`)
  - Optional **OpenAI TTS (`nova`/`shimmer`)** & 5–10s custom voice sample upload
  - **Barge-in:** Tap mic or avatar while Sathi is speaking to interrupt immediately.
- **Multi-Provider AI Brain:** Google Gemini (`gemini-3.5-flash-lite`), OpenAI (`gpt-4o-mini`), or 100% offline **Ollama** (`llama3.2`).
- **Editable SQLite Memory & Personas:** Presets (`Caring AI GF + Jarvis`, `Jarvis Productivity`, `Funny Bestie`, `Custom`) + Mood/Warmth Slider + full Memory & Reminders CRUD UI.
- **Jarvis PC & Web Tools:** Open local apps (`notepad`, `calc`, `explorer`, `chrome`, `vscode`, `spotify`), search local files, DuckDuckGo web search, and open URLs.

## Architecture

```mermaid
graph LR
  UI[Electron and React Sathi AI HUD] --> API[FastAPI Backend]
  API --> LLM[Gemini, OpenAI, or Ollama]
  API --> VOICE[Edge-TTS and Whisper Hook]
  API --> AVATAR[Photo Avatar and MuseTalk Hook]
  API --> DB[SQLite Memory and DPAPI Vault]
  API --> TOOLS[Coding, Apps, and MCP Guard]
```

### Key Modules

- **Frontend (`src/` & `electron/`):** Transparent always-on-top Electron widget, Embodied Canvas (`AvatarStage.tsx`), Sathi AI Harness HUD (`SathiHarnessDrawer.tsx`), and Settings (`SettingsModal.tsx`).
- **Backend (`backend/`):** FastAPI (`main.py`), multi-provider streaming (`providers.py`), Edge-TTS neural voice (`voice_engine.py`), Photo/LivePortrait/MuseTalk (`avatar_engine.py`), SQLite memory (`db.py`), Windows DPAPI encrypted vault (`vault.py`), MCP approval guard (`mcp_guard.py`), and coding/app scaffolder (`automation_engine.py`).

## Quickstart

```bash
# 1. Install frontend & Electron dependencies
npm install

# 2. Create Python venv & install FastAPI + Edge-TTS
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt

# 3. Build & launch floating desktop widget
npm run desktop
```

Or on Windows, double-click **`Run-Sathi-AI.bat`**!

## Privacy & Consent Notice

Sathi AI is local-first by design. When uploading photos or voice samples for avatars/voices, please only use media you own or have explicit consent to use.

## License

MIT
