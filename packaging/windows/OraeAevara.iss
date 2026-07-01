; Orae Aevara — Inno Setup installer (Phase 20.7 / 25.C7)
; Build: scripts/build_windows_installer.py (requires Inno Setup 6+)

#ifndef MyAppVersion
  #define MyAppVersion "1.0.1"
#endif
#ifndef OutputDirRel
  #define OutputDirRel "..\..\dist\windows"
#endif
#ifndef StagingDirRel
  #define StagingDirRel "..\..\dist\OraeAevara_staging"
#endif

#define MyAppName "Orae Aevara"
#define MyAppPublisher "Orae Aevara Project"
#define MyAppURL "https://github.com/orae-aevara/orae-aevara"
#define MyAppExeName "OraeAevara.exe"
#define StagingDir StagingDirRel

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
InfoBeforeFile=..\..\docs\archive\ORAE_AEVARA_v1_0_1_RELEASE.md
OutputDir={#OutputDirRel}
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
VersionInfoVersion={#MyAppVersion}.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=Aevaran Observatory and Calendar (offline engine bundle)
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoCopyright=Copyright (C) 2026 {#MyAppPublisher}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
FinishedLabel=Orae Aevara v{#MyAppVersion} has been successfully installed.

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

[InstallDelete]
; Remove stale Expo export bundles before upgrade (Inno ignoreversion leaves orphans).
Type: files; Name: "{app}\frontend\dist\_expo\static\js\web\entry-*.js"
Type: files; Name: "{app}\frontend\dist\_expo\static\js\web\empty-module-*.js"
Type: files; Name: "{app}\frontend\dist\_expo\static\js\web\index-*.js"
Type: files; Name: "{app}\frontend\dist\_expo\static\js\web\legacy-*.js"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\user"

[Code]
function VerifyReleaseAssets(): Boolean;
var
  WasmPath, ManifestPath, SignaturePath, OfflineFlag: String;
begin
  Result := True;
  WasmPath := ExpandConstant('{app}\release\wasm\engine.wasm');
  ManifestPath := ExpandConstant('{app}\release\release_manifest.json');
  SignaturePath := ExpandConstant('{app}\release\signature.txt');
  OfflineFlag := ExpandConstant('{app}\release\OFFLINE_ONLY.flag');

  if not FileExists(WasmPath) then
  begin
    MsgBox(
      'Warning: WASM engine artifact missing. Offline deterministic mode may be impaired.',
      mbInformation, MB_OK);
    Result := False;
  end;

  if not FileExists(ManifestPath) then
  begin
    MsgBox(
      'Warning: release_manifest.json missing — integrity verification unavailable.',
      mbInformation, MB_OK);
    Result := False;
  end;

  if not FileExists(SignaturePath) then
  begin
    MsgBox(
      'Warning: signature.txt missing — release manifest is not verifiable.',
      mbInformation, MB_OK);
    Result := False;
  end;

  if not FileExists(OfflineFlag) then
  begin
    MsgBox(
      'Warning: OFFLINE_ONLY.flag missing — package may not enforce offline runtime.',
      mbInformation, MB_OK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    VerifyReleaseAssets();
  end;
end;

function InitializeSetup(): Boolean;
var
  StagingWasm: String;
begin
  Result := True;
  StagingWasm := ExpandConstant('{#StagingDir}\release\wasm\engine.wasm');
  if not FileExists(StagingWasm) then
  begin
    MsgBox(
      'Warning: staging bundle is missing WASM engine. Rebuild with build_windows_installer.py.',
      mbInformation, MB_OK);
  end;
end;
