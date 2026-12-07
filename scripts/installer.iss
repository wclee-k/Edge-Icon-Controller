; Compile after scripts/build.ps1 with the official Inno Setup compiler.
#define AppVersion "0.1.0"

[Setup]
AppId={{36D75646-F741-4ECB-8738-C65313CB2D0F}
AppName=Edge Icon Controller
AppVersion={#AppVersion}
AppPublisher=wclee-k
AppPublisherURL=https://github.com/wclee-k
DefaultDirName={localappdata}\Programs\Edge Icon Controller
DefaultGroupName=Edge Icon Controller
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
AllowNoIcons=no
OutputDir=..\dist
OutputBaseFilename=Edge-Icon-Controller-Setup-{#AppVersion}
SetupIconFile=..\src\edgedock\assets\edge-icon-controller.ico
UninstallDisplayIcon={app}\EdgeIconController.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
LicenseFile=..\LICENSE
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\dist\EdgeIconController\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Icons]
Name: "{autoprograms}\Edge Icon Controller"; Filename: "{app}\EdgeIconController.exe"; Parameters: "--settings"; WorkingDir: "{app}"
Name: "{autodesktop}\Edge Icon Controller"; Filename: "{app}\EdgeIconController.exe"; Parameters: "--settings"; WorkingDir: "{app}"; Tasks: desktopicon

[InstallDelete]
Type: files; Name: "{autoprograms}\엣지독 설정.lnk"
Type: files; Name: "{autoprograms}\EdgeDock Settings.lnk"
Type: files; Name: "{app}\EdgeDock.exe"
Type: files; Name: "{app}\README.en.md"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "EdgeDock"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\EdgeIconController.exe"; Parameters: "--settings"; Description: "Open Edge Icon Controller Settings"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ExistingCommand, LegacyExe: String;
begin
  { Preserve enabled login startup across the executable rename. }
  { An absent entry stays absent; custom commands are left alone. }
  if CurStep = ssPostInstall then
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'EdgeDock', ExistingCommand) then
    begin
      LegacyExe := ExpandConstant('{app}\EdgeDock.exe');
      if (CompareText(ExistingCommand, LegacyExe) = 0) or
         (CompareText(ExistingCommand, '"' + LegacyExe + '"') = 0) then
        RegWriteStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run',
          'EdgeDock', '"' + ExpandConstant('{app}\EdgeIconController.exe') + '"');
    end;
end;
