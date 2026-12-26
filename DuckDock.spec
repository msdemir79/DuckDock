# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['duckdock.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/duckdock.ico', 'assets')],
    hiddenimports=['winrt.windows.media.control', 'winrt.windows.storage.streams', 'winrt.windows.foundation', 'winrt.windows.foundation.collections', 'pyaudiowpatch', 'winrt.windows.applicationmodel', 'winrt.windows.ui.notifications', 'winrt.windows.ui.notifications.management'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'unittest', 'numpy'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='DuckDock',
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
    icon='assets/duckdock.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='DuckDock',
)
