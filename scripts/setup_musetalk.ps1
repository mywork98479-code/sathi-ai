$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$MuseTalkDir = if ($env:MUSETALK_DIR) { $env:MUSETALK_DIR } else { Join-Path $RepoRoot "third_party\MuseTalk" }
$WeightsDir = Join-Path $RepoRoot "models\avatar\musetalk"

Write-Host "=== Sathi AI: MuseTalk Setup ===" -ForegroundColor Cyan

if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
  Write-Host "NVIDIA GPU detected:" -ForegroundColor Green
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
} else {
  Write-Warning "nvidia-smi not found. MuseTalk requires an NVIDIA CUDA GPU; Sathi AI will use CPU fallback."
}

if (-not (Test-Path $VenvPython)) {
  python -m venv (Join-Path $RepoRoot ".venv")
}

if (-not (Test-Path (Join-Path $MuseTalkDir "musetalk"))) {
  Write-Host "Cloning TMElyralab/MuseTalk into $MuseTalkDir ..."
  git clone --depth 1 https://github.com/TMElyralab/MuseTalk.git $MuseTalkDir
}

$ReqFile = Join-Path $MuseTalkDir "requirements.txt"
if (Test-Path $ReqFile) {
  & $VenvPython -m pip install -r $ReqFile
}

New-Item -ItemType Directory -Force -Path $WeightsDir | Out-Null
Write-Host "`nPlace your downloaded MuseTalk model checkpoints in:" -ForegroundColor Yellow
Write-Host "  $WeightsDir"
