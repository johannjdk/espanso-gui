; Inno Setup script for Espanso GUI (Windows x64)

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\build\windows\dist\Espanso GUI"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\dist"
#endif
#ifndef OutputBaseFilename
  #define OutputBaseFilename "espanso-gui-1.0.0-windows-x64-setup"
#endif
#ifndef IconFile
  #define IconFile "..\..\build\windows\espanso-gui.ico"
#endif
#ifndef LicenseFile
  #define LicenseFile "..\..\LICENSE"
#endif

[Setup]
AppId={{C7E2A91B-4F38-4D62-9A1E-5B8D2E7F4C3A}
AppName=Espanso GUI
AppVersion={#AppVersion}
AppVerName=Espanso GUI {#AppVersion}
AppPublisher=johannjdk
AppPublisherURL=https://github.com/johannjdk/espanso-gui
AppSupportURL=https://github.com/johannjdk/espanso-gui
AppUpdatesURL=https://github.com/johannjdk/espanso-gui/releases
DefaultDirName={autopf}\Espanso GUI
DefaultGroupName=Espanso GUI
AllowNoIcons=yes
LicenseFile={#LicenseFile}
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\Espanso GUI.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Espanso GUI"; Filename: "{app}\Espanso GUI.exe"
Name: "{group}\{cm:UninstallProgram,Espanso GUI}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Espanso GUI"; Filename: "{app}\Espanso GUI.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Espanso GUI.exe"; Description: "{cm:LaunchProgram,Espanso GUI}"; Flags: nowait postinstall skipifsilent
