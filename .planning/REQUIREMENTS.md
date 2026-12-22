# Requirements: Sathi AI

**Defined:** 2026-12-22
**Core Value:** A customizable, voice-first AI companion with user-created avatars, editable memory, and optional assistant tools.

## v1 Requirements

### Voice & Conversation

- [ ] **VOICE-01**: User can speak via microphone and receive spoken TTS replies in real time
- [ ] **VOICE-02**: User can interrupt the companion mid-speech (barge-in) and immediately be heard
- [ ] **VOICE-03**: Supports Hinglish and English naturally in both speech recognition and responses
- [ ] **VOICE-04**: User can select from built-in voice presets or configure TTS provider

### Multi-Provider AI Brain

- [ ] **BRAIN-01**: User can configure OpenAI, Gemini, or local Ollama via settings (BYOK / local-first)
- [ ] **BRAIN-02**: Streaming responses so TTS starts speaking with low latency

### Avatar & Presence

- [ ] **AVATAR-01**: User can upload a photo (PNG/JPG) or generate a stylized avatar
- [ ] **AVATAR-02**: Avatar renders idle breathing/blinking and talking animations synced to voice audio/waveform
- [ ] **AVATAR-03**: Always-on-top / compact companion mode alongside full dashboard view

### Editable Memory & Personas

- [ ] **MEM-01**: Companion automatically extracts and stores key user facts in local SQLite/JSON
- [ ] **MEM-02**: User can view, edit, add, and delete any stored memory entry in the UI
- [ ] **PERSONA-01**: User can switch persona presets (Caring Companion, Productivity Coach, Funny Bestie, Jarvis) or write a custom system prompt + mood slider

### Optional Assistant Tools

- [ ] **TOOL-01**: Built-in optional tools (notes, reminders, local helpers) can be toggled on/off
- [ ] **TOOL-02**: Pluggable MCP (Model Context Protocol) tool support for external integrations

## v2 Requirements

- **AVATAR-04**: Real-time LivePortrait / MuseTalk neural lip-sync backend
- **VOICE-05**: Custom 5–10s voice cloning sample upload

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| BRAIN-01, BRAIN-02 | Phase 1 | Pending |
| VOICE-01, VOICE-02, VOICE-03, VOICE-04 | Phase 2 | Pending |
| AVATAR-01, AVATAR-02, AVATAR-03 | Phase 3 | Pending |
| MEM-01, MEM-02, PERSONA-01 | Phase 4 | Pending |
| TOOL-01, TOOL-02 | Phase 5 | Pending |

---
*Requirements defined: 2026-12-22*
