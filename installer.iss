[Setup]
AppId={{D5A7A1E1-9C31-4F27-A1C2-1B4B7E1D0001}
AppName=KHUSHI DIGITAL Smart Photo Finder
AppVersion=4.0.0
AppPublisher=KHUSHI DIGITAL
DefaultDirName={autopf}\KHUSHI DIGITAL\Smart Photo Finder
DefaultGroupName=KHUSHI DIGITAL Smart Photo Finder
OutputDir=Output
OutputBaseFilename=KhushiDigitalSetup-v4
SetupIconFile=assets\khushi_digital_logo.ico
UninstallDisplayIcon={app}\KhushiDigitalPhotoFinder.exe
ArchitecturesInstallIn64BitMode=x64
Compression=lzma
SolidCompression=yes
PrivilegesRequired=admin
[Files]
Source: "dist\KhushiDigitalPhotoFinder\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\KHUSHI DIGITAL Smart Photo Finder"; Filename: "{app}\KhushiDigitalPhotoFinder.exe"
Name: "{commondesktop}\KHUSHI DIGITAL Smart Photo Finder"; Filename: "{app}\KhushiDigitalPhotoFinder.exe"
[Run]
Filename: "{app}\KhushiDigitalPhotoFinder.exe"; Description: "Launch KHUSHI DIGITAL"; Flags: postinstall nowait skipifsilent
