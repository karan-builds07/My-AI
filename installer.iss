; Inno Setup Script for Project Antigravity — My AI
; Packaging standalone Embedded Python runtime and application

#define MyAppName "My AI"
#define MyAppVersion "1.2.0"
#define MyAppPublisher "Project Antigravity"
#define MyAppURL "https://github.com/karan-builds07/My-AI"
#define MyAppExeName "Antigravity.bat"
#define MyAppIconFile "assets\myai.ico"

[Setup]
AppId={{D97B7C6E-2C4E-4EA4-B6E9-968940C5D761}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=LICENSE.txt
OutputDir=dist
OutputBaseFilename=MyAI-Setup-v{#MyAppVersion}
SetupIconFile={#MyAppIconFile}
Compression=lzma2/max
SolidCompression=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
DisableWelcomePage=no
UninstallDisplayIcon={app}\assets\myai.ico
UninstallDisplayName={#MyAppName}
VersionInfoVersion={#MyAppVersion}
VersionInfoProductName={#MyAppName}
VersionInfoDescription={#MyAppName} — Local Desktop AI Assistant
VersionInfoCopyright=Copyright (C) 2026 Project Antigravity

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Application files — explicitly exclude .env files, credentials, and all neural model weights
Source: "build\Antigravity\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: ".env,*.env,.env.*,credentials.*,*.pth,*.pt,*.index,*.onnx,legacy_rvc_assets\*,data\conversation_history.json,logs\*"
; Ensure application icon is always installed (referenced by shortcuts and uninstall entry)
Source: "assets\myai.ico"; DestDir: "{app}\assets"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}\{#MyAppName} (Text Mode)"; Filename: "{app}\Antigravity.bat"; WorkingDir: "{app}"; IconFilename: "{app}\assets\myai.ico"
Name: "{autoprograms}\{#MyAppName}\{#MyAppName} (Voice Mode)"; Filename: "{app}\Antigravity_Voice.bat"; WorkingDir: "{app}"; IconFilename: "{app}\assets\myai.ico"
Name: "{autoprograms}\{#MyAppName}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\Antigravity.bat"; WorkingDir: "{app}"; IconFilename: "{app}\assets\myai.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\logs"
Type: files; Name: "{app}\data\conversation_history.json"
Type: filesandordirs; Name: "{app}\app\__pycache__"
Type: filesandordirs; Name: "{app}\runtime\site-packages\__pycache__"
