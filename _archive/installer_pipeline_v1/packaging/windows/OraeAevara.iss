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
UsePreviousAppDir=no
DisableDirPage=yes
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
; Remove stale desktop embed and export trees before upgrade (Inno wildcards do not recurse).
Type: filesandordirs; Name: "{app}\frontend"
Type: filesandordirs; Name: "{app}\tauri"
Type: filesandordirs; Name: "{app}\wasm"
Type: files; Name: "{app}\install_manifest.json"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\user"

[Code]
function CountEntryBundles(const WebDir: String; var EntryName: String): Integer;
var
  FindRec: TFindRec;
  Pattern: String;
begin
  Result := 0;
  EntryName := '';
  Pattern := WebDir + '\entry-*.js';
  if FindFirst(Pattern, FindRec) then
  try
    repeat
      Inc(Result);
      EntryName := FindRec.Name;
    until not FindNext(FindRec);
  finally
    FindClose(FindRec);
  end;
end;

function VerifyFrontendBundleHygiene(): Boolean;
var
  FprPath, WebDir, CertifiedEntry, FoundEntry: String;
  FprJson: TStringList;
  EntryCount, I: Integer;
  Line: String;
begin
  Result := True;
  FprPath := ExpandConstant('{app}\frontend\dist\.orae-frontend-provenance.json');
  WebDir := ExpandConstant('{app}\frontend\dist\_expo\static\js\web');
  if not FileExists(FprPath) then
  begin
    MsgBox(
      'Packaging failure: frontend provenance (FPR) missing after install.',
      mbError, MB_OK);
  Result := False;
    Exit;
  end;

  CertifiedEntry := '';
  FprJson := TStringList.Create;
  try
    FprJson.LoadFromFile(FprPath);
    for I := 0 to FprJson.Count - 1 do
    begin
      Line := Trim(FprJson[I]);
      if Pos('"entry_bundle"', Line) > 0 then
      begin
        CertifiedEntry := Copy(Line, Pos(':', Line) + 1, Length(Line));
        CertifiedEntry := Trim(CertifiedEntry);
        StringChangeEx(CertifiedEntry, '"', '', True);
        StringChangeEx(CertifiedEntry, ',', '', True);
        Break;
      end;
    end;
  finally
    FprJson.Free;
  end;

  if CertifiedEntry = '' then
  begin
    MsgBox(
      'Packaging failure: FPR entry_bundle missing after install.',
      mbError, MB_OK);
    Result := False;
    Exit;
  end;

  EntryCount := CountEntryBundles(WebDir, FoundEntry);
  if EntryCount <> 1 then
  begin
    MsgBox(
      'Packaging failure: expected exactly one entry bundle on disk, found ' +
      IntToStr(EntryCount) + '.',
      mbError, MB_OK);
    Result := False;
    Exit;
  end;

  if FoundEntry <> CertifiedEntry then
  begin
    MsgBox(
      'Packaging failure: installed entry bundle does not match FPR (' +
      FoundEntry + ' != ' + CertifiedEntry + ').',
      mbError, MB_OK);
    Result := False;
  end;
end;

function VerifyInstallManifest(): Boolean;
var
  ManifestPath: String;
begin
  Result := True;
  ManifestPath := ExpandConstant('{app}\install_manifest.json');
  if not FileExists(ManifestPath) then
  begin
    MsgBox(
      'Packaging failure: install_manifest.json missing after install.',
      mbError, MB_OK);
    Result := False;
    Exit;
  end;
  if Pos('Program Files', ExpandConstant('{app}')) = 0 then
  begin
    MsgBox(
      'Packaging failure: install root is not under Program Files.',
      mbError, MB_OK);
    Result := False;
  end;
end;

function VerifyReleaseAssets(): Boolean;
var
  WasmPath, ManifestPath, SignaturePath, OfflineFlag, AevaraStatePath: String;
begin
  Result := True;
  WasmPath := ExpandConstant('{app}\release\wasm\engine.wasm');
  ManifestPath := ExpandConstant('{app}\release\release_manifest.json');
  SignaturePath := ExpandConstant('{app}\release\signature.txt');
  OfflineFlag := ExpandConstant('{app}\release\OFFLINE_ONLY.flag');
  AevaraStatePath := ExpandConstant('{app}\release\aevara_state.json');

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

  if not FileExists(AevaraStatePath) then
  begin
    MsgBox(
      'Warning: aevara_state.json missing — temporal lock binding unavailable.',
      mbInformation, MB_OK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if not VerifyInstallManifest() then
      Abort;
    if not VerifyFrontendBundleHygiene() then
      Abort;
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
