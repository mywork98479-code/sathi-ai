@echo off
cd /d "%~dp0"

if not exist "node_modules\electron\dist\electron.exe" (
  echo Installing dependencies for first-time run...
  call npm install
  if errorlevel 1 pause & exit /b 1
  if not exist "node_modules\electron\dist\electron.exe" (
    call node node_modules\electron\install.js
  )
)

if not exist "dist\index.html" (
  echo Building Sathi AI...
  call npm run build
  if errorlevel 1 pause & exit /b 1
)

start "" "%~dp0node_modules\electron\dist\electron.exe" .
exit /b 0
