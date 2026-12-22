/**
 * Multi-provider LLM streaming adapter for OpenAI, Gemini, and Ollama.
 */

export const DEFAULT_MODELS = {
  openai: 'gpt-4o-mini',
  gemini: 'gemini-3.5-flash-lite',
  ollama: 'llama3.2',
};

export const DEFAULT_BASE_URLS = {
  openai: 'https://api.openai.com/v1',
  gemini: 'https://generativelanguage.googleapis.com/v1beta',
  ollama: 'http://localhost:11434',
};

/**
 * Build provider-specific HTTP request parameters.
 */
export function buildProviderRequest(config, messages, systemPrompt = '') {
  const provider = config.provider;
  const model = (config.model || DEFAULT_MODELS[provider] || '').trim();
  const baseUrl = (config.baseUrl || DEFAULT_BASE_URLS[provider] || '').replace(/\/+$/, '');
  const apiKey = (config.apiKey || '').trim();

  if (provider === 'openai') {
    const apiMessages = [];
    if (systemPrompt) {
      apiMessages.push({ role: 'system', content: systemPrompt });
    }
    for (const m of messages) {
      apiMessages.push({ role: m.role, content: m.content });
    }
    return {
      format: 'openai',
      url: `${baseUrl}/chat/completions`,
      headers: {
        'Content-Type': 'application/json',
        ...(apiKey ? { Authorization: `Bearer ${apiKey}` } : {}),
      },
      body: {
        model,
        messages: apiMessages,
        stream: true,
      },
    };
  }

  if (provider === 'gemini') {
    const contents = messages.map((m) => ({
      role: m.role === 'assistant' ? 'model' : 'user',
      parts: [{ text: m.content }],
    }));
    const body = {
      contents,
      ...(systemPrompt
        ? { systemInstruction: { parts: [{ text: systemPrompt }] } }
        : {}),
    };
    return {
      format: 'gemini',
      url: `${baseUrl}/models/${encodeURIComponent(model)}:streamGenerateContent?alt=sse&key=${encodeURIComponent(apiKey)}`,
      headers: {
        'Content-Type': 'application/json',
      },
      body,
    };
  }

  if (provider === 'ollama') {
    const apiMessages = [];
    if (systemPrompt) {
      apiMessages.push({ role: 'system', content: systemPrompt });
    }
    for (const m of messages) {
      apiMessages.push({ role: m.role, content: m.content });
    }
    return {
      format: 'ollama',
      url: `${baseUrl}/api/chat`,
      headers: {
        'Content-Type': 'application/json',
      },
      body: {
        model,
        messages: apiMessages,
        stream: true,
      },
    };
  }

  throw new Error(`Unsupported provider: ${provider}`);
}

/**
 * Extract text delta from a parsed JSON chunk.
 */
export function extractDeltaFromChunk(format, parsed) {
  if (!parsed || typeof parsed !== 'object') return '';
  if (format === 'openai') {
    return parsed.choices?.[0]?.delta?.content ?? '';
  }
  if (format === 'gemini') {
    const parts = parsed.candidates?.[0]?.content?.parts;
    if (!Array.isArray(parts)) return '';
    return parts.map((p) => p?.text ?? '').join('');
  }
  if (format === 'ollama') {
    return parsed.message?.content ?? '';
  }
  return '';
}

/**
 * Stream tokens from the configured provider.
 */
export async function streamChatCompletion(config, messages, systemPrompt, onToken, signal) {
  const req = buildProviderRequest(config, messages, systemPrompt);
  const res = await fetch(req.url, {
    method: 'POST',
    headers: req.headers,
    body: JSON.stringify(req.body),
    signal,
  });

  if (!res.ok) {
    const errText = await res.text().catch(() => '');
    throw new Error(`Provider error (${res.status}): ${errText.slice(0, 300) || res.statusText}`);
  }

  if (!res.body) {
    throw new Error('Provider returned an empty response body.');
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split(/\r?\n/);
    buffer = lines.pop() ?? '';

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) continue;

      if (req.format === 'ollama') {
        try {
          const parsed = JSON.parse(line);
          const text = extractDeltaFromChunk('ollama', parsed);
          if (text) onToken(text);
        } catch {
          // Ignore partial/malformed JSON lines
        }
        continue;
      }

      if (!line.startsWith('data:')) continue;
      const payload = line.slice(5).trim();
      if (!payload || payload === '[DONE]') continue;

      try {
        const parsed = JSON.parse(payload);
        const text = extractDeltaFromChunk(req.format, parsed);
        if (text) onToken(text);
      } catch {
        // Ignore keepalive or partial SSE lines
      }
    }
  }
}
