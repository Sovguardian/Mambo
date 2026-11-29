"""Regenerate mambo/qml/qmldir (run after adding a QML file): python tools_qmldir.py"""
from pathlib import Path

d = Path(__file__).parent / "mambo" / "qml"
singles = {"Theme", "S", "L", "Ui", "Actions"}
lines = []
for f in sorted(d.glob("*.qml")):
    n = f.stem
    lines.append(f"{'singleton ' if n in singles else ''}{n} 1.0 {f.name}")
(d / "qmldir").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(lines)} types")
