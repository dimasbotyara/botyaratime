# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller one-file build; keep runtime packages and bundled fonts together."""
from pathlib import Path

from PyInstaller.utils.hooks import collect_all


ROOT = Path(SPECPATH).resolve()

binaries = []
datas = []
hiddenimports = []
for package in ("pygame", "PIL"):
    package_datas, package_binaries, package_hiddenimports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports

datas += [
    (str(ROOT / "assets" / "fonts" / "DejaVuSans.ttf"), "assets/fonts"),
    (str(ROOT / "assets" / "fonts" / "DejaVuSans-Bold.ttf"), "assets/fonts"),
    (str(ROOT / "assets" / "fonts" / "NotoColorEmoji.ttf"), "assets/fonts"),
    (str(ROOT / "assets" / "fonts" / "LICENSE-DejaVu.txt"), "assets/fonts"),
    (str(ROOT / "assets" / "fonts" / "LICENSE-NotoColorEmoji.txt"), "assets/fonts"),
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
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
    a.binaries,
    a.datas,
    [],
    name="botyaratime",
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
