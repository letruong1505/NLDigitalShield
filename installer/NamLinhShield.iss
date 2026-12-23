; Bo cai Nam Linh Digital (Inno Setup 6).
; Build: ISCC.exe /DMyAppVersion=1.5.0 installer\NamLinhShield.iss  (file exe phai nam o dist\NamLinhShield.exe)

#ifndef MyAppVersion
  #define MyAppVersion "1.5.0"
#endif

[Setup]
AppId={{3decd424-2550-4ada-9bed-5d86de67e52c}
AppName=Nam Linh Digital
SetupIconFile=..\assets\app.ico
AppVersion={#MyAppVersion}
AppPublisher=Cong ty TNHH Giai phap va Ung dung Cong nghe Nam Linh
DefaultDirName={autopf}\NamLinhShield
DefaultGroupName=Nam Linh Digital
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=NamLinhShield-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Nam Linh Digital
UninstallDisplayIcon={app}\NamLinhShield.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\dist\NamLinhShield.exe"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
; Thu muc du lieu: may con doc/ghi duoc (usage, log), file cau hinh duoc khoa o buoc sau.
Name: "{commonappdata}\NamLinhShield"; Permissions: users-modify

[Icons]
Name: "{group}\Nam Linh Digital"; Filename: "{app}\NamLinhShield.exe"

[Registry]
; Chay dich vu khi may khoi dong/dang nhap. Dich vu tu thoat neu tai khoan khong phai con (xem child_user).
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "NamLinhShield"; ValueData: """{app}\NamLinhShield.exe"" run"; Flags: uninsdeletevalue

[Run]
; Bat giam sat ngay trong tai khoan dang dang nhap (quyen thuong, khong phai quyen cua trinh cai dat).
Filename: "{app}\NamLinhShield.exe"; Parameters: "run"; Flags: nowait runasoriginaluser runhidden
Filename: "{app}\NamLinhShield.exe"; Description: "Mo cai dat ban dau"; Flags: postinstall nowait skipifsilent

[UninstallRun]
; Xoa tac vu truoc de lop he thong khong tu chay lai, roi dung tien trinh, roi go file hosts va chinh sach.
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /F /TN NamLinhShieldSystem"; Flags: runhidden; RunOnceId: "DropSystemTask"
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM NamLinhShield.exe"; Flags: runhidden; RunOnceId: "StopAgent"
Filename: "{app}\NamLinhShield.exe"; Parameters: "cleanup-machine"; Flags: runhidden waituntilterminated; RunOnceId: "CleanupMachine"
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /F /TN NamLinhShieldUninstall"; Flags: runhidden; RunOnceId: "DropUninstallTask"
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /F /TN NamLinhShieldWatch"; Flags: runhidden; RunOnceId: "DropWatchTask"
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /F /TN NamLinhShieldLogon"; Flags: runhidden; RunOnceId: "DropLogonTask"

[Code]
function StopRunningAgent(): Boolean;
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM NamLinhShield.exe', '', SW_HIDE,
       ewWaitUntilTerminated, ResultCode);
  Result := True;
end;

// Tac vu co quyen cao (SYSTEM, HIGHEST) de chay trinh go ma khong hien UAC.
// Chi app Nam Linh (sau khi tre nhap dung khoa go + ma TOTP) moi chay tac vu nay.
procedure CreateUninstallTask();
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\schtasks.exe'),
       '/Create /F /TN NamLinhShieldUninstall /SC ONCE /ST 00:00 /SD 01/01/2000 /RL HIGHEST /RU SYSTEM ' +
       '/TR "\"' + ExpandConstant('{uninstallexe}') + '\" /VERYSILENT /SUPPRESSMSGBOXES /NLS_PRE=1"',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopRunningAgent();
  Result := '';
end;

// Tu chay lai agent: khi con dang nhap, moi phut kiem tra va khoi dong lai neu da dung.
// Agent chi chay mot tien trinh (co khoa don), nen chay lap lai khong bi trung.
procedure CreateWatchdogTasks();
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\schtasks.exe'),
       '/Create /F /TN NamLinhShieldWatch /SC MINUTE /MO 1 /IT /RL LIMITED ' +
       '/TR "\"' + ExpandConstant('{app}\NamLinhShield.exe') + '\" run"',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec(ExpandConstant('{sys}\schtasks.exe'),
       '/Create /F /TN NamLinhShieldLogon /SC ONLOGON /RL LIMITED ' +
       '/TR "\"' + ExpandConstant('{app}\NamLinhShield.exe') + '\" run"',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

// Lop bao ve he thong (v1.5): chay quyen SYSTEM, moi phut kiem tra va chay lai neu da dung.
// Ghi file hosts + chinh sach Chrome/Edge moi khi danh sach doi, dong game, khoa may khi het gio.
procedure CreateSystemTask();
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\schtasks.exe'),
       '/Create /F /TN NamLinhShieldSystem /SC MINUTE /MO 1 /RU SYSTEM /RL HIGHEST ' +
       '/TR "\"' + ExpandConstant('{app}\NamLinhShield.exe') + '\" system-agent"',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec(ExpandConstant('{sys}\schtasks.exe'), '/Run /TN NamLinhShieldSystem',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    CreateUninstallTask();
    CreateWatchdogTasks();
    CreateSystemTask();
  end;
end;

function InitializeUninstall(): Boolean;
var
  ResultCode: Integer;
begin
  // Tac vu da xac thuc trong app (khoa go + TOTP): khong hoi lai.
  if ExpandConstant('{param:NLS_PRE|0}') = '1' then
  begin
    Result := True;
    Exit;
  end;
  // Go tu Programs and Features: hop thoai nhap ma TOTP nam trong NamLinhShield.exe.
  Result := Exec(ExpandConstant('{app}\NamLinhShield.exe'), 'uninstall-prompt', '', SW_SHOW,
                 ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
end;
