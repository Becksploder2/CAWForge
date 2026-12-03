; CAWForge self-contained Windows installer
; Compiled by the experimental release-packaging GitHub Actions workflow.
; The installer includes the compiled Go GUI, frozen Python scanner,
; runtime libraries, verified ONNX model, and ten user-provided face bases.
#define AppName "CAWForge Studio"
#define AppVersion "0.9.33-experimental"
#define AppPublisher "Wolfpack Studios"
[Setup]
AppId={{E662A524-414E-453E-BB46-032B2E3B98C8}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\CAWForge Studio
DefaultGroupName={#AppName}
OutputDir=installer-output
OutputBaseFilename=CAWForge-Studio-Experimental-Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
WizardStyle=modern
UninstallDisplayIcon={app}\CAWForge_Studio_Windows.exe
DisableWelcomePage=no
SetupLogging=yes
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
[Files]
; Python and ONNX runtime are bundled within face-scanner/.
Source: "dist\CAWForge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\CAWForge_Studio_Windows.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\CAWForge_Studio_Windows.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked
[Run]
Filename: "{app}\CAWForge_Studio_Windows.exe"; Description: "Launch CAWForge Studio"; Flags: nowait postinstall skipifsilent
