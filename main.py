"""
MyPDF Studio - Ponto de Entrada Principal (Windows Desktop + Linha de Comando)
Suporta:
- Abertura direta de arquivos .pdf por clique duplo no Windows Explorer
- Comandos do menu de contexto do botão direito (--to-word, --to-pdf)
- Registro automático de associação de arquivos (--register-windows)
"""

from __future__ import annotations
import os
import sys
import ctypes


def _set_windows_app_id():
    """Garante que a barra de tarefas do Windows 10/11 exiba o ícone oficial do MyPDF Studio."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MyPDFStudio.Desktop.1.0")
    except Exception:
        pass


def main():
    _set_windows_app_id()

    args = sys.argv[1:]
    if "--register-windows" in args:
        from core import get_app_base_dir
        from core.win_integration import (
            register_pdf_association,
            create_windows_shortcuts,
            get_app_executable_and_icon,
        )

        register_pdf_association(open_windows_settings=False)
        base_dir = get_app_base_dir()
        _, ico_path = get_app_executable_and_icon()
        target_bin = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
        create_windows_shortcuts(target_bin, ico_path, base_dir)
        return

    from PyQt6.QtWidgets import QApplication, QMessageBox
    from PyQt6.QtGui import QIcon
    import traceback
    from datetime import datetime
    from core import get_app_base_dir
    from ui.main_window import MyPDFMainWindow
    from core.converter import DocumentConverter

    app = QApplication(sys.argv)
    app.setApplicationName("MyPDF Studio")
    app.setOrganizationName("MyPDF Studio")

    def _global_excepthook(exc_type, exc_value, exc_tb):
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            log_dir = os.path.join(
                os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
                "MyPDFStudio",
            )
            os.makedirs(log_dir, exist_ok=True)
            log_file = os.path.join(log_dir, "crash.log")
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(f"\n[{datetime.now().isoformat()}]\n{details}\n")
        except Exception:
            pass
        try:
            QMessageBox.critical(
                None,
                "MyPDF Studio — Erro Inesperado",
                f"Ocorreu um erro inesperado, mas o aplicativo tentará continuar aberto:\n\n{exc_type.__name__}: {exc_value}",
            )
        except Exception:
            pass

    sys.excepthook = _global_excepthook

    base_dir = get_app_base_dir()
    ico_path = os.path.join(base_dir, "assets", "logo.ico")
    if os.path.exists(ico_path):
        app.setWindowIcon(QIcon(ico_path))

    # Tratamento dos atalhos de conversão do Menu de Contexto do Windows Explorer
    if len(args) >= 2 and args[0] == "--to-word":
        src_pdf = os.path.abspath(args[1])
        if os.path.exists(src_pdf):
            out_docx = os.path.splitext(src_pdf)[0] + ".docx"
            try:
                DocumentConverter.pdf_to_word(src_pdf, out_docx, use_ocr_if_scanned=True)
                QMessageBox.information(
                    None,
                    "MyPDF Studio — Conversão Concluída",
                    f"PDF convertido para Word com sucesso!\n\nSalvo em:\n{out_docx}",
                )
                os.startfile(out_docx)
                return
            except Exception as e:
                QMessageBox.critical(None, "Erro na Conversão", str(e))
                return

    if len(args) >= 2 and args[0] == "--to-pdf":
        src_doc = os.path.abspath(args[1])
        if os.path.exists(src_doc):
            out_pdf = os.path.splitext(src_doc)[0] + ".pdf"
            try:
                DocumentConverter.word_to_pdf(src_doc, out_pdf)
                win = MyPDFMainWindow(initial_files=[out_pdf])
                win.show()
                sys.exit(app.exec())
            except Exception as e:
                QMessageBox.critical(None, "Erro na Conversão", str(e))
                return

    # Abertura normal ou por clique duplo em arquivo(s) .PDF
    files_to_open = [os.path.abspath(a) for a in args if not a.startswith("-") and os.path.exists(a)]
    win = MyPDFMainWindow(initial_files=files_to_open)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
