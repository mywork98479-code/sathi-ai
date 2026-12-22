import { ChatMessage, ProviderConfig, ProviderId } from '../types';

const CONFIG_KEY = 'sathi_ai_provider_config_v1';
const MESSAGES_KEY = 'sathi_ai_messages_v1';

export const PROVIDER_DEFAULTS: Record<
  ProviderId,
  { label: string; model: string; baseUrl: string; needsKey: boolean }
> = {
  openai: {
    label: 'OpenAI (BYOK)',
    model: 'gpt-4o-mini',
    baseUrl: 'https://api.openai.com/v1',
    needsKey: true,
  },
  gemini: {
    label: 'Google Gemini (BYOK)',
    model: 'gemini-2.5-flash',
    baseUrl: 'https://generativelanguage.googleapis.com/v1beta',
    needsKey: true,
  },
  ollama: {
    label: 'Ollama (Local / Free)',
    model: 'llama3.2',
    baseUrl: 'http://localhost:11434',
    needsKey: false,
  },
};

export const DEFAULT_SYSTEM_PROMPT =
  'You are Sathi AI, a warm, helpful, voice-first AI companion. Speak naturally in Hinglish or English to match the user, keep replies concise and conversational, and be genuinely supportive.';

export const DEFAULT_CONFIG: ProviderConfig = {
  provider: 'gemini',
  apiKey: '',
  baseUrl: PROVIDER_DEFAULTS.gemini.baseUrl,
  model: PROVIDER_DEFAULTS.gemini.model,
  systemPrompt: DEFAULT_SYSTEM_PROMPT,
};

export function loadConfig(): ProviderConfig {
  try {
    const raw = localStorage.getItem(CONFIG_KEY);
    if (!raw) return DEFAULT_CONFIG;
    return { ...DEFAULT_CONFIG, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_CONFIG;
  }
}

export function saveConfig(config: ProviderConfig): void {
  localStorage.setItem(CONFIG_KEY, JSON.stringify(config));
}

export function loadMessages(): ChatMessage[] {
  try {
    const raw = localStorage.getItem(MESSAGES_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveMessages(messages: ChatMessage[]): void {
  localStorage.setItem(MESSAGES_KEY, JSON.stringify(messages.slice(-100)));
}
