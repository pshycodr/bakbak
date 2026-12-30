#ifndef AppVersion
  #define AppVersion "1.1.2"
#endif

#ifndef DistDir
  #define DistDir "..\..\dist\nuitka\main.dist"
#endif

#ifndef OutDir
  #define OutDir "..\..\out\windows"
#endif

[Setup]
AppId={{8E3F6D2A-4B9C-4E1F-9A7D-2C5B8F0E1D43}}
AppName=BakBak
AppVersion={#AppVersion}
AppVerName=BakBak {#AppVersion}
AppPublisher=BakBak
AppPublisherURL=https://github.com/pshycodr/bakbak
AppSupportURL=https://github.com/pshycodr/bakbak/issues
AppUpdatesURL=https://github.com/pshycodr/bakbak/releases
DefaultDirName={localappdata}\Programs\BakBak
DefaultGroupName=BakBak
PrivilegesRequired=lowest
UsePreviousAppDir=yes
CloseApplications=yes
CloseApplicationsFilter=bakbak.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
DisableWelcomePage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
OutputDir={#OutDir}
OutputBaseFilename=bakbak-{#AppVersion}-windows-x86_64-setup
SetupIconFile=..\..\assets\icons\bakbak.ico
UninstallDisplayIcon={app}\bakbak.exe
UninstallDisplayName=BakBak
Compression=lzma2
SolidCompression=yes
LicenseFile=..\..\LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_NOTICES"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\BakBak"; Filename: "{app}\bakbak.exe"
Name: "{autodesktop}\BakBak"; Filename: "{app}\bakbak.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "BakBak"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\bakbak.exe"; Description: "Launch BakBak"; Flags: nowait postinstall skipifsilent
