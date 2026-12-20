; Instalador de Couchpad (Inno Setup 6)
;   iscc /DAppVersion=0.1.0 packaging\couchpad.iss
; Toma dist\Couchpad\ (PyInstaller) y genera dist\Couchpad-Setup-<versión>.exe

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{7178988A-EAEE-4B65-90E7-7EAF1D8799C1}
AppName=Couchpad
AppVersion={#AppVersion}
AppPublisher=Couchpad contributors
AppPublisherURL=https://github.com/Jssaan/couchpad
AppSupportURL=https://github.com/Jssaan/couchpad/issues
DefaultDirName={autopf}\Couchpad
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dist
OutputBaseFilename=Couchpad-Setup-{#AppVersion}
SetupIconFile=build\couchpad.ico
UninstallDisplayIcon={app}\Couchpad.exe
UninstallDisplayName=Couchpad
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=no
LicenseFile=..\LICENSE

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
es.Autostart=Iniciar Couchpad con Windows (recomendado: queda esperando al celular, casi sin consumo)
en.Autostart=Start Couchpad with Windows (recommended: waits for your phone, almost no resources)
es.OpenNow=Abrir Couchpad y vincular el celular
en.OpenNow=Open Couchpad and pair your phone
es.Firewall=Permitiendo conexiones desde la red local...
en.Firewall=Allowing connections from your local network...

[Tasks]
Name: "autostart"; Description: "{cm:Autostart}"

[Files]
Source: "..\dist\Couchpad\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Couchpad"; Filename: "{app}\Couchpad.exe"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; \
  ValueName: "Couchpad"; ValueData: """{app}\Couchpad.exe"" --background"; \
  Flags: uninsdeletevalue; Tasks: autostart

[Run]
; Firewall: solo redes privadas y solo este programa. "Panel PC" era el
; nombre de versiones anteriores a Couchpad: se quita si existe.
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Panel PC"""; \
  Flags: runhidden; StatusMsg: "{cm:Firewall}"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Couchpad"""; \
  Flags: runhidden; StatusMsg: "{cm:Firewall}"
Filename: "{sys}\netsh.exe"; \
  Parameters: "advfirewall firewall add rule name=""Couchpad"" dir=in action=allow program=""{app}\Couchpad.exe"" enable=yes profile=private protocol=TCP"; \
  Flags: runhidden; StatusMsg: "{cm:Firewall}"
; Al terminar: con inicio automático arranca el portero mostrando el QR;
; si no, abre Couchpad directamente.
Filename: "{app}\Couchpad.exe"; Parameters: "--background --welcome"; Description: "{cm:OpenNow}"; \
  Flags: postinstall nowait runasoriginaluser; Tasks: autostart
Filename: "{app}\Couchpad.exe"; Description: "{cm:OpenNow}"; \
  Flags: postinstall nowait runasoriginaluser; Tasks: not autostart

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /T /IM Couchpad.exe"; Flags: runhidden; RunOnceId: "KillCouchpad"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Couchpad"""; Flags: runhidden; RunOnceId: "DelFirewall"
