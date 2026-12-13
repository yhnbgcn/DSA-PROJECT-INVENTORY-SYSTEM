#define AppName "stox."
#define AppVersion "1.0.0"

[Setup]
AppId={{B7C1D5E2-3F4A-4C61-9A8E-5D2E7A1C9F10}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\stox
DefaultGroupName=stox
OutputDir=..\dist_installer
OutputBaseFilename=EngInventory_Setup_{#AppVersion}
SetupIconFile=..\assets\icons\shortcut.ico
UninstallDisplayIcon={app}\stox.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop icon"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "..\dist\stox\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\stox."; Filename: "{app}\stox.exe"
Name: "{group}\Uninstall stox."; Filename: "{uninstallexe}"
Name: "{autodesktop}\stox."; Filename: "{app}\stox.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\stox.exe"; Description: "Launch stox."; Flags: nowait postinstall skipifsilent
