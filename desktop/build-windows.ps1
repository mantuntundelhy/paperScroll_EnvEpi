# Build the Windows desktop app and its installer:
#   dist\desktop\PaperScroll\PaperScroll.exe      (portable folder)
#   dist\PaperScroll-Setup-<version>.exe          (installer, per-user, no admin rights)
#
# Needs: uv (https://docs.astral.sh/uv/) and an internet connection the first time (Python packages, Inno Setup).
# Usage: powershell -ExecutionPolicy Bypass -File desktop\build-windows.ps1 [-SkipInstaller]
param([switch]$SkipInstaller)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Desk = $PSScriptRoot
Set-Location $Root

$Version = (Select-String -Path server\paperscroll\__init__.py -Pattern '__version__ = "(.+)"').Matches[0].Groups[1].Value
Write-Host "PaperScroll desktop $Version"

# 1. build environment (separate from server\.venv)
$Py = "$Desk\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { uv venv "$Desk\.venv" --python 3.12 }
uv pip install --python $Py -r server\pyproject.toml "pystray>=0.19" "pillow>=10" "pywebview>=5.3" "pyinstaller>=6.10"
if ($LASTEXITCODE) { throw "pip install failed" }

# 2. the APK, if one was built, ships inside so phones can download it from the computer
if (-not (Test-Path web\download\PaperScroll.apk)) { Write-Host "(no web\download\PaperScroll.apk: phones will be sent to GitHub Releases)" }

# 3. one-folder app
& "$Desk\.venv\Scripts\pyinstaller.exe" "$Desk\paperscroll.spec" --noconfirm --distpath dist\desktop --workpath dist\desktop-build
if ($LASTEXITCODE) { throw "pyinstaller failed" }
Write-Host "app: dist\desktop\PaperScroll\PaperScroll.exe"
if ($SkipInstaller) { exit 0 }

# 4. installer (Inno Setup 7, installed once into toolchain\inno)
$Iscc = @("$Root\toolchain\inno\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) {
  $tmp = "$env:TEMP\innosetup-7.1.1-x64.exe"
  Invoke-WebRequest "https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe" -OutFile $tmp -UseBasicParsing
  Start-Process $tmp -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/CURRENTUSER", "/DIR=`"$Root\toolchain\inno`"" -Wait
  $Iscc = "$Root\toolchain\inno\ISCC.exe"
  if (-not (Test-Path $Iscc)) { throw "Inno Setup install failed" }
}
& $Iscc "/DAppVersion=$Version" "$Desk\installer.iss"
if ($LASTEXITCODE) { throw "ISCC failed" }
Get-Item "dist\PaperScroll-Setup-$Version.exe" | ForEach-Object { "{0}  {1:N1} MB" -f $_.FullName, ($_.Length / 1MB) }
