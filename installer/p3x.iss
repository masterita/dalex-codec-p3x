; P3X Installer — minimale con scorciatoie, associazioni e menu contestuali localizzati
#define MyAppName "P3X (Dalex Codec)"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Dany"
#define MyAppExeName "p3x.exe"

[Setup]
AppId={{A2C865E9-8F16-4F6E-9E22-0B8F8E3D1A0A}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={pf}\P3X
DefaultGroupName=P3X
OutputBaseFilename=P3X-Installer-{#MyAppVersion}
; ▼ AGGIUNTA: output locale alla cartella Output accanto allo .iss
OutputDir={#SourcePath}\Output
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
DisableProgramGroupPage=yes
ChangesAssociations=yes
PrivilegesRequired=admin

; ===== Lingue supportate =====
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

; ===== Testi localizzati per i menu (usati con {cm:...}) =====
[CustomMessages]
en.P3X_Compress=P3X: Compress
en.P3X_Decompress=P3X: Decompress
it.P3X_Compress=P3X: Comprimi
it.P3X_Decompress=P3X: Decomprimi
de.P3X_Compress=P3X: Komprimieren
de.P3X_Decompress=P3X: Dekomprimieren
fr.P3X_Compress=P3X : Compresser
fr.P3X_Decompress=P3X : Décompresser
es.P3X_Compress=P3X: Comprimir
es.P3X_Decompress=P3X: Descomprimir

[Files]
; ▼ PICCOLO RITOCCO: se compili da un’altra cartella, SourcePath garantisce il file
Source: "{#SourcePath}\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\P3X"; Filename: "{app}\{#MyAppExeName}"
Name: "{commondesktop}\P3X"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Crea l'icona sul desktop"; GroupDescription: "Icone:"; Flags: unchecked

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Avvia P3X al termine"; Flags: nowait postinstall skipifsilent

; --- Associazioni file e menu contestuali ---
[Registry]
; =======================
; ASSOCIAZIONE .p3x → classe "P3X.p3xfile"
; (HKCR + specchio in HKCU\Software\Classes per affidabilità per-utente)
; =======================

; HKCR (vista combinata macchina/utente)
Root: HKCR; Subkey: ".p3x"; ValueType: string; ValueData: "P3X.p3xfile"; Flags: uninsdeletevalue
Root: HKCR; Subkey: ".p3x"; ValueType: string; ValueName: "PerceivedType"; ValueData: "text"; Flags: uninsdeletevalue
Root: HKCR; Subkey: ".p3x"; ValueType: string; ValueName: "Content Type";  ValueData: "text/plain"; Flags: uninsdeletevalue

; HKCU mirror
Root: HKCU; Subkey: "Software\Classes\.p3x"; ValueType: string; ValueData: "P3X.p3xfile"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\.p3x"; ValueType: string; ValueName: "PerceivedType"; ValueData: "text"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\.p3x"; ValueType: string; ValueName: "Content Type";  ValueData: "text/plain"; Flags: uninsdeletevalue

; =======================
; DEFINIZIONE CLASSE P3X.p3xfile (icona + doppio click = apri/decomprimi)
; =======================

; HKCR
Root: HKCR; Subkey: "P3X.p3xfile"; ValueType: string; ValueData: "P3X Pack"
Root: HKCR; Subkey: "P3X.p3xfile\DefaultIcon"; ValueType: string; ValueData: "{app}\{#MyAppExeName},0"
Root: HKCR; Subkey: "P3X.p3xfile\shell\open\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""
Root: HKCR; Subkey: "P3X.p3xfile"; Flags: uninsdeletekey

; HKCU mirror
Root: HKCU; Subkey: "Software\Classes\P3X.p3xfile"; ValueType: string; ValueData: "P3X Pack"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\P3X.p3xfile\DefaultIcon"; ValueType: string; ValueData: "{app}\{#MyAppExeName},0"
Root: HKCU; Subkey: "Software\Classes\P3X.p3xfile\shell\open\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""

; =======================
; MENU CONTESTUALE SU .txt → "P3X: Comprimi"
; =======================

; HKCR
Root: HKCR; Subkey: "txtfile\shell\P3X_Compress"; ValueType: string; ValueName: "MUIVerb"; ValueData: "{cm:P3X_Compress}"
Root: HKCR; Subkey: "txtfile\shell\P3X_Compress"; ValueType: string; ValueName: "Icon";    ValueData: "{app}\{#MyAppExeName},0"
Root: HKCR; Subkey: "txtfile\shell\P3X_Compress\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""
Root: HKCR; Subkey: "txtfile\shell\P3X_Compress"; Flags: uninsdeletekey

; HKCU mirror
Root: HKCU; Subkey: "Software\Classes\txtfile\shell\P3X_Compress"; ValueType: string; ValueName: "MUIVerb"; ValueData: "{cm:P3X_Compress}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\txtfile\shell\P3X_Compress"; ValueType: string; ValueName: "Icon";    ValueData: "{app}\{#MyAppExeName},0"
Root: HKCU; Subkey: "Software\Classes\txtfile\shell\P3X_Compress\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""

; =======================
; MENU CONTESTUALE SU .p3x → "P3X: Decomprimi"
; =======================

; HKCR
Root: HKCR; Subkey: "P3X.p3xfile\shell\P3X_Decompress"; ValueType: string; ValueName: "MUIVerb"; ValueData: "{cm:P3X_Decompress}"
Root: HKCR; Subkey: "P3X.p3xfile\shell\P3X_Decompress"; ValueType: string; ValueName: "Icon";    ValueData: "{app}\{#MyAppExeName},0"
Root: HKCR; Subkey: "P3X.p3xfile\shell\P3X_Decompress\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""
Root: HKCR; Subkey: "P3X.p3xfile\shell\P3X_Decompress"; Flags: uninsdeletekey

; HKCU mirror
Root: HKCU; Subkey: "Software\Classes\P3X.p3xfile\shell\P3X_Decompress"; ValueType: string; ValueName: "MUIVerb"; ValueData: "{cm:P3X_Decompress}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\P3X.p3xfile\shell\P3X_Decompress"; ValueType: string; ValueName: "Icon";    ValueData: "{app}\{#MyAppExeName},0"
Root: HKCU; Subkey: "Software\Classes\P3X.p3xfile\shell\P3X_Decompress\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""

; SystemFileAssociations (aggiunta per rendere visibile subito "Decomprimi")
Root: HKCR; Subkey: "SystemFileAssociations\.p3x\shell\P3X_Decompress"; ValueType: string; ValueName: "MUIVerb"; ValueData: "{cm:P3X_Decompress}"; Flags: uninsdeletekey
Root: HKCR; Subkey: "SystemFileAssociations\.p3x\shell\P3X_Decompress"; ValueType: string; ValueName: "Icon";    ValueData: "{app}\{#MyAppExeName},0"
Root: HKCR; Subkey: "SystemFileAssociations\.p3x\shell\P3X_Decompress\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""
