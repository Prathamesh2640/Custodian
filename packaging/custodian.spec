# PyInstaller recipe: a folder build (fast start, fewer antivirus false alarms than one-file) with the parts
# of Qt that Custodian never loads left out. The installer compresses the folder.
import os
import re

from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                 VarFileInfo, VarStruct, VSVersionInfo)

ROOT = os.path.dirname(SPECPATH)
SRC = os.path.join(ROOT, "src")
VERSION = re.search(r'^VERSION = "([\d.]+)"', open(os.path.join(SRC, "main.py"), encoding="utf-8").read(), re.M)[1]
NUMBERS = tuple(int(n) for n in (VERSION + ".0").split("."))

version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=NUMBERS, prodvers=NUMBERS),
    kids=[StringFileInfo([StringTable("040904B0", [StringStruct(k, v) for k, v in (
        ("CompanyName", "Prathamesh Sharma"), ("FileDescription", "Custodian - drive cleaner for Windows"),
        ("FileVersion", VERSION), ("InternalName", "Custodian"), ("OriginalFilename", "Custodian.exe"),
        ("LegalCopyright", "Copyright (c) 2026 Prathamesh Sharma"), ("ProductName", "Custodian"),
        ("ProductVersion", VERSION))])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])])])

# Software OpenGL, networking, QML/Quick, PDF, translations and unused plugins. `--selftest` guards this list.
UNUSED = re.compile(
    r"opengl32sw|d3dcompiler|Qt6(Network|Pdf|Qml|Quick|OpenGL|VirtualKeyboard)|QtNetwork|[\\/]translations[\\/]|"
    r"plugins[\\/](platforminputcontexts|generic|networkinformation|tls)|"
    r"plugins[\\/]platforms[\\/](qdirect2d|qminimal|qoffscreen)|"
    r"plugins[\\/]imageformats[\\/](?!qico|qsvg)", re.I)

a = Analysis(
    [os.path.join(SRC, "main.py")],
    pathex=[SRC],
    datas=[(os.path.join(SRC, name), ".") for name in ("icon.ico", "check.svg", "partial.svg")],
    excludes=["tkinter", "unittest", "pydoc", "sqlite3", "multiprocessing", "asyncio", "email", "html", "http",
              "xml", "ssl", "_ssl", "_hashlib", "socket", "_socket", "bz2", "lzma", "_decimal", "PySide6.QtNetwork"],
)
a.binaries = [entry for entry in a.binaries if not UNUSED.search(entry[0])]
a.datas = [entry for entry in a.datas if not UNUSED.search(entry[0])]

exe = EXE(PYZ(a.pure), a.scripts, [], exclude_binaries=True, name="Custodian", console=False, upx=False,
          icon=os.path.join(SRC, "icon.ico"), version=version_info)
COLLECT(exe, a.binaries, a.datas, name="Custodian", upx=False)
