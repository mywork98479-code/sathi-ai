import http from 'node:http';
import { streamChatCompletion } from './providers.mjs';

const PORT = Number(process.env.PORT || 3001);

function sendJson(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(data));
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 2 * 1024 * 1024) {
        reject(new Error('Request body too large'));
      }
    });
    req.on('end', () => {
      try {
        resolve(raw ? JSON.parse(raw) : {});
      } catch {
        reject(new Error('Invalid JSON body'));
      }
    });
    req.on('error', reject);
  });
}

const server = http.createServer(async (req, res) => {
  if (req.method === 'GET' && req.url === '/api/health') {
    return sendJson(res, 200, { ok: true, service: 'sathi-ai' });
  }

  if (req.method === 'POST' && req.url === '/api/chat') {
    let body;
    try {
      body = await readJsonBody(req);
    } catch (err) {
      return sendJson(res, 400, { error: err.message });
    }

    const { config, messages, systemPrompt } = body;
    if (!config?.provider || !Array.isArray(messages)) {
      return sendJson(res, 400, { error: 'Missing config.provider or messages array' });
    }

    res.writeHead(200, {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform',
      Connection: 'keep-alive',
    });

    const controller = new AbortController();
    req.on('close', () => controller.abort());

    const writeEvent = (obj) => {
      if (!res.writableEnded) {
        res.write(`data: ${JSON.stringify(obj)}\n\n`);
      }
    };

    try {
      await streamChatCompletion(
        config,
        messages,
        systemPrompt || '',
        (text) => writeEvent({ type: 'token', text }),
        controller.signal
      );
      writeEvent({ type: 'done' });
    } catch (err) {
      if (err.name !== 'AbortError') {
        writeEvent({ type: 'error', message: err.message || 'Streaming failed' });
      }
    } finally {
      if (!res.writableEnded) res.end();
    }
    return;
  }

  if (req.method === 'POST' && req.url === '/api/test-connection') {
    let body;
    try {
      body = await readJsonBody(req);
    } catch (err) {
      return sendJson(res, 400, { ok: false, error: err.message });
    }

    const { config } = body;
    if (!config?.provider) {
      return sendJson(res, 400, { ok: false, error: 'Missing provider config' });
    }

    try {
      let reply = '';
      await streamChatCompletion(
        config,
        [{ role: 'user', content: 'Say "ok" in one word.' }],
        'Reply concisely.',
        (t) => {
          reply += t;
        }
      );
      return sendJson(res, 200, { ok: true, sample: reply.trim().slice(0, 60) });
    } catch (err) {
      return sendJson(res, 200, { ok: false, error: err.message });
    }
  }

  sendJson(res, 404, { error: 'Not found' });
});

server.listen(PORT, () => {
  console.log(`Sathi AI local server listening on http://localhost:${PORT}`);
});
