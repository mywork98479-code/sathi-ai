const { app, BrowserWindow, Tray, Menu, nativeImage, screen, session, globalShortcut } = require('electron');
const crypto = require('node:crypto');
const path = require('node:path');

const SATHI_API_TOKEN = process.env.SATHI_API_TOKEN || crypto.randomBytes(24).toString('hex');
process.env.SATHI_API_TOKEN = SATHI_API_TOKEN;
const fs = require('node:fs');
const { spawn } = require('node:child_process');
const http = require('node:http');

let win = null;
let tray = null;
let serverProc = null;

function createOrbIcon() {
  const size = 16;
  const buf = Buffer.alloc(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = x - 7.5;
      const dy = y - 7.5;
      const dist = Math.sqrt(dx * dx + dy * dy);
      const idx = (y * size + x) * 4;
      if (dist <= 6.8) {
        buf[idx] = 124;
        buf[idx + 1] = 92;
        buf[idx + 2] = 255;
        buf[idx + 3] = 255;
      } else {
        buf[idx + 3] = 0;
      }
    }
  }
  return nativeImage.createFromBuffer(buf, { width: size, height: size });
}

function waitForServer(url, retries = 45) {
  return new Promise((resolve, reject) => {
    const attempt = (left) => {
      http
        .get(url, (res) => {
          res.resume();
          resolve();
        })
        .on('error', () => {
          if (left <= 0) return reject(new Error('Server did not start in time'));
          setTimeout(() => attempt(left - 1), 200);
        });
    };
    attempt(retries);
  });
}

function startBackend() {
  const rootDir = path.join(__dirname, '..');
  const venvPython = path.join(rootDir, '.venv', 'Scripts', 'python.exe');
  if (fs.existsSync(venvPython)) {
    serverProc = spawn(
      venvPython,
      ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '3001'],
      { cwd: rootDir, env: { ...process.env, SATHI_API_TOKEN }, stdio: 'ignore' }
    );
    return;
  }

  const serverPath = path.join(rootDir, 'server', 'index.mjs');
  serverProc = spawn(process.execPath, [serverPath], {
    env: { ...process.env, ELECTRON_RUN_AS_NODE: '1', PORT: '3001' },
    stdio: 'ignore',
  });
}

async function createWindow() {
  const icon = createOrbIcon();
  const { width: screenW, height: screenH } = screen.getPrimaryDisplay().workAreaSize;
  const winW = 430;
  const winH = 680;

  win = new BrowserWindow({
    width: winW,
    height: winH,
    x: Math.max(0, screenW - winW - 24),
    y: Math.max(0, screenH - winH - 24),
    minWidth: 340,
    minHeight: 500,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    resizable: true,
    hasShadow: true,
    icon,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  await waitForServer('http://127.0.0.1:3001/api/health');
  await win.loadURL('http://127.0.0.1:3001');

  win.on('close', (e) => {
    if (!app.isQuiting) {
      e.preventDefault();
      win.hide();
    }
  });
}

function createTray() {
  const icon = createOrbIcon();
  tray = new Tray(icon);
  tray.setToolTip('Sathi AI — Jarvis-Her');

  const toggleWindow = () => {
    if (!win) return;
    if (win.isVisible()) {
      win.hide();
    } else {
      win.show();
      win.focus();
    }
  };

  const menu = Menu.buildFromTemplate([
    { label: 'Show / Hide Sathi AI (Ctrl+Shift+Space)', click: toggleWindow },
    {
      label: 'Mute Audio / Voice',
      type: 'checkbox',
      checked: false,
      click: (item) => {
        if (win) win.webContents.setAudioMuted(item.checked);
      },
    },
    {
      label: 'Always on Top',
      type: 'checkbox',
      checked: true,
      click: (item) => {
        if (win) win.setAlwaysOnTop(item.checked);
      },
    },
    { type: 'separator' },
    {
      label: 'Quit Sathi AI',
      click: () => {
        app.isQuiting = true;
        app.quit();
      },
    },
  ]);

  tray.setContextMenu(menu);
  tray.on('click', toggleWindow);
}

app.whenReady().then(async () => {
  session.defaultSession.setPermissionRequestHandler((_wc, permission, callback) => {
    callback(['media', 'microphone', 'audioCapture'].includes(permission));
  });
  session.defaultSession.setPermissionCheckHandler((_wc, permission) => {
    return ['media', 'microphone', 'audioCapture'].includes(permission);
  });
  startBackend();
  await createWindow();
  createTray();
  globalShortcut.register('CommandOrControl+Shift+Space', () => {
    if (!win) return;
    if (win.isVisible()) win.hide();
    else {
      win.show();
      win.focus();
    }
  });
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
});

app.on('before-quit', () => {
  app.isQuiting = true;
  if (serverProc && !serverProc.killed) {
    serverProc.kill();
  }
});
