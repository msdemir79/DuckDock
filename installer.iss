[Setup]
AppName=DuckDock
AppVersion=1.1.1
DefaultDirName={autopf}\DuckDock
DefaultGroupName=DuckDock
OutputDir=Output
OutputBaseFilename=DuckDock-Setup
PrivilegesRequired=lowest
Compression=lzma2
SolidCompression=yes
DisableProgramGroupPage=yes
UninstallDisplayName=DuckDock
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