; Bo cai Nam Linh Digital Shield (Inno Setup 6).
; Build: ISCC.exe /DMyAppVersion=1.4.0 installer\NamLinhShield.iss  (file exe phai nam o dist\NamLinhShield.exe)

#ifndef MyAppVersion
  #define MyAppVersion "1.4.0"
#endif

[Setup]
AppId={{3decd424-2550-4ada-9bed-5d86de67e52c}
AppName=Nam Linh Digital Shield
AppVersion={#MyAppVersion}
AppPublisher=Cong ty TNHH Giai phap va Ung dung Cong nghe Nam Linh
DefaultDirName={autopf}\NamLinhShield
DefaultGroupName=Nam Linh Digital Shield
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=NamLinhShield-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Nam Linh Digital Shield
UninstallDisplayIcon={app}\NamLinhShield.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\dist\NamLinhShield.exe"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
; Thu muc du lieu: may con doc/ghi duoc (usage, log), file cau hinh duoc khoa o buoc sau.
Name: "{commonappdata}\NamLinhShield"; Permissions: users-modify

[Icons]
Name: "{group}\Nam Linh Digital Shield"; Filename: "{app}\NamLinhShield.exe"
Name: "{group}\Go cai dat Nam Linh Digital Shield"; Filename: "{uninstallexe}"

[Registry]
; Chay dich vu khi may khoi dong/dang nhap. Dich vu tu thoat neu tai khoan khong phai con (xem child_user).
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "NamLinhShield"; ValueData: """{app}\NamLinhShield.exe"" run"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\NamLinhShield.exe"; Description: "Mo cai dat ban dau"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM NamLinhShield.exe"; Flags: runhidden; RunOnceId: "StopAgent"

[Code]
function StopRunningAgent(): Boolean;
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM NamLinhShield.exe', '', SW_HIDE,
       ewWaitUntilTerminated, ResultCode);
  Result := True;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopRunningAgent();
  Result := '';
end;

function AllDigits(const S: String): Boolean;
var
  I: Integer;
begin
  Result := True;
  for I := 1 to Length(S) do
    if (S[I] < '0') or (S[I] > '9') then
      Result := False;
end;

function InitializeUninstall(): Boolean;
var
  Pin: String;
  ResultCode: Integer;
begin
  Result := False;
  if not InputQuery('Go cai dat Nam Linh Digital Shield',
                    'Nhap ma 6 so hien tren app phu huynh:', Pin) then
    Exit;
  Pin := Trim(Pin);
  if (Length(Pin) <> 6) or (not AllDigits(Pin)) then
  begin
    MsgBox('Ma phai gom dung 6 chu so.', mbError, MB_OK);
    Exit;
  end;
  if Exec(ExpandConstant('{app}\NamLinhShield.exe'), 'check-uninstall ' + Pin, '', SW_HIDE,
          ewWaitUntilTerminated, ResultCode) and (ResultCode = 0) then
    Result := True
  else
    MsgBox('Ma khong dung hoac may chua duoc lien ket. Khong the go cai dat.', mbError, MB_OK);
end;
