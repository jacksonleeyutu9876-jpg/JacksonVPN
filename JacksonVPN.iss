#define MyAppName "Jackson VPN"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "Jackson"
#define MyAppExeName "JacksonVPN.exe"

[Setup]
AppId={{D29F5C6A-65AB-4DA2-96B2-83A4B2F8C010}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Jackson VPN
DefaultGroupName=Jackson VPN
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=JacksonVPN-Setup-2.0.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupLogging=yes

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加选项："; Flags: unchecked

[Files]
Source: "dist\JacksonVPN.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Jackson VPN"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Jackson VPN"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "启动 Jackson VPN"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\JacksonVPN\cache"
