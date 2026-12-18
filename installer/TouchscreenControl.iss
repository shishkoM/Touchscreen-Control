; Standard Inno Setup distribution. Device configuration is a bounded,
; install-only operation; the normal launcher and scheduled tasks are unchanged.
#ifndef Arch
  #error Supply /DArch=x64 or /DArch=arm64
#endif
#if Arch == "x64"
  #include "generated\x64\hashes.iss"
  #define AllowedArchitecture "x64os"
#elif Arch == "arm64"
  #include "generated\arm64\hashes.iss"
  #define AllowedArchitecture "arm64"
#else
  #error Unsupported target architecture
#endif
#define AppVersion "4.0.1"
#define RegistryPath "SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\TouchscreenControl_is1"
#define LegacyRegistryPath "SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\TouchscreenToggleSecure"
[Setup]
AppId=TouchscreenControl
AppName=שליטה במסך המגע (Touchscreen Toggle)
AppVersion={#AppVersion}
AppVerName=שליטה במסך המגע {#AppVersion}
DefaultDirName={autopf}\TouchscreenToggleSecure
DisableDirPage=yes
UsePreviousAppDir=no
DisableProgramGroupPage=yes
DisableWelcomePage=no
DisableStartupPrompt=yes
DisableReadyMemo=no
PrivilegesRequired=admin
ArchitecturesAllowed={#AllowedArchitecture}
ArchitecturesInstallIn64BitMode={#AllowedArchitecture}
MinVersion=10.0.19041
WizardStyle=modern
ShowLanguageDialog=no
SetupIconFile=..\Core\TouchOn-Compact-65d1bbc0436f.ico
UninstallDisplayIcon={app}\TouchOn-Compact-65d1bbc0436f.ico
OutputDir=..\dist
OutputBaseFilename=Touchscreen-Control-{#AppVersion}-Setup-{#Arch}
Compression=lzma2/max
SolidCompression=yes
SetupMutex=Global\TouchscreenControlInstaller
AllowCancelDuringInstall=no
CloseApplications=no
RestartApplications=no
Uninstallable=yes
CreateUninstallRegKey=yes
UninstallLogMode=append
UninstallDisplaySize=262144
VersionInfoVersion={#AppVersion}.0
VersionInfoDescription=Touchscreen Control Setup
VersionInfoProductName=Touchscreen Control

[Languages]
Name: "hebrew"; MessagesFile: "compiler:Languages\Hebrew.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "generated\{#Arch}\MaintenanceInstall.exe"; Flags: dontcopy

[UninstallDelete]
Type: files; Name: "{app}\MaintenanceRemove.exe"
Type: dirifempty; Name: "{app}"

[Code]
var
  ExistingInstall, Configured, Finished: Boolean;

procedure SHChangeNotify(EventID: Longint; Flags: LongWord; Item1: String; Item2: Longint);
  external 'SHChangeNotify@shell32.dll stdcall';

function VerifyFile(const Path, Hash: String): Boolean;
begin
  Result := False;
  if not FileExists(Path) then Exit;
  try
    Result := CompareText(GetSHA256OfFile(Path), Hash) = 0;
  except
    Result := False;
  end;
end;

function RunChecked(const Path, Hash: String): Boolean;
var
  ExitCode: Integer;
begin
  Result := False;
  if not VerifyFile(Path, Hash) then Exit;
  if not Exec(Path, '', ExpandConstant('{sys}'), SW_HIDE, ewWaitUntilTerminated, ExitCode) then Exit;
  Result := ExitCode = 0;
end;

function InitializeSetup(): Boolean;
begin
  Result := False;
  if RegKeyExists(HKLM64, '{#LegacyRegistryPath}') then begin
    MsgBox('יש להסיר תחילה את הגרסה הישנה דרך הגדרות Windows. המתקין החדש לא יסיר אותה אוטומטית.', mbInformation, MB_OK);
    Exit;
  end;
  ExistingInstall := RegKeyExists(HKLM64, '{#RegistryPath}');
  Result := True;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Location: String;
begin
  Result := '';
  if CompareText(RemoveBackslash(ExpandConstant('{app}')), RemoveBackslash(ExpandConstant('{autopf}\TouchscreenToggleSecure'))) <> 0 then begin
    Result := 'The installation directory must be the protected Program Files location.';
    Exit;
  end;
  if ExistingInstall then begin
    if not RegQueryStringValue(HKLM64, '{#RegistryPath}', 'InstallLocation', Location) then begin
      Result := 'The existing installation record cannot be verified.';
      Exit;
    end;
    if CompareText(RemoveBackslash(Location), RemoveBackslash(ExpandConstant('{app}'))) <> 0 then begin
      Result := 'Unexpected existing installation location.';
      Exit;
    end;
    { Same-build repair only. A changed maintenance binary requires an explicit
      uninstall first until the versioned migration is tested on Windows. }
    if not VerifyFile(ExpandConstant('{app}\MaintenanceRemove.exe'), '{#RemoveHash}') then begin
      Result := 'יש להסיר את הגרסה המותקנת לפני התקנת בנייה אחרת.';
      Exit;
    end;
  end else if DirExists(ExpandConstant('{app}')) then begin
    Result := 'The application directory already exists without a recognized installer record. Remove the previous installation first.';
    Exit;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Path: String;
begin
  if CurStep = ssInstall then begin
    WizardForm.StatusLabel.Caption := 'מגדיר את מסך המגע ומאמת את ההרשאות...';
    WizardForm.Refresh;
    ExtractTemporaryFile('MaintenanceInstall.exe');
    Path := ExpandConstant('{tmp}\MaintenanceInstall.exe');
    if not RunChecked(Path, '{#InstallHash}') then begin
      MsgBox('הגדרת מסך המגע לא הושלמה. ההתקנה נעצרה.', mbError, MB_OK);
      Abort;
    end;
    Configured := True;
  end;
  if CurStep = ssPostInstall then begin
    Finished := True;
    { One directory notification only after successful setup. No global refresh. }
    SHChangeNotify($1000, $2005, ExpandConstant('{userdesktop}'), 0);
  end;
end;

procedure DeinitializeSetup();
var
  Path: String;
begin
  { Configuration precedes the final Inno registration. If that registration
    fails on a fresh install, revoke the new configuration instead of leaving
    active elevated tasks with no ordinary uninstall entry. }
  if Configured and not Finished and not ExistingInstall then begin
    Path := ExpandConstant('{app}\MaintenanceRemove.exe');
    if RunChecked(Path, '{#RemoveHash}') then begin
      DeleteFile(Path);
      RemoveDir(ExpandConstant('{app}'));
    end else
      MsgBox('Installation failed and automatic recovery did not complete. Do not delete the application folder; retry cleanup with the maintainer.', mbError, MB_OK);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then begin
    { This event follows the normal uninstall confirmation. Do not allow the
      uninstaller to delete its recovery helper if task revocation or device
      restoration fails. }
    if not RunChecked(ExpandConstant('{app}\MaintenanceRemove.exe'), '{#RemoveHash}') then begin
      MsgBox('ההסרה לא הושלמה. יש להשאיר את הקבצים ולנסות להסיר שוב לאחר פתרון התקלה.', mbError, MB_OK);
      Abort;
    end;
  end;
end;
