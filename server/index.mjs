import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { streamChatCompletion } from './providers.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DIST_DIR = path.join(__dirname, '..', 'dist');
const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.json': 'application/json',
};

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
      if (raw.length > 5 * 1024 * 1024) {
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

  if (req.method === 'POST' && req.url === '/api/tts') {
    let body;
    try {
      body = await readJsonBody(req);
    } catch (err) {
      return sendJson(res, 400, { error: err.message });
    }

    const { apiKey, baseUrl, voice, text } = body;
    if (!apiKey || !text) {
      return sendJson(res, 400, { error: 'Missing apiKey or text' });
    }

    const root = (baseUrl || 'https://api.openai.com/v1').replace(/\/+$/, '');
    try {
      const ttsRes = await fetch(`${root}/audio/speech`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${apiKey}`,
        },
        body: JSON.stringify({
          model: 'tts-1',
          voice: voice || 'nova',
          input: text.slice(0, 1500),
          response_format: 'mp3',
        }),
      });

      if (!ttsRes.ok) {
        const msg = await ttsRes.text().catch(() => '');
        return sendJson(res, ttsRes.status, { error: msg || 'TTS request failed' });
      }

      const buf = Buffer.from(await ttsRes.arrayBuffer());
      res.writeHead(200, {
        'Content-Type': 'audio/mpeg',
        'Content-Length': buf.length,
      });
      return res.end(buf);
    } catch (err) {
      return sendJson(res, 500, { error: err.message });
    }
  }

  if (req.method === 'POST' && req.url === '/api/web-search') {
    let body;
    try {
      body = await readJsonBody(req);
    } catch (err) {
      return sendJson(res, 400, { error: err.message });
    }

    const query = (body.query || '').trim();
    if (!query) return sendJson(res, 400, { error: 'Missing query' });

    try {
      const url = `https://api.duckduckgo.com/?q=${encodeURIComponent(query)}&format=json&no_html=1&skip_disambig=1`;
      const ddg = await fetch(url);
      const data = await ddg.json();
      const abstract = data.AbstractText || '';
      const related = Array.isArray(data.RelatedTopics)
        ? data.RelatedTopics.slice(0, 3)
            .map((t) => t?.Text)
            .filter(Boolean)
            .join(' | ')
        : '';
      return sendJson(res, 200, {
        ok: true,
        summary: abstract || related || 'No instant summary found.',
        sourceUrl: data.AbstractURL || '',
      });
    } catch (err) {
      return sendJson(res, 500, { ok: false, error: err.message });
    }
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

  if (req.method === 'GET' && !req.url?.startsWith('/api/')) {
    const reqPath = (req.url || '/').split('?')[0];
    const safeRel = path.normalize(reqPath).replace(/^(\.\.[/\\])+/, '');
    let filePath = path.join(DIST_DIR, safeRel === '/' ? 'index.html' : safeRel);
    if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
      filePath = path.join(DIST_DIR, 'index.html');
    }
    if (fs.existsSync(filePath)) {
      const ext = path.extname(filePath).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] || 'application/octet-stream' });
      return fs.createReadStream(filePath).pipe(res);
    }
  }

  sendJson(res, 404, { error: 'Not found' });
});

server.listen(PORT, () => {
  console.log(`Sathi AI local server listening on http://localhost:${PORT}`);
});
