# Sathi AI

## What This Is

**Sathi AI** is a customizable, local-first, voice-first AI companion with user-created avatars, editable long-term memory, persona/mood controls, and optional assistant tools (including MCP-compatible tool integration).

## Core Value

A personal, Hinglish- and English-native AI companion that feels alive—combining real-time voice conversation (with barge-in), a customizable photo-to-avatar presence, transparent editable memory, and BYOK/local multi-provider AI brains.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] **VOICE-01**: Real-time voice conversation loop (mic capture -> STT -> LLM -> TTS playback) with barge-in support
- [ ] **BRAIN-01**: Multi-provider LLM adapter supporting OpenAI, Gemini, and local Ollama (BYOK + local-first)
- [ ] **AVATAR-01**: One-click photo upload + AI-generated stylized avatar with idle & talking animation states + voice waveform
- [ ] **MEM-01**: Editable long-term memory (SQLite/local store) with UI to view, add, edit, and delete remembered facts
- [ ] **PERSONA-01**: Persona & mood selector (Caring Companion, Productivity Coach, Funny Bestie, Jarvis, or custom prompt)
- [ ] **TOOL-01**: Optional assistant tools (reminders, notes, local/MCP tool hooks) with explicit user toggle/consent

### Out of Scope

- Cloud-hosted multi-tenant SaaS backend — local-first architecture keeps user data on their machine
- Unauthorized voice cloning / deepfake impersonation — users must only upload consented photos/voices

## Context

- **Repository:** `https://github.com/mywork98479-code/sathi-ai`
- **Target Stack:** Local-first Web/Desktop UI (React / Next.js or Electron/Tauri) + Node/Python voice & avatar pipeline + SQLite memory + multi-provider LLM (OpenAI / Gemini / Ollama) + MCP tool support
- **Languages:** Hinglish + English native experience

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Multi-provider BYOK + Local (OpenAI / Gemini / Ollama) | Flexibility between zero-cost local models and cloud quality | — Pending |
| Upload image + AI-generated stylized avatar | Fast v1 visual presence with optional LivePortrait/MuseTalk upgrade | — Pending |
| Local SQLite memory with full CRUD UI | Transparent, user-controlled memory instead of opaque black-box state | — Pending |

---
*Last updated: 2026-12-22 after initialization*
