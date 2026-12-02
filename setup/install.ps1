# Cài Video Agent trên Windows (PowerShell, chạy với quyền Administrator).
# Cần winget (có sẵn trên Windows 10/11).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

Write-Host "==> System packages"
winget install -e --id Gyan.FFmpeg
winget install -e --id OpenJS.NodeJS.LTS
winget install -e --id Python.Python.3.12
winget install -e --id ChrisBagwell.SoX
winget install -e --id eSpeak-NG.eSpeak-NG
winget install -e --id MiKTeX.MiKTeX   # chỉ cần cho cảnh công thức (Manim MathTex)

Write-Host "==> Fonts (Be Vietnam Pro) - cài cho user hiện tại"
$fontDir = "$env:LOCALAPPDATA\Microsoft\Windows\Fonts"
New-Item -ItemType Directory -Force -Path $fontDir | Out-Null
Get-ChildItem assets\fonts\*.ttf, brands\*\fonts\*.ttf | ForEach-Object {
  Copy-Item $_.FullName $fontDir -Force
  New-ItemProperty -Path "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts" -Name "$($_.BaseName) (TrueType)" -Value (Join-Path $fontDir $_.Name) -PropertyType String -Force | Out-Null
}

Write-Host "==> Python venv"
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -U pip
.\.venv\Scripts\pip install -r requirements.txt

winget install -e --id FluidSynth.FluidSynth
Write-Host "==> Offline models: chạy setup/download_models.sh trong Git Bash, và tải FluidR3_GM.sf2 vào models\"

Write-Host "==> Remotion"
Push-Location templates\remotion; npm install; npx remotion browser ensure; Pop-Location

.\.venv\Scripts\python -m vagent.doctor
Write-Host "Xong. Mỗi lần làm việc: .\.venv\Scripts\Activate.ps1"
