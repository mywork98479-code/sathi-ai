import { useEffect, useRef, useState } from 'react';
import { Settings, Send, Square, Trash2, Sparkles } from 'lucide-react';
import { ChatMessage, ProviderConfig } from './types';
import {
  loadConfig,
  loadMessages,
  PROVIDER_DEFAULTS,
  saveConfig,
  saveMessages,
} from './lib/storage';
import { streamChat } from './lib/chatStream';
import { SettingsModal } from './components/SettingsModal';

const STARTERS = [
  'Hey Sathi! Aaj mera mood thoda off hai, kuch motivating bolo.',
  'Help me plan my top 3 tasks for today.',
  'Explain how local-first AI works in simple Hinglish.',
];

export function App() {
  const [config, setConfig] = useState<ProviderConfig>(() => loadConfig());
  const [messages, setMessages] = useState<ChatMessage[]>(() => loadMessages());
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showSettings, setShowSettings] = useState(false);

  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    saveMessages(messages);
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSaveConfig = (next: ProviderConfig) => {
    setConfig(next);
    saveConfig(next);
    setError(null);
  };

  const handleSend = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim();
    if (!text || streaming) return;

    const needsKey = PROVIDER_DEFAULTS[config.provider].needsKey;
    if (needsKey && !config.apiKey.trim()) {
      setError(`Please add your ${config.provider} API key in Settings (or switch to local Ollama).`);
      setShowSettings(true);
      return;
    }

    setError(null);
    if (!overrideText) setInput('');

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: text,
      createdAt: Date.now(),
    };

    const assistantId = crypto.randomUUID();
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: 'assistant',
      content: '',
      createdAt: Date.now(),
    };

    const history = [...messages, userMsg];
    setMessages([...history, assistantMsg]);
    setStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChat(
        config,
        history.map((m) => ({ role: m.role, content: m.content })),
        (token) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId ? { ...m, content: m.content + token } : m
            )
          );
        },
        controller.signal
      );
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        const msg = err instanceof Error ? err.message : 'Failed to get response';
        setError(msg);
        setMessages((prev) =>
          prev.filter((m) => !(m.id === assistantId && m.content === ''))
        );
      }
    } finally {
      abortRef.current = null;
      setStreaming(false);
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className={`orb ${streaming ? 'speaking' : ''}`} aria-hidden="true" />
          <div>
            <h1>Sathi AI</h1>
            <span className="subtitle">
              {PROVIDER_DEFAULTS[config.provider].label} · {config.model}
            </span>
          </div>
        </div>

        <div className="topbar-actions">
          {messages.length > 0 && (
            <button
              className="btn ghost small"
              onClick={() => setMessages([])}
              disabled={streaming}
              title="Clear chat"
            >
              <Trash2 size={15} />
              Clear
            </button>
          )}
          <button
            className="btn secondary small"
            onClick={() => setShowSettings(true)}
          >
            <Settings size={15} />
            Settings
          </button>
        </div>
      </header>

      <main className="chat-area">
        {messages.length === 0 ? (
          <div className="empty-state">
            <div className="hero-orb" />
            <h2>Namaste! Main Sathi AI hoon.</h2>
            <p>
              Local-first AI companion with multi-provider brain (Gemini, OpenAI,
              Ollama). Configure your provider in Settings and start chatting.
            </p>
            <div className="starter-list">
              {STARTERS.map((prompt) => (
                <button
                  key={prompt}
                  className="starter-chip"
                  onClick={() => handleSend(prompt)}
                >
                  <Sparkles size={14} />
                  <span>{prompt}</span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="messages">
            {messages.map((m) => (
              <div key={m.id} className={`msg ${m.role}`}>
                <div className="msg-bubble">
                  {m.content || (streaming && m.role === 'assistant' ? '...' : '')}
                </div>
              </div>
            ))}
            <div ref={bottomRef} />
          </div>
        )}
      </main>

      {error && <div className="error-toast">{error}</div>}

      <footer className="composer-wrap">
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
        >
          <textarea
            rows={1}
            placeholder="Kuch bhi poochein (Hinglish / English)..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
          />
          {streaming ? (
            <button
              type="button"
              className="btn danger"
              onClick={handleStop}
              aria-label="Stop generating"
            >
              <Square size={16} />
            </button>
          ) : (
            <button
              type="submit"
              className="btn primary"
              disabled={!input.trim()}
              aria-label="Send message"
            >
              <Send size={16} />
            </button>
          )}
        </form>
      </footer>

      {showSettings && (
        <SettingsModal
          config={config}
          onSave={handleSaveConfig}
          onClose={() => setShowSettings(false)}
        />
      )}
    </div>
  );
}
export default App;
