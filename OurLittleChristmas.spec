# -*- mode: python ; coding: utf-8 -*-
# Specyfikacja budowania aplikacji (PyInstaller). Na macOS powstaje „Our Little Christmas.app”.
import sys
from pathlib import Path

ROOT = Path(SPECPATH)
APP_TITLE = "Our Little Christmas"

datas = []
startup = ROOT / "kopia_startowa.zip"          # opcjonalna kopia wczytywana przy 1. uruchomieniu
if startup.exists():
    datas.append((str(startup), "."))

a = Analysis(
    [str(ROOT / "run.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=["PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets"],
    excludes=["tkinter", "pytest", "tests", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
              "PySide6.QtQuick", "PySide6.QtQml", "PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtPdf"],
    noarchive=False,
)
pyz = PYZ(a.pure)
icon_file = ROOT / "assets" / "icons" / "icon.icns"
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="OurLittleChristmas",
    console=False,
    argv_emulation=False,
    icon=str(icon_file) if icon_file.exists() and sys.platform == "darwin" else None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="OurLittleChristmas")

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=APP_TITLE + ".app",
        icon=str(icon_file) if icon_file.exists() else None,
        bundle_identifier="pl.ourlittlechristmas.app",
        version="1.0.0",
        info_plist={
            "CFBundleName": APP_TITLE,
            "CFBundleDisplayName": APP_TITLE,
            "CFBundleShortVersionString": "1.0.0",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
            "NSPrincipalClass": "NSApplication",
        },
    )
