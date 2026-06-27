# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for ABC-PhotoEdit — single-file build with the app icon.
#
# Build natively on each OS (PyInstaller does not cross-compile):
#   Windows:  pyinstaller --noconfirm ABC-PhotoEdit.spec   -> dist\ABC-PhotoEdit.exe
#   macOS:    pyinstaller --noconfirm ABC-PhotoEdit.spec   -> dist/ABC-PhotoEdit (+ .app)
#
# On Windows, build.bat wraps this (deps + icon pack + clean build).
# macOS distribution outside the App Store needs code signing + notarization.

import sys
from PyInstaller.utils.hooks import collect_all

# Bundle the icon pack so the in-app window icon resolves at runtime.
datas = [('abcphotoedit/assets', 'abcphotoedit/assets')]
binaries = []
hiddenimports = ['PIL.ImageCms']

# rawpy ships the compiled libraw; pull in its binaries/data.
_d, _b, _h = collect_all('rawpy')
datas += _d
binaries += _b
hiddenimports += _h

win_icon = 'abcphotoedit/assets/icon.ico'
mac_icon = 'abcphotoedit/assets/icon.icns'
app_icon = win_icon if sys.platform.startswith('win') else mac_icon

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'PySide6.QtWebEngineCore'],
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
    name='ABC-PhotoEdit',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,            # windowed GUI app (no console window)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[app_icon],
)

# macOS: wrap the one-file exe in a .app bundle so it gets the icon + identity.
if sys.platform == 'darwin':
    app = BUNDLE(
        exe,
        name='ABC-PhotoEdit.app',
        icon=mac_icon,
        bundle_identifier='com.abc.photoedit',
    )
