; Custodian setup. Build with build.bat, which passes /DAppVersion=x.y.z
#ifndef AppVersion
  #error Pass /DAppVersion=x.y.z
#endif
#define AppName "Custodian"

[Setup]
AppId={{7C1B7E0A-5C0E-4B0B-9E4E-CF1B2E6D4A31}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Prathamesh Sharma
AppPublisherURL=https://github.com/Prathamesh2640/Custodian
VersionInfoVersion={#AppVersion}
; Program Files: the app can elevate, so ordinary programs must not be able to replace its files
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
AppMutex=CustodianAppMutex
CloseApplications=yes
ChangesEnvironment=yes
OutputDir=..\dist
OutputBaseFilename=Custodian-Setup-{#AppVersion}
SetupIconFile=..\src\icon.ico
UninstallDisplayIcon={app}\Custodian.exe
LicenseFile=..\LICENSE
WizardStyle=modern
Compression=lzma2/ultra64
SolidCompression=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop icon"
Name: "addtopath"; Description: "Add Custodian to PATH (type 'custodian' in a terminal)"

[InstallDelete]
; drop files of an older version before copying the new ones
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Custodian\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\Custodian.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Custodian.exe"; Tasks: desktopicon

[Registry]
; lets Win+R "custodian" work even without the PATH task
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\App Paths\Custodian.exe"; ValueType: string; ValueData: "{app}\Custodian.exe"; Flags: uninsdeletekey

[Run]
Filename: "{app}\Custodian.exe"; Description: "Start {#AppName}"; Flags: nowait postinstall skipifsilent

[Code]
function EnvRoot: Integer;
begin
  if IsAdminInstallMode then Result := HKEY_LOCAL_MACHINE else Result := HKEY_CURRENT_USER;
end;

function EnvKey: String;
begin
  if IsAdminInstallMode then
    Result := 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'
  else
    Result := 'Environment';
end;

// Adds or removes exactly the {app} entry; every other PATH entry is left as it was.
procedure SetOnPath(Add: Boolean);
var
  Path, Entry: String;
  P: Integer;
  LastWithoutSemicolon: Boolean;
begin
  Entry := ExpandConstant('{app}');
  if not RegQueryStringValue(EnvRoot, EnvKey, 'Path', Path) then
    Path := '';
  P := Pos(';' + Lowercase(Entry) + ';', ';' + Lowercase(Path) + ';');
  if Add then
  begin
    if P > 0 then exit;
    // keep the value's style: with or without a trailing semicolon
    if Path = '' then Path := Entry
    else if Path[Length(Path)] = ';' then Path := Path + Entry + ';'
    else Path := Path + ';' + Entry;
  end
  else
  begin
    if P = 0 then exit;
    LastWithoutSemicolon := P + Length(Entry) > Length(Path);
    Delete(Path, P, Length(Entry) + 1);
    if LastWithoutSemicolon and (Path <> '') then
      Delete(Path, Length(Path), 1);
  end;
  RegWriteExpandStringValue(EnvRoot, EnvKey, 'Path', Path);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') then
    SetOnPath(True);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    SetOnPath(False);
end;
