import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildProviderRequest,
  extractDeltaFromChunk,
} from '../server/providers.mjs';

test('buildProviderRequest builds OpenAI streaming request', () => {
  const req = buildProviderRequest(
    { provider: 'openai', apiKey: 'sk-test', model: 'gpt-4o-mini', baseUrl: '' },
    [{ role: 'user', content: 'Hi' }],
    'Be helpful'
  );
  assert.equal(req.format, 'openai');
  assert.equal(req.url, 'https://api.openai.com/v1/chat/completions');
  assert.equal(req.headers.Authorization, 'Bearer sk-test');
  assert.equal(req.body.stream, true);
  assert.deepEqual(req.body.messages, [
    { role: 'system', content: 'Be helpful' },
    { role: 'user', content: 'Hi' },
  ]);
});

test('buildProviderRequest builds Gemini SSE request', () => {
  const req = buildProviderRequest(
    { provider: 'gemini', apiKey: 'gem-key', model: 'gemini-3.5-flash-lite', baseUrl: '' },
    [
      { role: 'user', content: 'Hello' },
      { role: 'assistant', content: 'Namaste!' },
    ],
    'Persona'
  );
  assert.equal(req.format, 'gemini');
  assert.match(req.url, /models\/gemini-3\.5-flash-lite:streamGenerateContent\?alt=sse&key=gem-key$/);
  assert.equal(req.body.contents[1].role, 'model');
  assert.equal(req.body.systemInstruction.parts[0].text, 'Persona');
});

test('buildProviderRequest builds Ollama local request', () => {
  const req = buildProviderRequest(
    { provider: 'ollama', apiKey: '', model: 'llama3.2', baseUrl: 'http://localhost:11434/' },
    [{ role: 'user', content: 'Ping' }],
    ''
  );
  assert.equal(req.format, 'ollama');
  assert.equal(req.url, 'http://localhost:11434/api/chat');
  assert.equal(req.body.stream, true);
});

test('extractDeltaFromChunk extracts text across all providers', () => {
  assert.equal(
    extractDeltaFromChunk('openai', { choices: [{ delta: { content: 'Hey' } }] }),
    'Hey'
  );
  assert.equal(
    extractDeltaFromChunk('gemini', {
      candidates: [{ content: { parts: [{ text: 'Namaste ' }, { text: 'dost' }] } }],
    }),
    'Namaste dost'
  );
  assert.equal(
    extractDeltaFromChunk('ollama', { message: { content: 'Pong' } }),
    'Pong'
  );
});
