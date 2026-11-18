"""
MyPDF Studio - Integração Nativa com o Windows (Registro, Associação de .PDF, Menu de Contexto e Atalhos)
Permite:
1. Associar arquivos .pdf ao MyPDF Studio no Windows (HKCU\\Software\\Classes) sem exigir UAC
2. Registrar o MyPDF Studio em 'Aplicativos Padrão' do Windows 10/11 (RegisteredApplications)
3. Adicionar ações rápidas no menu do botão direito do Windows Explorer:
   - Em .pdf: 'Abrir com MyPDF Studio', 'Converter para Word (.docx) com MyPDF Studio'
   - Em .docx/.xlsx/.pptx: 'Converter para PDF com MyPDF Studio'
4. Criar atalhos (.lnk) na Área de Trabalho e no Menu Iniciar com o ícone oficial .ico
"""

from __future__ import annotations
import os
import sys
import ctypes
import subprocess
import winreg
from typing import Tuple


PROG_ID = "MyPDFStudio.Document"
APP_NAME = "MyPDF Studio"
THUMB_CLSID = "{B4E8A1D2-7C3F-4E9A-8B5D-2F1C9E0A4B7D}"
PREVIEW_CLSID = "{3A84F9C2-6164-485C-A7D9-4B27F8AC009E}"
SHELLEX_PREVIEW_GUID = "{8895b1c6-b41f-4c1c-a562-0d564250836f}"
SHELLEX_THUMB_GUID = "{E357FCCD-A995-4576-B01F-234630154E96}"


def get_app_executable_and_icon() -> Tuple[str, str]:
    """
    Retorna (comando_base_executavel, caminho_do_icone_ico).
    Se estiver rodando empacotado (.exe), usa sys.executable.
    Se estiver rodando via Python, usa pythonw.exe + main.py.
    """
    from core import get_app_base_dir

    base_dir = get_app_base_dir()
    ico_path = os.path.join(base_dir, "assets", "logo.ico")

    if getattr(sys, "frozen", False):
        exe_path = os.path.abspath(sys.executable)
        if not os.path.exists(ico_path):
            ico_path = exe_path
        return f'"{exe_path}"', ico_path

    # Usa o executável GUI assinado digitalmente (pythonw.exe) + main.py instalado ou local
    installed_main = os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "Programs",
        "MyPDFStudio",
        "main.py",
    )
    installed_ico = os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "Programs",
        "MyPDFStudio",
        "assets",
        "logo.ico",
    )
    python_exe = sys.executable
    pythonw = os.path.join(os.path.dirname(python_exe), "pythonw.exe")
    runner = pythonw if os.path.exists(pythonw) else python_exe

    if os.path.exists(installed_main):
        return f'"{runner}" "{os.path.abspath(installed_main)}"', (
            installed_ico if os.path.exists(installed_ico) else ico_path
        )

    main_script = os.path.join(base_dir, "main.py")
    return f'"{runner}" "{main_script}"', ico_path


def _set_reg_value(root, subkey: str, name: str, value, reg_type=winreg.REG_SZ):
    key = winreg.CreateKeyEx(root, subkey, 0, winreg.KEY_WRITE)
    winreg.SetValueEx(key, name, 0, reg_type, value)
    winreg.CloseKey(key)


def notify_windows_shell_refresh():
    """Notifica o Windows Explorer (SHCNE_ASSOCCHANGED) para atualizar ícones e associações na hora."""
    try:
        SHCNE_ASSOCCHANGED = 0x08000000
        SHCNF_IDLIST = 0x0000
        ctypes.windll.shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None)
    except Exception:
        pass


