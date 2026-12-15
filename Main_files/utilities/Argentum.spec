# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_all, collect_submodules, collect_data_files

# Anchor all paths to the project root (PythonProject/) instead of SPECPATH (Main_files/utilities/)
ROOT = os.path.abspath(os.path.join(SPECPATH, '..', '..'))
MAIN_SCRIPT = os.path.join(ROOT, 'Main_files', 'main_gui2.py')
AESTHETICS_DIR = os.path.join(ROOT, 'Aesthetics')
ICON_ICO = os.path.join(AESTHETICS_DIR, 'Argentum_app_icon.ico')
ICON_JPEG = os.path.join(AESTHETICS_DIR, 'Argentum_app_icon.jpeg')

datas_bokeh, binaries_bokeh, hiddenimports_bokeh = collect_all('bokeh')
datas_hv, binaries_hv, hiddenimports_hv = collect_all('holoviews')
datas_panel, binaries_panel, hiddenimports_panel = collect_all('panel')

hiddenimports_scipy = (
    collect_submodules('scipy.stats')
    + collect_submodules('scipy.special')
    + collect_submodules('scipy.integrate')
    + collect_submodules('scipy.optimize')
    + ['scipy._lib.messagestream']
)
datas_scipy = collect_data_files('scipy')

custom_datas = [
    (p, 'Aesthetics') for p in (ICON_JPEG, ICON_ICO) if os.path.exists(p)
]

a = Analysis(
    [MAIN_SCRIPT],
    pathex=[ROOT],
    binaries=binaries_bokeh + binaries_hv + binaries_panel,
    datas=datas_bokeh + datas_hv + datas_panel + datas_scipy + custom_datas,
    hiddenimports=(
        hiddenimports_bokeh
        + hiddenimports_hv
        + hiddenimports_panel
        + hiddenimports_scipy
    ),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'example_dictionary',
        'future_value_comp',
        'fv_pv_comp',
        'guiTest',
        'testing1',
        'jupyter',
        'notebook',
        'ipython',
    ],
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
    name='Argentum',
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
    icon=[ICON_ICO] if os.path.exists(ICON_ICO) else None,
)