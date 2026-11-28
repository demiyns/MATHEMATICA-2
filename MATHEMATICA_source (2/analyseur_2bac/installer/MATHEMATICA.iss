; Script Inno Setup 6 - MATHÉMATICA (fichier enregistré en UTF-8 avec BOM)
#define MyAppName "MATHÉMATICA"
#define MyAppVersion "1.0.0"
#define MyAppExe "MATHEMATICA.exe"

[Setup]
AppId={{6B1E6B0A-4D5C-4F0B-9A55-3C2D7A1F0E11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=MATHÉMATICA
DefaultDirName={autopf}\MATHEMATICA
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Setup_MATHEMATICA
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExe}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
CloseApplications=yes
; Mise à jour : même AppId -> remplace les fichiers du programme ; les données utilisateur (%APPDATA%\MATHEMATICA) ne sont jamais touchées.

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\MATHEMATICA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; IconFilename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon
Name: "{autoprograms}\Désinstaller {#MyAppName}"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

; Pas de section [UninstallDelete] pour %APPDATA% : fonctions enregistrées, historique et préférences sont conservés.