def register_pdf_association(open_windows_settings: bool = False) -> Tuple[bool, str]:
    """
    Registra o MyPDF Studio no Windows como leitor/editor de .pdf e adiciona
    as opções no menu de contexto do botão direito no Windows Explorer.
    """
    try:
        cmd_base, ico_path = get_app_executable_and_icon()
        hkcu = winreg.HKEY_CURRENT_USER

        # 1. Cria ProgID: HKCU\Software\Classes\MyPDFStudio.Document
        _set_reg_value(hkcu, f"Software\\Classes\\{PROG_ID}", "", "Documento PDF (MyPDF Studio)")
        _set_reg_value(hkcu, f"Software\\Classes\\{PROG_ID}", "FriendlyTypeName", "Documento PDF (MyPDF Studio)")
        _set_reg_value(hkcu, f"Software\\Classes\\{PROG_ID}\\DefaultIcon", "", f'"{ico_path}",0')
        _set_reg_value(
            hkcu,
            f"Software\\Classes\\{PROG_ID}\\shell\\open",
            "",
            "Abrir no MyPDF Studio",
        )
        _set_reg_value(
            hkcu,
            f"Software\\Classes\\{PROG_ID}\\shell\\open",
            "Icon",
            f'"{ico_path}"',
        )
        _set_reg_value(
            hkcu,
            f"Software\\Classes\\{PROG_ID}\\shell\\open\\command",
            "",
            f'{cmd_base} "%1"',
        )

        # 2. Associa extensão .pdf ao ProgID e adiciona em OpenWithProgids
        _set_reg_value(hkcu, "Software\\Classes\\.pdf", "", PROG_ID)
        _set_reg_value(hkcu, "Software\\Classes\\.pdf", "Content Type", "application/pdf")
        _set_reg_value(hkcu, "Software\\Classes\\.pdf\\OpenWithProgids", PROG_ID, "")

        # 3. Registra Capabilities para aparecer em 'Aplicativos Padrão' do Windows 10/11
        cap_key = "Software\\MyPDFStudio\\Capabilities"
        _set_reg_value(hkcu, cap_key, "ApplicationName", APP_NAME)
        _set_reg_value(
            hkcu,
            cap_key,
            "ApplicationDescription",
            "Leitor, Editor, OCR e Conversor Completo de PDF para Windows",
        )
        _set_reg_value(hkcu, f"{cap_key}\\FileAssociations", ".pdf", PROG_ID)
        _set_reg_value(hkcu, "Software\\RegisteredApplications", "MyPDFStudio", cap_key)

        # 4. Menu de Contexto do Botão Direito em arquivos .PDF
        pdf_shell = "Software\\Classes\\SystemFileAssociations\\.pdf\\shell"
        _set_reg_value(hkcu, f"{pdf_shell}\\MyPDFStudio_Open", "", "Abrir com MyPDF Studio")
        _set_reg_value(hkcu, f"{pdf_shell}\\MyPDFStudio_Open", "Icon", f'"{ico_path}"')
        _set_reg_value(
            hkcu,
            f"{pdf_shell}\\MyPDFStudio_Open\\command",
            "",
            f'{cmd_base} "%1"',
        )

        _set_reg_value(
            hkcu,
            f"{pdf_shell}\\MyPDFStudio_ToWord",
            "",
            "Converter para Word (.docx) com MyPDF Studio",
        )
        _set_reg_value(hkcu, f"{pdf_shell}\\MyPDFStudio_ToWord", "Icon", f'"{ico_path}"')
        _set_reg_value(
            hkcu,
            f"{pdf_shell}\\MyPDFStudio_ToWord\\command",
            "",
            f'{cmd_base} --to-word "%1"',
        )

        # 5. Menu de Contexto do Botão Direito em arquivos .DOCX para converter em PDF
        docx_shell = "Software\\Classes\\SystemFileAssociations\\.docx\\shell"
        _set_reg_value(
            hkcu,
            f"{docx_shell}\\MyPDFStudio_ToPDF",
            "",
            "Converter para PDF com MyPDF Studio",
        )
        _set_reg_value(hkcu, f"{docx_shell}\\MyPDFStudio_ToPDF", "Icon", f'"{ico_path}"')
        _set_reg_value(
            hkcu,
            f"{docx_shell}\\MyPDFStudio_ToPDF\\command",
            "",
            f'{cmd_base} --to-pdf "%1"',
        )

        # 6. Habilita Pré-Visualização (Painel de Visualização Alt+P) e Miniaturas da 1ª Página no Windows Explorer
        try:
            adv_key = "Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced"
            _set_reg_value(hkcu, adv_key, "ShowPreviewHandlers", 1, winreg.REG_DWORD)
            _set_reg_value(hkcu, adv_key, "IconsOnly", 0, winreg.REG_DWORD)

            # Registra o Preview Handler nativo ({8895b1c6-b41f-4c1c-a562-0d564250836f}) em todas as classes de PDF
            for pdf_cls in (
                "Software\\Classes\\.pdf",
                f"Software\\Classes\\{PROG_ID}",
                "Software\\Classes\\SystemFileAssociations\\.pdf",
                "Software\\Classes\\MSEdgePDF",
                "Software\\Classes\\ChromeHTML",
            ):
                _set_reg_value(
                    hkcu,
                    f"{pdf_cls}\\ShellEx\\{SHELLEX_PREVIEW_GUID}",
                    "",
                    PREVIEW_CLSID,
                )

            # Registra o provedor de miniaturas 64-bit (MyPDFThumbnailHandler.dll) se presente
            dll_dir = os.path.dirname(ico_path)
            thumb_dll = os.path.join(dll_dir, "MyPDFThumbnailHandler.dll")
            if not os.path.exists(thumb_dll):
                from core import get_app_base_dir
                thumb_dll = os.path.join(get_app_base_dir(), "assets", "MyPDFThumbnailHandler.dll")

            if os.path.exists(thumb_dll):
                codebase_uri = "file:///" + os.path.abspath(thumb_dll).replace("\\", "/")
                clsid_base = f"Software\\Classes\\CLSID\\{THUMB_CLSID}"
                _set_reg_value(hkcu, clsid_base, "", "MyPDF Studio Thumbnail Provider")
                _set_reg_value(hkcu, clsid_base, "AppID", "{AB8902B4-09CA-4bb6-B78D-A8F59079A8D5}")
                inproc = f"{clsid_base}\\InprocServer32"
                _set_reg_value(hkcu, inproc, "", "mscoree.dll")
                _set_reg_value(hkcu, inproc, "ThreadingModel", "Both")
                _set_reg_value(hkcu, inproc, "Class", "MyPDFShellExt.PdfThumbnailProvider")
                _set_reg_value(
                    hkcu,
                    inproc,
                    "Assembly",
                    "MyPDFThumbnailHandler, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null",
                )
                _set_reg_value(hkcu, inproc, "RuntimeVersion", "v4.0.30319")
                _set_reg_value(hkcu, inproc, "CodeBase", codebase_uri)

                for pdf_cls in (
                    "Software\\Classes\\.pdf",
                    f"Software\\Classes\\{PROG_ID}",
                    "Software\\Classes\\SystemFileAssociations\\.pdf",
                    "Software\\Classes\\MSEdgePDF",
                    "Software\\Classes\\ChromeHTML",
                ):
                    _set_reg_value(
                        hkcu,
                        f"{pdf_cls}\\ShellEx\\{SHELLEX_THUMB_GUID}",
                        "",
                        THUMB_CLSID,
                    )
        except Exception:
            pass

        notify_windows_shell_refresh()

        if open_windows_settings:
            try:
                os.startfile("ms-settings:defaultapps")
            except Exception:
                pass

        return (
            True,
            "Associação de arquivos .PDF e menu de contexto do Windows configurados com sucesso!",
        )
    except Exception as e:
        return False, f"Erro ao registrar associação no Windows: {e}"


