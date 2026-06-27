; Orae Aevara v1.0.1 — Inno Setup installer script (Phase 20.7)
; Build: scripts/build_orae_aevara_release.py (requires Inno Setup 6+)

#define MyAppName "Orae Aevara"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Orae Aevara Project"
#define MyAppURL "https://github.com/orae-aevara/orae-aevara"
#define MyAppExeName "OraeAevara.exe"
#define StagingDir "..\..\dist\OraeAevara_staging"

[Setup]
AppId={{B4E8F2A1-9C3D-4F6E-A1B2-3D4E5F607182}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\..\LICENSE.txt
InfoBeforeFile=..\..\docs\ORAE_AEVARA_v1_0_1_RELEASE.md
OutputDir=..\..\dist\OraeAevara_v1.0.1
OutputBaseFilename=OraeAevara_Setup
SetupIconFile=OraeAevara.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=no
VersionInfoVersion=1.0.1.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=Aevaran Observatory and Calendar
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoCopyright=Copyright (C) 2026 {#MyAppPublisher}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
FinishedLabel=Orae Aevara v1.0.1 has been successfully installed.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "{#StagingDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Comment: "Aevaran Observatory and Calendar"
Name: "{group}\Release Notes"; Filename: "{app}\RELEASE_NOTES.md"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; Comment: "Aevaran Observatory and Calendar"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Orae Aevara now"; Flags: nowait postinstall skipifsilent unchecked
Filename: "{app}\RELEASE_NOTES.md"; Description: "Open Release Notes"; Flags: postinstall shellexec skipifsilent unchecked

[UninstallDelete]
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\user"

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
end;
