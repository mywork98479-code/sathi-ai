const { app, BrowserWindow, Tray, Menu, nativeImage } = require('electron');
const path = require('node:path');
const { spawn } = require('node:child_process');
const http = require('node:http');

let win = null;
let tray = null;
let serverProc = null;

function createOrbIcon() {
  // 16x16 RGBA raw pixel buffer -> nativeImage (no external icon file required)
  const size = 16;
  const buf = Buffer.alloc(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = x - 7.5;
      const dy = y - 7.5;
      const dist = Math.sqrt(dx * dx + dy * dy);
      const idx = (y * size + x) * 4;
      if (dist <= 6.8) {
        buf[idx] = 124;     // R
        buf[idx + 1] = 92;  // G
        buf[idx + 2] = 255; // B
        buf[idx + 3] = 255; // A
      } else {
        buf[idx + 3] = 0;
      }
    }
  }
  return nativeImage.createFromBuffer(buf, { width: size, height: size });
}

function waitForServer(url, retries = 30) {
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
  const serverPath = path.join(__dirname, '..', 'server', 'index.mjs');
  serverProc = spawn(process.execPath, [serverPath], {
    env: { ...process.env, ELECTRON_RUN_AS_NODE: '1', PORT: '3001' },
    stdio: 'ignore',
  });
}

async function createWindow() {
  const icon = createOrbIcon();
  win = new BrowserWindow({
    width: 460,
    height: 700,
    minWidth: 360,
    minHeight: 520,
    frame: false,
    transparent: false,
    alwaysOnTop: true,
    resizable: true,
    backgroundColor: '#0b0d14',
    icon,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  await waitForServer('http://localhost:3001/api/health');
  await win.loadURL('http://localhost:3001');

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
  tray.setToolTip('Sathi AI');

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
    { label: 'Show / Hide Sathi AI', click: toggleWindow },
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
  startBackend();
  await createWindow();
  createTray();
});

app.on('before-quit', () => {
  app.isQuiting = true;
  if (serverProc && !serverProc.killed) {
    serverProc.kill();
  }
});
