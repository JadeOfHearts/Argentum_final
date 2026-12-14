# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas_bokeh, binaries_bokeh, hiddenimports_bokeh = collect_all('bokeh')
datas_hv, binaries_hv, hiddenimports_hv = collect_all('holoviews')
datas_panel, binaries_panel, hiddenimports_panel = collect_all('panel')

custom_datas = [
    ('Argentum_app_icon.jpeg', '.'),
    ('Argentum_app_icon.ico', '.')
]

a = Analysis(
    ['main_gui2.py'],
    pathex=[],
    binaries=binaries_bokeh + binaries_hv + binaries_panel,
    datas=datas_bokeh + datas_hv + datas_panel + custom_datas,
    hiddenimports=hiddenimports_bokeh + hiddenimports_hv + hiddenimports_panel,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['example_dictionary',
    'future_value_comp',
    'fv_pv_comp',
    'guiTest',
    'testing1',
    'jupyter',
    'notebook',
    'ipython'],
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
    icon=['Argentum_app_icon.ico'],
)
