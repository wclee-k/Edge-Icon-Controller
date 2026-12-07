"""Carry installed dependency license texts into the redistributable folder."""
import importlib.metadata
import json
import shutil
from pathlib import Path

destination = Path("dist/EdgeIconController/licenses")
versions = {}
for name in ("PySide6-Essentials", "shiboken6", "pyinstaller"):
    distribution = importlib.metadata.distribution(name)
    versions[name] = distribution.version
    for file in distribution.files or []:
        parts = file.parts
        if "licenses" in parts and parts[0].endswith(".dist-info"):
            index = parts.index("licenses")
            target = destination / name / Path(*parts[index + 1:])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(distribution.locate_file(file), target)
destination.mkdir(parents=True, exist_ok=True)
(destination / "BUILD-DEPENDENCIES.json").write_text(json.dumps(versions, indent=2), encoding="utf-8")
(destination / "QT-SOURCE.txt").write_text(
    "Qt for Python / PySide6 Essentials and Shiboken6 are dynamically linked.\n"
    "The libraries in _internal may be replaced with compatible builds.\n"
    f"Bundled PySide6/Shiboken version: {versions['PySide6-Essentials']}\n"
    "Corresponding open-source code and build instructions:\n"
    "https://code.qt.io/cgit/pyside/pyside-setup.git/\n"
    "https://download.qt.io/official_releases/QtForPython/\n"
    "Qt framework source:\nhttps://download.qt.io/official_releases/qt/\n"
    "https://doc.qt.io/qtforpython-6/building_from_source/index.html\n",
    encoding="utf-8",
)
