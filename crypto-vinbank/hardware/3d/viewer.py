"""Интерактивный просмотр модели: собирает hardware/3d/viewer.html.

    uv run --with cadquery --with trimesh --with manifold3d crypto-vinbank/hardware/3d/viewer.py

Сетки берутся прямо из case.py, электроника — габаритные макеты из check.py.
Страница самодостаточна, кроме библиотеки three.js: она грузится с cdnjs.
"""

import json
import sys
from base64 import b64encode
from pathlib import Path

import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case as c  # noqa: E402
from check import electronics, mesh  # noqa: E402

HIDDEN = ("lcd-wires", "lcd-screws")  # служебные габариты, на картинке не нужны
CUT = ("1-base-ring", "2-lower-ring", "3-upper-ring", "4-rim", "5-port-disc", "a-cup",
       "lid-pcb", "power-pcb", "contact-pcb", "contact-rings")


def pack(m):
    """Вершины в сотых долях миллиметра и индексы, оба массива в base64."""
    assert len(m.vertices) < 65536
    vertices = (m.vertices * 100).round().astype("<i2")
    return [b64encode(a.tobytes()).decode() for a in (vertices, m.faces.astype("<u2"))]


def main():
    meshes = {n: mesh(f(), 0.06, 0.22) for n, f in c.PARTS.items()}
    meshes |= {n: mesh(p, 0.1, 0.35) for n, p in electronics().items() if n not in HIDDEN}
    half = trimesh.creation.box(bounds=[[-90, -90, -20], [90, 0, 220]])
    data = {n: pack(m) for n, m in meshes.items()}
    for n in CUT:
        data["cut:" + n] = pack(trimesh.boolean.intersection([meshes[n], half], engine="manifold"))
    page = (HERE / "viewer.tpl.html").read_text(encoding="utf-8")
    page = page.replace("/*DATA*/", json.dumps(data, separators=(",", ":")))
    (HERE / "viewer.html").write_text(page, encoding="utf-8")
    print(HERE / "viewer.html", f"{len(page) / 1024:.0f} КБ")


if __name__ == "__main__":
    main()
