"""
MyPDF Studio - Core Engine Package
"""

import os
import sys

__version__ = "1.0.0"
__app_name__ = "MyPDF Studio"


def get_app_base_dir() -> str:
    """Retorna o diretório base do aplicativo (funciona em Python e compilado via PyInstaller)."""
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if os.path.exists(os.path.join(exe_dir, "assets")):
            return exe_dir
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass and os.path.exists(os.path.join(meipass, "assets")):
            return meipass
        return exe_dir
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
