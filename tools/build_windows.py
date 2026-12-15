"""Build a portable x64 folder in a new output directory. Run in a clean venv."""

import sys
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile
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
                 "onnxruntime", "PyYAML", "strenum", "flatbuffers", "packaging", "pyinstaller"):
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


def portable_zip(folder):
    """Only accept a clean build, never include settings or test logs."""
    archive = folder.parent / "ArkMiracle-Windows-x64.zip"
    allowed = {"ArkMiracle.exe", "LICENSE", "THIRD_PARTY.md", "source", "LICENSES", "_internal"}
    with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path.relative_to(folder).parts[0] not in allowed:
                continue
            if path.name == "settings.json" or path.suffix in (".log", ".pyc"):
                raise ValueError(path)
            z.write(path, path.relative_to(folder.parent))
    return archive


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
    for name in ("data/catalog.json", "data/ocr_aliases.json", "data/glyphs/jian.json"):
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
    run(args + [str(ROOT / "src/app.py")])
    folder = out / "ArkMiracle"
    # An older bundled VC runtime can crash ONNX Runtime and MaaFramework.
    # Use the supported system-wide Microsoft VC++ x64 redistributable.
    for dll in (folder / "_internal").rglob("*.dll"):
        if dll.name.lower().startswith(("msvcp140", "vcruntime140")):
            dll.unlink()
    dest = folder / "_internal" / "maa" / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    # Ship the Win32 backend and its native imports. No mobile agents or GPU providers.
    for stem in ("MaaFramework", "MaaToolkit", "MaaUtils", "MaaControlUnit",
                 "MaaWin32ControlUnit", "fastdeploy_ppocr_maa", "opencv_world4_maa",
                 "onnxruntime_maa", "webgpu_dawn_maa"):
        dll = package("maa") / "bin" / (stem + ".dll")
        shutil.copy2(dll, dest / dll.name)
    # Raster widgets and the offscreen check only require Qt base.
    qt_dir = folder / "_internal/PyQt5/Qt5"
    for dll in qt_dir.rglob("*.dll"):
        if dll.name.lower() not in {"qt5core.dll", "qt5gui.dll", "qt5widgets.dll",
                                    "qwindows.dll", "qoffscreen.dll", "qwindowsvistastyle.dll"}:
            dll.unlink()
    for name in FILES:
        target = folder / "source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    for name in ("LICENSE", "THIRD_PARTY.md"):
        shutil.copy2(ROOT / name, folder / name)
    copy_notices(folder)
    subprocess.run([folder / "ArkMiracle.exe", "--self-test"], cwd=folder, check=True, timeout=60)
    print(portable_zip(folder), flush=True)
