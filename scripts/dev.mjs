import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const isWin = process.platform === 'win32';
const npmCmd = isWin ? 'npm.cmd' : 'npm';
const venvPython = path.join(process.cwd(), '.venv', 'Scripts', 'python.exe');

const server = fs.existsSync(venvPython)
  ? spawn(venvPython, ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '3001', '--reload'], {
      stdio: 'inherit',
    })
  : spawn('node', ['server/index.mjs'], { stdio: 'inherit' });

const client = spawn(npmCmd, ['run', 'dev:client'], {
  stdio: 'inherit',
  shell: isWin,
});

function shutdown() {
  server.kill();
  client.kill();
  process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
server.on('exit', (code) => {
  if (code && code !== 0) {
    client.kill();
    process.exit(code);
  }
});
client.on('exit', (code) => {
  server.kill();
  process.exit(code ?? 0);
});
