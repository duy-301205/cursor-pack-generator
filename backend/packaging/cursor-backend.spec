# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = []
hiddenimports += collect_submodules('backend')
hiddenimports += collect_submodules('engine')
hiddenimports += collect_submodules('animation')
hiddenimports += collect_submodules('poc')
hiddenimports += collect_submodules('uvicorn')
hiddenimports += collect_submodules('fastapi')
hiddenimports += collect_submodules('pydantic')


a = Analysis(
    ['e:/cursor-pack-generator/backend/packaging/entrypoint.py'],
    pathex=['e:/cursor-pack-generator'],
    binaries=[],
    datas=[('e:/cursor-pack-generator/engine/schemas', 'engine/schemas'), ('e:/cursor-pack-generator/animation/schemas', 'animation/schemas')],
    hiddenimports=hiddenimports,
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
    [],
    exclude_binaries=True,
    name='cursor-backend',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='cursor-backend',
)