def is_pdf_registered() -> bool:
    """Verifica se o ProgID do MyPDF Studio já está registrado no Windows."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            f"Software\\Classes\\{PROG_ID}\\shell\\open\\command",
            0,
            winreg.KEY_READ,
        )
        winreg.CloseKey(key)
        return True
    except Exception:
        return False


def create_windows_shortcuts(target_exe_or_script: str, icon_path: str, work_dir: str) -> Tuple[bool, str]:
    """Cria atalhos (.lnk) na Área de Trabalho e no Menu Iniciar do usuário."""
    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        shell = win32com.client.Dispatch("WScript.Shell")

        desktop_dir = shell.SpecialFolders("Desktop")
        start_menu_dir = shell.SpecialFolders("Programs")

        for folder in (desktop_dir, start_menu_dir):
            if not folder or not os.path.exists(folder):
                continue
            lnk_path = os.path.join(folder, f"{APP_NAME}.lnk")
            shortcut = shell.CreateShortCut(lnk_path)
            if target_exe_or_script.lower().endswith(".py"):
                pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                shortcut.Targetpath = pythonw if os.path.exists(pythonw) else sys.executable
                shortcut.Arguments = f'"{target_exe_or_script}"'
            else:
                shortcut.Targetpath = target_exe_or_script
            shortcut.WorkingDirectory = work_dir
            if os.path.exists(icon_path):
                shortcut.IconLocation = f"{icon_path},0"
            shortcut.Description = "MyPDF Studio - Leitor, Editor, OCR e Conversor de PDF"
            shortcut.save()

        return True, "Atalhos criados na Área de Trabalho e no Menu Iniciar!"
    except Exception as e:
        return False, f"Não foi possível criar atalhos: {e}"
