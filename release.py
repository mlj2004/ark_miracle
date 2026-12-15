"""Build a source-only archive from an explicit allowlist, without Git metadata."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
FILES = (
    ".gitignore",
    ".gitattributes",
    ".github/workflows/check.yml",
    "README.md",
    "LICENSE",
    "LICENSES/GPL-3.0-only.txt",
    "LICENSES/LGPL-3.0-only.txt",
    "build_windows.py",
    "THIRD_PARTY.md",
    "requirements.txt",
    "start.cmd",
    "install.cmd",
    "app.py",
    "reader.py",
    "live.py",
    "frontend.py",
    "check.py",
    "release.py",
    "catalog_build.py",
    "catalog.json",
    "six.json",
    "ocr_aliases.json",
    "glyphs/jian.json",
    "docs/preview.png",
)

if __name__ == "__main__":
    dest = ROOT / "outputs" / "ark_miracle-source.zip"
    dest.parent.mkdir(exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    with ZipFile(tmp, "w", ZIP_DEFLATED) as archive:
        for name in FILES:
            src = ROOT / name
            if not src.is_file() or not src.resolve().is_relative_to(ROOT):
                raise ValueError(name)
            archive.write(src, "ark_miracle/" + name)
    tmp.replace(dest)
    print(f"{dest} ({len(FILES)} files)")
