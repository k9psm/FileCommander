# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['Z:\\Vibe Coding\\File Commander\\file_commander.py'],
    pathex=[],
    binaries=[],
    datas=[('README.md', '.'), ('REQUIREMENTS.md', '.')],
    hiddenimports=['PIL', 'PIL.Image', 'PIL.ImageOps', 'psutil', 'tkinter', 'tkinter.ttk', 'tkinter.filedialog', 'tkinter.messagebox', 'tkinter.scrolledtext', 'concurrent.futures', 'multiprocessing', 'ctypes', 'ctypes.wintypes', 'msvcrt', 'fnmatch', 'difflib', 're', 'json', 'threading', 'datetime', 'pathlib', 'logging', 'argparse', 'queue'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='FileCommander',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
