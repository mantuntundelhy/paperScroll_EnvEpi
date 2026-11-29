; Inno Setup 7 script for the Windows installer (PaperScroll-Setup-<version>.exe). Built by build-windows.ps1.
; Per-user install: no administrator rights needed. Data lives in %APPDATA%\PaperScroll and is kept on uninstall.

#ifndef AppVersion
  #define AppVersion "0.3.2"
#endif

[Setup]
AppId={{C2323911-C481-41E5-8C55-BECAB58F1D5F}
AppName=PaperScroll
AppVersion={#AppVersion}
AppPublisher=PaperScroll contributors
AppPublisherURL=https://github.com/yanggoumao2/paperscroll
DefaultDirName={localappdata}\Programs\PaperScroll
DefaultGroupName=PaperScroll
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=PaperScroll-Setup-{#AppVersion}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\PaperScroll.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "zh"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
zh.AutoStart=开机时自动启动（手机随时能连上）
en.AutoStart=Start PaperScroll when I sign in (so the phone can always connect)
zh.Desktop=在桌面创建快捷方式
en.Desktop=Create a desktop shortcut
zh.Launch=现在打开 PaperScroll
en.Launch=Open PaperScroll now

[Tasks]
Name: "autostart"; Description: "{cm:AutoStart}"
Name: "desktopicon"; Description: "{cm:Desktop}"

[Files]
Source: "..\dist\desktop\PaperScroll\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PaperScroll"; Filename: "{app}\PaperScroll.exe"
Name: "{userdesktop}\PaperScroll"; Filename: "{app}\PaperScroll.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "PaperScroll"; \
  ValueData: """{app}\PaperScroll.exe"" --background"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\PaperScroll.exe"; Description: "{cm:Launch}"; Flags: nowait postinstall skipifsilent
; in-app update (silent install started by PaperScroll itself with /UPDATE=1): open it again afterwards
Filename: "{app}\PaperScroll.exe"; Flags: nowait; Check: IsUpdate

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM PaperScroll.exe /F"; Flags: runhidden; RunOnceId: "StopApp"

[Code]
function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:UPDATE|0}') = '1';
end;

// the tray menu can switch start-at-login on even if the installer task was not chosen: always clean it up
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'PaperScroll');
end;
