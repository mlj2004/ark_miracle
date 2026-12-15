"""Build a portable x64 folder in a new output directory. Run in a clean venv."""

import sys
import shutil
from datetime import datetime
from importlib.util import find_spec
from pathlib import Path

from release import ROOT, FILES


def copy_notices(folder):
    from importlib.metadata import distribution

    dest = folder / "LICENSES"
    shutil.copytree(ROOT / "LICENSES", dest, dirs_exist_ok=True)
    for name in ("numpy", "Pillow", "PyQt5", "PyQt5-Qt5", "PyQt5-sip", "maafw",
                 "onnxruntime", "strenum", "flatbuffers", "packaging", "pyinstaller"):
        dist = distribution(name)
        for src in dist.files or []:
            if not src.name.lower().startswith(("license", "copying", "thirdpartynotices", "notice")):
                continue
            original = Path(dist.locate_file(src))
            if original.is_file():
                shutil.copy2(original, dest / f"{name}-{src.name}")
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.is_file():
        shutil.copy2(python_license, dest / "Python-LICENSE.txt")


def package(name):
    return Path(find_spec(name).origin).parent


if __name__ == "__main__":
    if sys.platform != "win32" or sys.prefix == sys.base_prefix:
        raise SystemExit("Use a Windows virtual environment with PyInstaller installed.")
    out = ROOT / "outputs" / datetime.now().strftime("win-%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=False)
    model = package("rapidocr_onnxruntime") / "models/ch_PP-OCRv4_rec_infer.onnx"
    qt = package("PyQt5") / "Qt5"
    args = [
        "--onedir",
        "--windowed",
        "--noupx",
        "--name",
        "ArkMiracle",
        "--distpath",
        str(out),
        "--workpath",
        str(out / "build"),
        "--specpath",
        str(out),
        "--log-level",
        "WARN",
        "--exclude-module",
        "cv2",
        "--exclude-module",
        "rapidocr_onnxruntime",
        "--exclude-module",
        "MaaAgentBinary",
        "--exclude-module",
        "tkinter",
        "--add-data",
        f"{model};models",
    ]
    for name in ("catalog.json", "ocr_aliases.json", "glyphs/jian.json"):
        args.extend(["--add-data", f"{ROOT/name};{Path(name).parent}"])
    for plugin in ("qwindows", "qoffscreen"):
        args.extend(
            ["--add-binary", f"{qt}/plugins/platforms/{plugin}.dll;PyQt5/Qt5/plugins/platforms"]
        )
    from PyInstaller.__main__ import run
    from PyInstaller.utils.hooks.qt import pyqt5_library_info as info

    # Qt5 can substitute '?' for non-ASCII characters in its wheel prefix.
    if not Path(info.location["PluginsPath"]).is_dir():
        prefix = info.location["PrefixPath"]
        for key, path in info.location.items():
            if path.startswith(prefix):
                info.location[key] = str(qt) + path[len(prefix) :]
        info.qt_lib_dir = qt / "bin"
    run(args + [str(ROOT / "app.py")])
    folder = out / "ArkMiracle"
    # An older bundled VC runtime can crash ONNX Runtime and MaaFramework.
    # Use the supported system-wide Microsoft VC++ x64 redistributable.
    for dll in (folder / "_internal").rglob("*.dll"):
        if dll.name.lower().startswith(("msvcp140", "vcruntime140")):
            dll.unlink()
    dest = folder / "_internal" / "maa" / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    for dll in (package("maa") / "bin").glob("*.dll"):
        shutil.copy2(dll, dest / dll.name)
    for name in FILES:
        target = folder / "source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    for name in ("LICENSE", "THIRD_PARTY.md"):
        shutil.copy2(ROOT / name, folder / name)
    copy_notices(folder)
    print(folder, flush=True)
