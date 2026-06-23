; SDMAS_Setup.iss  — Inno Setup 6 installer script
; Compile with:  iscc installer\SDMAS_Setup.iss
; Prerequisite:  pyinstaller SDMAS.spec   (produces dist\SDMAS\)

#define MyAppName      "SDMAS"
#define MyAppVersion   "1.0.0"
#define MyAppPublisher "School Data Management and Analytics System"
#define MyAppURL       "https://github.com/your-repo/sdmas"
#define MyAppExeName   "SDMAS.exe"
; Path to the PyInstaller onedir output, relative to the installer\ folder
#define MyDistDir      "..\dist\SDMAS"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
; Output the installer .exe into the installer\ folder itself
OutputDir=.
OutputBaseFilename=SDMAS_Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
; Require admin so we can write to Program Files
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon";     Description: "{cm:CreateDesktopIcon}";     GroupDescription: "{cm:AdditionalIcons}"
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; ── Main application tree (entire PyInstaller onedir output) ─────────────────
Source: "{#MyDistDir}\*"; DestDir: "{app}"; \
    Flags: ignoreversion recursesubdirs createallsubdirs

; ── Companion / config files ─────────────────────────────────────────────────
; Ship .env.example alongside the exe so the user can fill in credentials
Source: "..\\.env.example"; DestDir: "{app}"; Flags: ignoreversion onlyifdoesntexist
; Ship database schema for manual MySQL initialisation
Source: "..\database.sql";  DestDir: "{app}"; Flags: ignoreversion
; Documentation
Source: "..\README.md";      DestDir: "{app}"; Flags: ignoreversion
Source: "..\SETUP_GUIDE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\Documentation\*"; DestDir: "{app}\Documentation"; \
    Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
; Runtime directories the app writes to — grant full control to all users
; so the app works whether launched by admin or a standard user account.
Name: "{app}\logs";              Permissions: users-full
Name: "{app}\logs\crash_reports"; Permissions: users-full
Name: "{app}\backups";           Permissions: users-full
Name: "{app}\plots";             Permissions: users-full
Name: "{app}\assets";            Permissions: users-full
Name: "{app}\assets\papers";     Permissions: users-full

[Icons]
; Start Menu
Name: "{group}\{#MyAppName}";           Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
; Desktop shortcut (optional, controlled by Tasks)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; \
    Tasks: desktopicon
; Quick Launch (optional)
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; \
    Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon

[Run]
; Launch the app after install — runasoriginaluser ensures it starts as the
; logged-in user (not elevated), skipifsilent skips in silent-install mode.
Filename: "{app}\{#MyAppExeName}"; \
    Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; \
    Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallDelete]
; Remove runtime-generated files on uninstall so nothing is left behind
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\backups"
Type: filesandordirs; Name: "{app}\plots"

[Code]
{ ── Warn if Visual C++ 2015-2022 Redistributable (x64) is absent ── }
function VCRedistInstalled: Boolean;
var
  Installed: Cardinal;
begin
  Result :=
    RegQueryDWordValue(
      HKEY_LOCAL_MACHINE,
      'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
      'Installed', Installed)
    and (Installed = 1);
end;

procedure InitializeWizard;
begin
  if not VCRedistInstalled then
    MsgBox(
      'Microsoft Visual C++ 2015-2022 Redistributable (x64) was not detected.' + #13#10 +
      'The application may fail to start without it.' + #13#10 + #13#10 +
      'Download from:' + #13#10 +
      'https://aka.ms/vs/17/release/vc_redist.x64.exe',
      mbInformation, MB_OK);
end;

{ ── Copy .env.example to .env on first install if .env does not exist ── }
procedure CurStepChanged(CurStep: TSetupStep);
var
  EnvExample, EnvFile: String;
begin
  if CurStep = ssPostInstall then
  begin
    EnvExample := ExpandConstant('{app}\.env.example');
    EnvFile    := ExpandConstant('{app}\.env');
    if FileExists(EnvExample) and not FileExists(EnvFile) then
      FileCopy(EnvExample, EnvFile, False);
  end;
end;
