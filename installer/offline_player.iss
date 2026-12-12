#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{B6F0C5A2-7E34-4C61-9A55-0F0E7A1D2C11}
AppName=Offline Player
AppVersion={#AppVersion}
AppPublisher=Offline Player
DefaultDirName={localappdata}\Programs\Offline Player
DefaultGroupName=Offline Player
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=OfflinePlayer-Setup
SetupIconFile=..\assets\icon\app_icon.ico
UninstallDisplayIcon={app}\OfflinePlayer.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "assoc"; Description: "Show Offline Player in the ""Open with"" menu for video files"; GroupDescription: "File types:"

[Files]
Source: "..\build\windows\x64\runner\Release\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Offline Player"; Filename: "{app}\OfflinePlayer.exe"
Name: "{autodesktop}\Offline Player"; Filename: "{app}\OfflinePlayer.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Classes\OfflinePlayer.Video"; ValueType: string; ValueName: ""; ValueData: "Video file"; Flags: uninsdeletekey; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\OfflinePlayer.Video\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\OfflinePlayer.exe,0"; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\OfflinePlayer.Video\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\OfflinePlayer.exe"" ""%1"""; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\Applications\OfflinePlayer.exe\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\OfflinePlayer.exe"" ""%1"""; Flags: uninsdeletekey; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.mp4\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.mkv\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.webm\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.avi\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.mov\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.m4v\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.ts\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.m2ts\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.mts\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.wmv\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.flv\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.mpg\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.mpeg\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.3gp\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.ogv\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKCU; Subkey: "Software\Classes\.vob\OpenWithProgids"; ValueType: none; ValueName: "OfflinePlayer.Video"; Flags: uninsdeletevalue; Tasks: assoc

[Run]
Filename: "{app}\OfflinePlayer.exe"; Description: "Launch Offline Player"; Flags: nowait postinstall skipifsilent
