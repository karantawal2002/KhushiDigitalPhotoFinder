[Setup]
AppId={{9A3A5E2B-1B34-4D71-9A70-KHUSHIDIGITAL001}
AppName=KHUSHI DIGITAL Smart Photo Finder
AppVersion=1.0.0
AppPublisher=KHUSHI DIGITAL
DefaultDirName={autopf}\Khushi Digital\Smart Photo Finder
DefaultGroupName=KHUSHI DIGITAL Smart Photo Finder
OutputDir=Output
OutputBaseFilename=KhushiDigitalSetup
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
UninstallDisplayIcon={app}\KhushiDigitalPhotoFinder.exe

[Files]
Source: "dist\KhushiDigitalPhotoFinder\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\KHUSHI DIGITAL Smart Photo Finder"; Filename: "{app}\KhushiDigitalPhotoFinder.exe"
Name: "{commondesktop}\KHUSHI DIGITAL Smart Photo Finder"; Filename: "{app}\KhushiDigitalPhotoFinder.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\KhushiDigitalPhotoFinder.exe"; Description: "Launch KHUSHI DIGITAL"; Flags: postinstall nowait skipifsilent
