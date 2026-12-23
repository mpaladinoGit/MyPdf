# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files

datas = [('c:/Users/marco/projetos/Mypdf/assets', 'assets'), ('c:/Users/marco/projetos/Mypdf/samples', 'samples')]
datas += collect_data_files('rapidocr_onnxruntime')


a = Analysis(
    ['c:/Users/marco/projetos/Mypdf/main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch', 'torchaudio', 'transformers', 'scipy', 'sklearn', 'matplotlib', 'tensorboard', 'playwright', 'av', 'librosa', 'numba', 'llvmlite', 'sympy', 'oci', 'fastapi', 'uvicorn', 'faster_whisper', 'TTS'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='MyPDFStudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['c:/Users/marco/projetos/Mypdf/assets/logo.ico'],
    version='c:/Users/marco/projetos/Mypdf/version_info.txt',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='MyPDFStudio',
)
