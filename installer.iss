#ifndef MyAppVersion
  #define MyAppVersion "1.5.0"
#endif

[Setup]
AppId={{9AC3949A-C1CD-4DB6-BFF7-54D8D60CEED5}
AppName=DuckDock
AppVersion={#MyAppVersion}
AppPublisher=DuckDock
DefaultDirName={autopf}\DuckDock
DefaultGroupName=DuckDock
OutputDir=Output
OutputBaseFilename=DuckDock-Setup
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma2
SolidCompression=yes
DisableProgramGroupPage=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
UninstallDisplayName=DuckDock
UninstallDisplayIcon={app}\DuckDock.exe
SetupIconFile=assets\duckdock.ico

[Tasks]
Name: "desktopicon"; Description: "Masaüstü kısayolu oluştur"; Flags: unchecked
Name: "autostart"; Description: "Windows ile birlikte başlat"

[Files]
Source: "dist\DuckDock\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\DuckDock"; Filename: "{app}\DuckDock.exe"
Name: "{autodesktop}\DuckDock"; Filename: "{app}\DuckDock.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DuckDock"; ValueData: """{app}\DuckDock.exe"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\DuckDock.exe"; Description: "DuckDock'u şimdi başlat"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM DuckDock.exe"; Flags: runhidden; RunOnceId: "StopDuckDock"
