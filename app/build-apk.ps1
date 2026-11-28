<#
  Build the PaperScroll Android APK (Windows).

  One APK works for everybody: on first launch it asks for the address of *your* PaperScroll server and
  remembers it (Settings → 更换电脑 to change it). The interface is then loaded from that server, so later UI
  updates need no reinstall.

    .\build-apk.ps1                              # debug-signed APK
    .\build-apk.ps1 -Server http://100.x.y.z:8766  # same, with that address pre-filled on the setup page
    .\build-apk.ps1 -Release                     # release-signed; needs PAPERSCROLL_KEYSTORE(+_PASSWORD) env vars

  JDK 21 and the Android SDK are taken from JAVA_HOME / ANDROID_HOME, or from ..\toolchain
  (created by .\scripts\setup-android.ps1). Output: ..\dist\PaperScroll.apk and a copy in ..\web\download\
  so phones can download it from the server.
#>
param([string]$Server = $env:PAPERSCROLL_SERVER, [switch]$Release)
$ErrorActionPreference = 'Stop'
$R = Split-Path $PSScriptRoot -Parent; $T = Join-Path $R 'toolchain'
if (Test-Path "$T\jdk21") { $env:JAVA_HOME = "$T\jdk21" }              # the portable toolchain wins: Gradle needs JDK 21
if (Test-Path "$T\android-sdk") { $env:ANDROID_HOME = "$T\android-sdk" }
if (-not $env:JAVA_HOME -or -not $env:ANDROID_HOME) { throw 'JDK 21 / Android SDK not found: set JAVA_HOME and ANDROID_HOME, or run .\scripts\setup-android.ps1' }
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME; $env:Path = "$env:JAVA_HOME\bin;$env:Path"
if (Test-Path "$T\gradle-home") { $env:GRADLE_USER_HOME = "$T\gradle-home" }
if ($Release -and -not $env:PAPERSCROLL_KEYSTORE) { throw '-Release needs PAPERSCROLL_KEYSTORE and PAPERSCROLL_KEYSTORE_PASSWORD' }

Set-Location $PSScriptRoot
if (-not (Test-Path node_modules)) { npm ci; if ($LASTEXITCODE) { throw 'npm ci failed' } }
if (Test-Path www) { Remove-Item www -Recurse -Force }
Copy-Item shell www -Recurse                       # only the setup + offline pages; the UI comes from the server
"sdk.dir=$($env:ANDROID_HOME -replace '\\','\\')" | Set-Content android\local.properties -Encoding ASCII
npx cap sync android
if ($LASTEXITCODE) { throw 'cap sync failed' }
if ($Server) { node scripts/set-server.mjs $Server.TrimEnd('/'); if ($LASTEXITCODE) { throw 'set-server failed' } }
Set-Location android
$task = if ($Release) { 'assembleRelease' } else { 'assembleDebug' }
.\gradlew.bat $task --no-daemon --console=plain
if ($LASTEXITCODE) { throw 'gradle failed' }
$apk = if ($Release) { 'app\build\outputs\apk\release\app-release.apk' } else { 'app\build\outputs\apk\debug\app-debug.apk' }
New-Item -ItemType Directory "$R\dist" -Force | Out-Null
Copy-Item $apk "$R\dist\PaperScroll.apk" -Force
New-Item -ItemType Directory "$R\web\download" -Force | Out-Null
Copy-Item "$R\dist\PaperScroll.apk" "$R\web\download\PaperScroll.apk" -Force
Get-Item "$R\dist\PaperScroll.apk" | Select-Object Name, Length, LastWriteTime
"BUILD_OK  ($task$(if ($Server) { ", pre-filled: $Server" }))"
