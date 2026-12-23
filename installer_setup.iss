; Script Inno Setup para gerar o instalador único (MyPDF_Studio_Setup.exe)
; Funciona em qualquer computador Windows 10/11 (não exige Python instalado na máquina de destino)

[Setup]
AppId={{8F4B9A2E-5C1D-4E8A-9B3C-7D2E6F1A0C5B}
AppName=MyPDF Studio
AppVersion=1.0.0
AppPublisher=MyPDF Studio
DefaultDirName={localappdata}\Programs\MyPDFStudio
DefaultGroupName=MyPDF Studio
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=c:\Users\marco\projetos\Mypdf
OutputBaseFilename=Instalador_MyPDF_Studio_Setup
SetupIconFile=c:\Users\marco\projetos\Mypdf\assets\logo.ico
UninstallDisplayIcon={app}\MyPDFStudio.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
CloseApplicationsFilter=MyPDFStudio.exe

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "assocpdf"; Description: "Associar arquivos .PDF ao MyPDF Studio e adicionar opções no botão direito do Windows Explorer"; GroupDescription: "Integração com o Windows:"

[Files]
Source: "c:\Users\marco\projetos\Mypdf\dist\MyPDFStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "c:\Users\marco\projetos\Mypdf\assets\*"; DestDir: "{app}\assets"; Excludes: "MyPDFThumbnailHandler.dll"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "c:\Users\marco\projetos\Mypdf\assets\MyPDFThumbnailHandler.dll"; DestDir: "{app}\assets"; Flags: onlyifdoesntexist
Source: "c:\Users\marco\projetos\Mypdf\samples\*"; DestDir: "{app}\samples"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\MyPDF Studio"; Filename: "{app}\MyPDFStudio.exe"; IconFilename: "{app}\assets\logo.ico"
Name: "{autodesktop}\MyPDF Studio"; Filename: "{app}\MyPDFStudio.exe"; IconFilename: "{app}\assets\logo.ico"; Tasks: desktopicon

[Registry]
; ProgID MyPDFStudio.Document
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document"; ValueType: string; ValueName: ""; ValueData: "Documento PDF (MyPDF Studio)"; Flags: uninsdeletekey; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document"; ValueType: string; ValueName: "FriendlyTypeName"; ValueData: "Documento PDF (MyPDF Studio)"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\assets\logo.ico"",0"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\Application"; ValueType: string; ValueName: "ApplicationName"; ValueData: "MyPDF Studio"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\Application"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Leitor, Editor, OCR e Conversor Completo de PDF para Windows"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\Application"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: """{app}\assets\logo.ico"",0"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\shell\open"; ValueType: string; ValueName: ""; ValueData: "Abrir no MyPDF Studio"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\shell\open"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\assets\logo.ico"""; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\MyPDFStudio.exe"" ""%1"""; Tasks: assocpdf

; Applications\MyPDFStudio.exe (nome e ícone corretos no menu 'Abrir com' do Windows)
Root: HKCU; Subkey: "Software\Classes\Applications\MyPDFStudio.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "MyPDF Studio"; Flags: uninsdeletekey; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\Applications\MyPDFStudio.exe\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\assets\logo.ico"",0"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\Applications\MyPDFStudio.exe\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\MyPDFStudio.exe"" ""%1"""; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\Applications\MyPDFStudio.exe\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""; Tasks: assocpdf

; Extensão .pdf e Aplicativos Padrão do Windows 10/11
Root: HKCU; Subkey: "Software\Classes\.pdf"; ValueType: string; ValueName: ""; ValueData: "MyPDFStudio.Document"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "MyPDFStudio.Document"; ValueData: ""; Tasks: assocpdf
Root: HKCU; Subkey: "Software\MyPDFStudio\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "MyPDF Studio"; Flags: uninsdeletekey; Tasks: assocpdf
Root: HKCU; Subkey: "Software\MyPDFStudio\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Leitor, Editor, OCR e Conversor Completo de PDF"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\MyPDFStudio\Capabilities\FileAssociations"; ValueType: string; ValueName: ".pdf"; ValueData: "MyPDFStudio.Document"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "MyPDFStudio"; ValueData: "Software\MyPDFStudio\Capabilities"; Tasks: assocpdf

; Menu de Contexto do Botão Direito em .PDF
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\MyPDFStudio_Open"; ValueType: string; ValueName: ""; ValueData: "Abrir com MyPDF Studio"; Flags: uninsdeletekey; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\MyPDFStudio_Open"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\assets\logo.ico"""; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\MyPDFStudio_Open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\MyPDFStudio.exe"" ""%1"""; Tasks: assocpdf

Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\MyPDFStudio_ToWord"; ValueType: string; ValueName: ""; ValueData: "Converter para Word (.docx) com MyPDF Studio"; Flags: uninsdeletekey; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\MyPDFStudio_ToWord"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\assets\logo.ico"""; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\MyPDFStudio_ToWord\command"; ValueType: string; ValueName: ""; ValueData: """{app}\MyPDFStudio.exe"" --to-word ""%1"""; Tasks: assocpdf

; Menu de Contexto do Botão Direito em .DOCX
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\MyPDFStudio_ToPDF"; ValueType: string; ValueName: ""; ValueData: "Converter para PDF com MyPDF Studio"; Flags: uninsdeletekey; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\MyPDFStudio_ToPDF"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\assets\logo.ico"""; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\MyPDFStudio_ToPDF\command"; ValueType: string; ValueName: ""; ValueData: """{app}\MyPDFStudio.exe"" --to-pdf ""%1"""; Tasks: assocpdf

; Habilita Painel de Pré-Visualização (Alt+P) e Miniaturas da 1ª Página (MyPDFThumbnailHandler.dll) no Windows Explorer
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"; ValueType: dword; ValueName: "ShowPreviewHandlers"; ValueData: "1"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"; ValueType: dword; ValueName: "IconsOnly"; ValueData: "0"; Tasks: assocpdf

Root: HKCU; Subkey: "Software\Classes\.pdf\ShellEx\{{8895b1c6-b41f-4c1c-a562-0d564250836f}"; ValueType: string; ValueName: ""; ValueData: "{{3A84F9C2-6164-485C-A7D9-4B27F8AC009E}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\ShellEx\{{8895b1c6-b41f-4c1c-a562-0d564250836f}"; ValueType: string; ValueName: ""; ValueData: "{{3A84F9C2-6164-485C-A7D9-4B27F8AC009E}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\ShellEx\{{8895b1c6-b41f-4c1c-a562-0d564250836f}"; ValueType: string; ValueName: ""; ValueData: "{{3A84F9C2-6164-485C-A7D9-4B27F8AC009E}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MSEdgePDF\ShellEx\{{8895b1c6-b41f-4c1c-a562-0d564250836f}"; ValueType: string; ValueName: ""; ValueData: "{{3A84F9C2-6164-485C-A7D9-4B27F8AC009E}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\ChromeHTML\ShellEx\{{8895b1c6-b41f-4c1c-a562-0d564250836f}"; ValueType: string; ValueName: ""; ValueData: "{{3A84F9C2-6164-485C-A7D9-4B27F8AC009E}"; Tasks: assocpdf

Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"; ValueType: string; ValueName: ""; ValueData: "MyPDF Studio Thumbnail Provider"; Flags: uninsdeletekey; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"; ValueType: string; ValueName: "AppID"; ValueData: "{{AB8902B4-09CA-4bb6-B78D-A8F59079A8D5}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}\InprocServer32"; ValueType: string; ValueName: ""; ValueData: "mscoree.dll"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}\InprocServer32"; ValueType: string; ValueName: "ThreadingModel"; ValueData: "Both"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}\InprocServer32"; ValueType: string; ValueName: "Class"; ValueData: "MyPDFShellExt.PdfThumbnailProvider"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}\InprocServer32"; ValueType: string; ValueName: "Assembly"; ValueData: "MyPDFThumbnailHandler, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}\InprocServer32"; ValueType: string; ValueName: "RuntimeVersion"; ValueData: "v4.0.30319"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\CLSID\{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}\InprocServer32"; ValueType: string; ValueName: "CodeBase"; ValueData: "file:///{app}/assets/MyPDFThumbnailHandler.dll"; Tasks: assocpdf

Root: HKCU; Subkey: "Software\Classes\.pdf\ShellEx\{{E357FCCD-A995-4576-B01F-234630154E96}"; ValueType: string; ValueName: ""; ValueData: "{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MyPDFStudio.Document\ShellEx\{{E357FCCD-A995-4576-B01F-234630154E96}"; ValueType: string; ValueName: ""; ValueData: "{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\ShellEx\{{E357FCCD-A995-4576-B01F-234630154E96}"; ValueType: string; ValueName: ""; ValueData: "{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\MSEdgePDF\ShellEx\{{E357FCCD-A995-4576-B01F-234630154E96}"; ValueType: string; ValueName: ""; ValueData: "{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"; Tasks: assocpdf
Root: HKCU; Subkey: "Software\Classes\ChromeHTML\ShellEx\{{E357FCCD-A995-4576-B01F-234630154E96}"; ValueType: string; ValueName: ""; ValueData: "{{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"; Tasks: assocpdf

[Run]
Filename: "{app}\MyPDFStudio.exe"; Description: "Iniciar o MyPDF Studio agora"; Flags: nowait postinstall skipifsilent
