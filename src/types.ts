export type ProviderId = 'openai' | 'gemini' | 'ollama';

export type PersonaId = 'gf-jarvis' | 'jarvis-pro' | 'funny-bestie' | 'custom';

export type TtsMode = 'browser' | 'openai';

export interface VoiceConfig {
  enabled: boolean;
  ttsMode: TtsMode;
  browserVoiceName: string;
  openaiVoice: 'nova' | 'shimmer' | 'alloy' | 'echo' | 'fable' | 'onyx';
  rate: number;
  pitch: number;
  sttLang: 'en-IN' | 'hi-IN' | 'en-US';
}

export interface EnabledTools {
  memory: boolean;
  reminders: boolean;
  webSearch: boolean;
  openUrl: boolean;
}

export interface ProviderConfig {
  provider: ProviderId;
  apiKey: string;
  baseUrl: string;
  model: string;
  companionName: string;
  personaId: PersonaId;
  systemPrompt: string;
  avatarDataUrl: string;
  voice: VoiceConfig;
  tools: EnabledTools;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  toolUsed?: string;
  createdAt: number;
}

export interface MemoryItem {
  id: string;
  fact: string;
  createdAt: number;
}

export interface ReminderItem {
  id: string;
  text: string;
  done: boolean;
  createdAt: number;
}
