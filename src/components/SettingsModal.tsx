import { useState } from 'react';
import { X, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { ProviderConfig, ProviderId } from '../types';
import { PROVIDER_DEFAULTS } from '../lib/storage';
import { testProviderConnection } from '../lib/chatStream';

interface SettingsModalProps {
  config: ProviderConfig;
  onSave: (next: ProviderConfig) => void;
  onClose: () => void;
}

export function SettingsModal({ config, onSave, onClose }: SettingsModalProps) {
  const [draft, setDraft] = useState<ProviderConfig>(config);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{
    ok: boolean;
    message: string;
  } | null>(null);

  const meta = PROVIDER_DEFAULTS[draft.provider];

  const handleProviderChange = (provider: ProviderId) => {
    const defaults = PROVIDER_DEFAULTS[provider];
    setDraft((prev) => ({
      ...prev,
      provider,
      model: defaults.model,
      baseUrl: defaults.baseUrl,
    }));
    setTestResult(null);
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await testProviderConnection(draft);
      setTestResult({
        ok: res.ok,
        message: res.ok
          ? `Connected! Sample reply: "${res.sample || 'ok'}"`
          : res.error || 'Connection failed',
      });
    } catch (err) {
      setTestResult({
        ok: false,
        message: err instanceof Error ? err.message : 'Connection failed',
      });
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <div className="modal-header">
          <div>
            <h2>Brain & Provider Settings</h2>
            <p className="muted">Configure OpenAI, Gemini (BYOK), or local Ollama</p>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Close settings">
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <div className="field">
            <label>AI Provider</label>
            <div className="provider-tabs">
              {(['gemini', 'openai', 'ollama'] as ProviderId[]).map((id) => (
                <button
                  key={id}
                  type="button"
                  className={`tab-btn ${draft.provider === id ? 'active' : ''}`}
                  onClick={() => handleProviderChange(id)}
                >
                  {PROVIDER_DEFAULTS[id].label}
                </button>
              ))}
            </div>
          </div>

          {meta.needsKey && (
            <div className="field">
              <label htmlFor="api-key">API Key (stored locally in your browser)</label>
              <input
                id="api-key"
                type="password"
                placeholder={`Enter your ${draft.provider} API key`}
                value={draft.apiKey}
                onChange={(e) => setDraft({ ...draft, apiKey: e.target.value })}
              />
            </div>
          )}

          <div className="field-row">
            <div className="field">
              <label htmlFor="model-name">Model</label>
              <input
                id="model-name"
                type="text"
                value={draft.model}
                onChange={(e) => setDraft({ ...draft, model: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="base-url">Base URL</label>
              <input
                id="base-url"
                type="text"
                value={draft.baseUrl}
                onChange={(e) => setDraft({ ...draft, baseUrl: e.target.value })}
              />
            </div>
          </div>

          <div className="field">
            <label htmlFor="system-prompt">Companion Persona / System Prompt</label>
            <textarea
              id="system-prompt"
              rows={3}
              value={draft.systemPrompt}
              onChange={(e) => setDraft({ ...draft, systemPrompt: e.target.value })}
            />
          </div>

          {testResult && (
            <div className={`status-banner ${testResult.ok ? 'ok' : 'err'}`}>
              {testResult.ok ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
              <span>{testResult.message}</span>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button
            type="button"
            className="btn secondary"
            onClick={handleTest}
            disabled={testing}
          >
            {testing ? <Loader2 size={15} className="spin" /> : null}
            Test Connection
          </button>
          <div className="spacer" />
          <button type="button" className="btn ghost" onClick={onClose}>
            Cancel
          </button>
          <button
            type="button"
            className="btn primary"
            onClick={() => {
              onSave(draft);
              onClose();
            }}
          >
            Save Settings
          </button>
        </div>
      </div>
    </div>
  );
}
