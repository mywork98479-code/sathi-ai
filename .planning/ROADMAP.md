# Roadmap: Sathi AI

## Overview

Build Sathi AI in 5 focused phases: start with the local-first app shell and multi-provider AI brain, layer in low-latency voice conversation, add customizable photo-to-avatar visuals, build transparent editable memory & personas, and finish with optional assistant/MCP tools.

## Phases

- [x] **Phase 1: Foundation & Multi-Provider Brain** — App shell, settings, OpenAI/Gemini/Ollama streaming adapter
- [x] **Phase 2: Real-Time Voice Pipeline** — Mic capture, Hinglish/English STT, low-latency TTS, barge-in
- [x] **Phase 3: User-Created Avatars & Companion UI** — Photo upload / stylized avatar generation, idle & talking animations, waveform
- [x] **Phase 4: Editable Memory & Personas** — Local SQLite memory extraction + CRUD UI, persona & mood presets
- [x] **Phase 5: Optional Assistant Tools & MCP** — Toggleable reminders/notes + MCP server integration

## Phase Details

### Phase 1: Foundation & Multi-Provider Brain
**Goal**: Working local-first app with streaming text chat and BYOK/local provider configuration.
**Depends on**: Nothing
**Requirements**: BRAIN-01, BRAIN-02
**Success Criteria**:
1. User can enter an OpenAI/Gemini API key or point to local Ollama in Settings
2. User can send a message and see streamed responses in real time

### Phase 2: Real-Time Voice Pipeline
**Goal**: Natural voice-first conversation with Hinglish/English support and barge-in.
**Depends on**: Phase 1
**Requirements**: VOICE-01, VOICE-02, VOICE-03, VOICE-04
**Success Criteria**:
1. User can talk using the mic and hear spoken TTS replies
2. Speaking while the companion is talking interrupts playback cleanly (barge-in)

### Phase 3: User-Created Avatars & Companion UI
**Goal**: Expressive companion presence driven by user-uploaded or AI-stylized avatars.
**Depends on**: Phase 2
**Requirements**: AVATAR-01, AVATAR-02, AVATAR-03
**Success Criteria**:
1. User can upload a PNG/JPG or generate a stylized avatar in Settings
2. Avatar animates between idle and talking states synced with audio output

### Phase 4: Editable Memory & Personas
**Goal**: Persistent, user-editable memory and customizable companion personality.
**Depends on**: Phase 1
**Requirements**: MEM-01, MEM-02, PERSONA-01
**Success Criteria**:
1. Companion remembers facts across sessions in local storage
2. User can view, edit, and delete any memory item from the Memory panel
3. User can switch personas or adjust mood/system prompt

### Phase 5: Optional Assistant Tools & MCP
**Goal**: Optional Jarvis-style assistant capabilities via built-in tools and MCP.
**Depends on**: Phase 1, Phase 4
**Requirements**: TOOL-01, TOOL-02
**Success Criteria**:
1. User can toggle assistant tools on/off in Settings
2. Companion can invoke enabled tools (e.g., notes, reminders, MCP tools) during conversation

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & Multi-Provider Brain | 0/0 | Not started | - |
| 2. Real-Time Voice Pipeline | 0/0 | Not started | - |
| 3. User-Created Avatars & Companion UI | 0/0 | Not started | - |
| 4. Editable Memory & Personas | 0/0 | Not started | - |
| 5. Optional Assistant Tools & MCP | 0/0 | Not started | - |
