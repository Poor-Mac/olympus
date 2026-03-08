# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Calcio Storico Fiorentino."""

import platform

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('calico/assets/*.png', 'assets'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        '_tkinter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CalciStorico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CalciStorico',
)

# macOS .app bundle
if platform.system() == 'Darwin':
    app = BUNDLE(
        coll,
        name='CalciStorico.app',
        icon=None,
        bundle_identifier='com.calico.calciostorico',
        info_plist={
            'CFBundleName': 'Calcio Storico',
            'CFBundleDisplayName': 'Calcio Storico Fiorentino',
            'CFBundleVersion': '1.0.0',
            'CFBundleShortVersionString': '1.0.0-beta',
            'NSHighResolutionCapable': True,
        },
    )
