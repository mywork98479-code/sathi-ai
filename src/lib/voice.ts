import { ProviderConfig, VoiceConfig } from '../types';

let currentAudio: HTMLAudioElement | null = null;

export function stopSpeaking(): void {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
  if (currentAudio) {
    currentAudio.pause();
    currentAudio.src = '';
    currentAudio = null;
  }
}

export function pickPreferredFemaleVoice(
  voices: SpeechSynthesisVoice[],
  preferredName?: string
): SpeechSynthesisVoice | undefined {
  if (!voices.length) return undefined;
  if (preferredName) {
    const exact = voices.find((v) => v.name === preferredName);
    if (exact) return exact;
  }

  const femaleHints = [
    'swara',
    'neerja',
    'heera',
    'kalpana',
    'priya',
    'jenny',
    'aria',
    'samantha',
    'victoria',
    'google हिन्दी',
    'google uk english female',
    'google us english',
    'female',
    'zira',
  ];

  const lower = (s: string) => s.toLowerCase();
  for (const hint of femaleHints) {
    const match = voices.find((v) => lower(v.name).includes(hint));
    if (match) return match;
  }

  return (
    voices.find((v) => v.lang.startsWith('en-IN') || v.lang.startsWith('hi')) ||
    voices.find((v) => v.lang.startsWith('en')) ||
    voices[0]
  );
}

export async function speakText(
  text: string,
  config: ProviderConfig,
  onStart?: () => void,
  onEnd?: () => void
): Promise<void> {
  const clean = text.replace(/\[TOOL:[^\]]+\]/g, '').trim();
  if (!clean || !config.voice.enabled) {
    onEnd?.();
    return;
  }

  stopSpeaking();

  // Primary: Edge-TTS Neural Female Voices (free) or OpenAI TTS
  if (
    config.voice.ttsMode === 'edge' ||
    (config.voice.ttsMode === 'openai' && config.apiKey.trim())
  ) {
    try {
      const res = await fetch('/api/tts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: clean,
          mode: config.voice.ttsMode,
          preset: config.voice.edgePreset || 'swara-sweet',
          apiKey: config.apiKey,
          baseUrl: config.baseUrl,
          openaiVoice: config.voice.openaiVoice,
        }),
      });
      if (res.ok) {
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        audio.playbackRate = config.voice.rate;
        currentAudio = audio;
        audio.onplay = () => onStart?.();
        audio.onended = () => {
          URL.revokeObjectURL(url);
          currentAudio = null;
          onEnd?.();
        };
        audio.onerror = () => {
          URL.revokeObjectURL(url);
          currentAudio = null;
          onEnd?.();
        };
        await audio.play();
        return;
      }
    } catch {
      // Fallback gracefully to browser TTS
    }
  }

  if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
    onEnd?.();
    return;
  }

  const utterance = new SpeechSynthesisUtterance(clean);
  const voices = window.speechSynthesis.getVoices();
  const chosen = pickPreferredFemaleVoice(voices, config.voice.browserVoiceName);
  if (chosen) utterance.voice = chosen;
  utterance.rate = config.voice.rate;
  utterance.pitch = config.voice.pitch;

  utterance.onstart = () => onStart?.();
  utterance.onend = () => onEnd?.();
  utterance.onerror = () => onEnd?.();

  window.speechSynthesis.speak(utterance);
}

export interface SpeechRecognizerHandle {
  stop: () => void;
}

export function isSpeechRecognitionSupported(): boolean {
  if (typeof window === 'undefined') return false;
  const w = window as unknown as Record<string, unknown>;
  return Boolean(w.SpeechRecognition || w.webkitSpeechRecognition);
}

export function startListening(
  voice: VoiceConfig,
  onInterim: (text: string) => void,
  onFinal: (text: string) => void,
  onError: (msg: string) => void,
  onEnd: () => void
): SpeechRecognizerHandle | null {
  if (typeof window === 'undefined') return null;
  const w = window as unknown as {
    SpeechRecognition?: new () => SpeechRecognitionInstance;
    webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
  };
  const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
  if (!Ctor) {
    onError('Speech recognition is not supported in this browser. Try Chrome, Edge, or Electron.');
    onEnd();
    return null;
  }

  stopSpeaking();

  const rec = new Ctor();
  rec.lang = voice.sttLang;
  rec.interimResults = true;
  rec.continuous = false;

  let finalText = '';

  rec.onresult = (event: SpeechRecognitionEventLike) => {
    let interim = '';
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const transcript = event.results[i][0]?.transcript || '';
      if (event.results[i].isFinal) {
        finalText += transcript + ' ';
      } else {
        interim += transcript;
      }
    }
    if (interim) onInterim(interim.trim());
  };

  rec.onerror = (event: { error?: string }) => {
    if (event.error && event.error !== 'aborted' && event.error !== 'no-speech') {
      onError(`Mic error: ${event.error}`);
    }
  };

  rec.onend = () => {
    const trimmed = finalText.trim();
    if (trimmed) onFinal(trimmed);
    onEnd();
  };

  rec.start();
  return {
    stop: () => {
      try {
        rec.stop();
      } catch {
        // ignore
      }
    },
  };
}

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((e: SpeechRecognitionEventLike) => void) | null;
  onerror: ((e: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: ArrayLike<{
    isFinal: boolean;
    0?: { transcript?: string };
  }>;
}
