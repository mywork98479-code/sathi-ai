# Sathi AI

> A customizable, voice-first AI companion with user-created avatars, editable memory, and optional assistant tools.

## Vision

**Sathi AI** is a local-first, voice-first AI companion built for natural **Hinglish and English** conversations. Instead of a static text box, Sathi AI combines a customizable visual avatar, low-latency voice conversation with barge-in, transparent user-editable memory, and optional assistant/MCP tools.

## Planned Features

- **Real-Time Voice Conversation:** Mic capture → STT → streaming LLM → expressive TTS with barge-in support.
- **Multi-Provider AI Brain (BYOK & Local-First):** Switch between OpenAI, Gemini, or local Ollama models.
- **User-Created Avatars:** Upload a photo (PNG/JPG) or generate a stylized avatar with idle & talking animations synced to voice audio.
- **Editable Long-Term Memory:** Local memory store with a dedicated UI to view, add, edit, and delete remembered facts.
- **Personas & Mood Controls:** Built-in presets (Caring Companion, Productivity Coach, Funny Bestie, Jarvis) plus custom system prompts.
- **Optional Assistant Tools:** Toggleable built-in tools (notes, reminders) and pluggable MCP (Model Context Protocol) integrations.

## Quickstart

```bash
npm install
npm run dev
```

Open `http://localhost:5173`, click **Settings**, choose **Google Gemini**, **OpenAI**, or **Ollama (Local)**, and start chatting.

## Roadmap

1. **Phase 1:** Foundation & Multi-Provider Brain
2. **Phase 2:** Real-Time Voice Pipeline (STT, TTS, Barge-in)
3. **Phase 3:** User-Created Avatars & Companion UI
4. **Phase 4:** Editable Memory & Personas
5. **Phase 5:** Optional Assistant Tools & MCP

## Privacy & Consent Notice

Sathi AI is local-first by design. When uploading photos or voice samples for avatars/voices, please only use media you own or have explicit consent to use.

## License

MIT
