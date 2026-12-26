"""Чертежи печатного корпуса: сечения берутся прямо из модели.

    uv run --with cadquery --with trimesh --with manifold3d --with networkx --with scipy \\
        crypto-vinbank/hardware/3d/drawings.py

Результат: hardware/svg/04-case-section.svg и hardware/svg/05-case-parts.svg.
"""

import sys
from math import atan2, degrees
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import case as c  # noqa: E402
from check import electronics, mesh  # noqa: E402

INK, MUTE, LINE = "#16191c", "#56616b", "#9aa5ae"
HEAD = "'Inter Tight', Inter, 'Segoe UI', Roboto, Arial, sans-serif"
SANS = "Inter, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', Consolas, 'DejaVu Sans Mono', monospace"
FILL = {
    "1-base-ring": "#8d9aa6", "2-lower-ring": "#e3b562", "3-upper-ring": "#f0cf8e",
    "4-rim": "#a5ecc9", "5-port-disc": "#cdbdf0", "6-panel": "#4a525a",
    "a-cup": "#b9c6d2", "b-spine": "#a5cbf5",
}


def num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",").replace("-", "−")


class Sheet:
    def __init__(self, w, h, title, sub):
        self.w, self.h, self.title, self.items = w, h, title, []
        self.add(f'<rect width="{w}" height="{h}" rx="18" fill="#eef1f4"/>')
        self.text(40, 54, title, 28, 600, INK, font=HEAD)
        self.text(40, 84, sub, 16)

    def add(self, s):
        self.items.append(s)

    def text(self, x, y, s, size=13.5, weight=400, fill=MUTE, anchor="start", font=SANS, rot=0):
        turn = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" '
                 f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{turn}>{s}</text>')

    def card(self, x, y, w, h, title, sub=""):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#ffffff" '
                 'stroke="#d5dbe0" stroke-width="1.4"/>')
        self.text(x + 20, y + 32, title, 17, 700, INK, font=HEAD)
        if sub:
            self.text(x + 20, y + 52, sub)

    def line(self, x0, y0, x1, y1, color=LINE, w=1.0, dash="", arrows=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        a = ' marker-start="url(#a)" marker-end="url(#a)"' if arrows else ""
        self.add(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
                 f'stroke="{color}" stroke-width="{w}"{d}{a}/>')

    def badge(self, x, y, s, r=12):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{INK}"/>')
        self.text(x, y + 4.6, s, 13, 700, "#ffffff", "middle")

    def hdim(self, x0, x1, y, label, from_y=None):
        """Горизонтальный размер; короткий подписывается справа от стрелок."""
        if from_y is not None:
            for x in (x0, x1):
                self.line(x, from_y, x, y + (5 if y > from_y else -5), w=0.8)
        self.line(x0, y, x1, y, INK, 1.1, arrows=True)
        if abs(x1 - x0) > 9 * len(label) + 4:
            self.text((x0 + x1) / 2, y - 5, label, 13, 600, INK, "middle", MONO)
        else:
            self.text(max(x0, x1) + 7, y + 4.5, label, 13, 600, INK, font=MONO)

    def vdim(self, y0, y1, x, label, from_x=None):
        if from_x is not None:
            for y in (y0, y1):
                self.line(from_x, y, x + (5 if x > from_x else -5), y, w=0.8)
        self.line(x, y0, x, y1, INK, 1.1, arrows=True)
        self.text(x - 6, (y0 + y1) / 2, label, 13, 600, INK, "middle", MONO, -90)

    def shape(self, loops, tr, fill, stroke=INK, w=1.1, clip=""):
        d = "".join("M" + " L".join("%.1f,%.1f" % tr(p) for p in loop) + "Z" for loop in loops)
        c_ = f' clip-path="url(#{clip})"' if clip else ""
        self.add(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" '
                 f'stroke-width="{w}" stroke-linejoin="round"{c_}/>')

    def save(self, name):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" role="img" aria-label="{self.title}">\n'
                f"<title>{self.title}</title>\n"
                '<defs><marker id="a" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="7" '
                f'markerHeight="7" orient="auto-start-reverse"><path d="M0,1.5 L10,5 L0,8.5 z" fill="{INK}"/>'
                "</marker></defs>\n")
        path = Path(__file__).resolve().parents[1] / "svg" / name
        path.write_text(head + "\n".join(self.items) + "\n</svg>\n", encoding="utf-8")
        print(path)


def cut(m, axis, at):
    """Контуры сечения плоскостью: axis — нормаль, at — положение."""
    i = "xyz".index(axis)
    origin, normal = [0, 0, 0], [0, 0, 0]
    origin[i], normal[i] = at, 1
    path = m.section(plane_origin=origin, plane_normal=normal)
    keep = [k for k in range(3) if k != i]
    return [] if path is None else [[(p[keep[0]], p[keep[1]]) for p in loop] for loop in path.discrete]


def section_sheet(body, parts):
    s = Sheet(1300, 1010, "Печатный корпус: разрез и стык",
              "6 деталей корпуса и 2 детали основания. Сечения взяты из 3D-модели, размеры в миллиметрах")

    # Разрез через ось, окно слева — как на схеме 2
    s.card(40, 110, 620, 870, "Разрез через ось", "окно слева, высоты от стола")
    k, cx, y0 = 4.55, 298, 925
    tr = lambda p: (cx - p[0] * k, y0 - p[1] * k)
    s.line(110, y0, 474, y0, dash="6 4", w=1.4)
    dk = c.DEVKIT_X
    grey = {"power-pcb": "#1d6b47", "lid-pcb": "#1d6b47", "contact-pcb": "#1d6b47", "pins": "#d4a63a",
            "lcd": "#1c5fa8", "lcd-glass": "#0c1016", "lcd-plug": "#f3eee0", "buttons": "#dee2e6",
            "trend": "#22282d", "trend-leds": "#ffd43b", "usb": "#adb5bd"}
    for n in c.PARTS:
        s.shape(cut(body[n], "y", 0.01), tr, FILL[n])
    for n, col in grey.items():
        s.shape(cut(parts[n], "y", 0.01), tr, col, w=0.7)
    x, y = tr((dk + 12.7, c.Z_DEVKIT + 62.9))
    s.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{25.4 * k:.1f}" height="{62.9 * k:.1f}" rx="3" '
          f'fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="6 4"/>')
    s.text(x + 12.7 * k, y + 31 * k, "ESP32-S3", 12, 600, INK, "middle")
    s.text(x + 12.7 * k, y + 31 * k + 17, "25,4 × 62,9", 11, 400, MUTE, "middle")
    x, y = tr((c.BATTERY_X[1], c.BATTERY_Z[1]))
    s.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{30.5 * k:.1f}" height="{42 * k:.1f}" rx="3" '
          'fill="none" stroke="#1864ab" stroke-width="1.2" stroke-dasharray="6 4"/>')
    s.text(x + 15.2 * k, y + 22 * k, "аккумулятор", 12, 400, "#1864ab", "middle")

    marks = [(0, "0", "стол", 0), (c.Z_RINGS, num(c.Z_RINGS), "кольца, порт ВНИЗ", -8),
             (c.Z_POWER + 1.6, num(c.Z_POWER + 1.6), "плата питания", 0),
             (c.Z_BASE, num(c.Z_BASE), "стык 1 / 2", 0), (c.Z_WIN0, num(c.Z_WIN0), "низ окна", 0),
             (c.Z_MID, num(c.Z_MID), "стык 2 / 3", 0), (c.Z_WIN1, num(c.Z_WIN1), "верх окна", 0),
             (c.Z_SPINE_TOP, num(c.Z_SPINE_TOP), "верх хребта", 0), (c.Z_TOP, num(c.Z_TOP), "стык 3 / 4", 0),
             (c.Z_LID_PCB, num(c.Z_LID_PCB), "плата крышки", 0), (c.Z_RIM, num(c.Z_RIM), "верх ободка", 6),
             (c.Z_PINS, num(c.Z_PINS), "пины, порт ВВЕРХ", -4)]
    for z, label, note, dy in marks:
        y = y0 - z * k
        s.line(cx + 34.5 * k, y, 472, y + dy)
        s.text(480, y + dy + 4.5, label, 13.5, 700, INK, font=MONO)
        s.text(530, y + dy + 4.5, note, 12)
    for z, tag, at in ((13, "1", 32), (27, "2", 27.5), (130, "3", 30.5), (147, "4", 32), (156.6, "5", 20),
                       (66, "6", 23.5)):
        y = y0 - z * k
        s.line(cx - at * k, y, 100, y, INK, 1.2)
        s.add(f'<circle cx="{cx - at * k:.1f}" cy="{y:.1f}" r="3" fill="{INK}"/>')
        s.badge(88, y, tag)
    s.badge(*tr((-22, 11)), "A")
    s.badge(*tr((-19, 124)), "B")
    s.hdim(cx - 33 * k, cx + 33 * k, 958, "Ø66", from_y=y0 - 9 * k)

    # Поворот байонета: сечение по кулачкам
    s.card(680, 110, 580, 420, "Байонет, вид сверху", "сечение по кулачкам стыка 1 / 2")
    k, cx, cy = 4.6, 860, 345
    z = c.Z_BASE - c.LUG_DZ
    tr = lambda p: (cx + p[1] * k, cy + p[0] * k)  # окно внизу листа
    s.shape(cut(body["1-base-ring"], "z", z), tr, FILL["1-base-ring"])
    s.shape(cut(body["2-lower-ring"], "z", z), tr, FILL["2-lower-ring"])
    for a in c.LUGS:
        x, y = c.polar(25, a)
        s.text(cx + y * k, cy + x * k + 5, f"{a}°", 13, 600, INK, "middle", MONO)
    s.text(cx, cy + 4, "окно ↓", 13, 400, MUTE, "middle")
    y = 215
    for title, *note in (
        ("Вставить с поворотом", f"и довернуть на {num(c.TWIST)}° по часовой"),
        ("Кулачки несимметричны", "0°, 100°, 180° и 260°:", "неправильно не собрать"),
        ("На стыке 2 / 3", "три кулачка: спереди окно"),
        ("Бугорок в конце паза", "даёт щелчок и держит"),
    ):
        s.text(1035, y, title, 14, 700, INK)
        for j, t in enumerate(note, 1):
            s.text(1035, y + 18 * j, t, 13)
        y += 18 * len(note) + 32

    # Стык крупно
    s.card(680, 550, 580, 430, "Стык крупно", "сечение через кулачок сзади, стык 1 / 2")
    k, ox, oy = 28.0, 760, 945
    r0, z0 = 26.6, 11.6
    tr = lambda p: (ox + (-p[0] - r0) * k, oy - (p[1] - z0) * k)
    s.add('<clipPath id="j"><rect x="745" y="615" width="205" height="345"/></clipPath>')
    for n in ("1-base-ring", "2-lower-ring", "a-cup"):
        s.shape(cut(body[n], "y", 0.01), tr, FILL[n], w=1.4, clip="j")
    X = lambda r: ox + (r - r0) * k
    Y = lambda z: oy - (z - z0) * k
    s.vdim(Y(c.Z_BASE), Y(c.Z_BASE - c.SKIRT_H), 722, num(c.SKIRT_H), from_x=X(c.SKIRT_RI))
    s.hdim(X(c.RI), X(c.R), Y(22.45), num(c.WALL))
    for z, r, title, note in (
        (21.1, 31.2, f"Конус 45°, зазор {num(c.FIT)}", "центрует и печатается без поддержек"),
        (18.4, 32.3, f"Наружная стенка {num(c.R - c.SKIRT_RO - c.LUG_OUT - c.LUG_FIT - 0.05)}", "самое тонкое место стыка"),
        (16.8, 31.0, f"Кулачок {num(c.LUG_OUT)}, ширина {num(c.LUG_W)}°", f"в пазу с зазором {num(c.LUG_FIT)}"),
        (13.98, 29.3, "Юбка прижимает чашу", "клей и винты здесь не нужны"),
        (12.4, 31.0, "Донное кольцо", "конус дна Ø52 → Ø66")):
        dy = {21.1: -6, 18.4: -8, 16.8: 14, 13.98: 10, 12.4: 24}[z]
        s.add(f'<circle cx="{X(r):.1f}" cy="{Y(z):.1f}" r="3.5" fill="{INK}"/>')
        s.add(f'<path d="M{X(r):.1f},{Y(z):.1f} L962,{Y(z) + dy:.1f} L974,{Y(z) + dy:.1f}" fill="none" '
              f'stroke="{INK}" stroke-width="1.2"/>')
        s.text(980, Y(z) + dy - 1, title, 14, 700, INK)
        s.text(980, Y(z) + dy + 17, note, 13)
    s.save("04-case-section.svg")


def parts_sheet(body):
    s = Sheet(1300, 1490, "Печатный корпус: размеры деталей",
              "Сечения из 3D-модели, размеры в миллиметрах. Масштаб одинаковый")
    k, cw = 3.3, 290
    zj = c.LUG_DZ

    def place(i, title, sub, turn):
        x, y, ch = 40 + (i % 4) * (cw + 20), (110, 820)[i // 4], (690, 640)[i // 4]
        s.card(x, y, cw, ch, title, sub)
        s.text(x + 20, y + ch - 20, turn, 13, 600, "#0b7285")
        return x + 158, y

    def ring(i, name, title, sub, turn, z0, z1, zcut, plan_note, joint):
        cx, y = place(i, title, sub, turn)
        base = y + 92 + (z1 - z0) * k + 10
        s.shape(cut(body[name], "y", 0.01), lambda p: (cx - p[0] * k, base - (p[1] - z0) * k), FILL[name])
        s.vdim(base, base - (z1 - z0) * k, cx - 33 * k - 16, num(z1 - z0), from_x=cx - 33 * k + 4)
        py = max(base + 62 + 33 * k, y + 330) if joint else base + 62 + 33 * k
        s.shape(cut(body[name], "z", zcut), lambda p: (cx + p[1] * k, py + p[0] * k), FILL[name])
        s.text(cx, py + 33 * k + 20, plan_note, 12.5, 400, MUTE, "middle")
        return cx, base, py

    cx, b, py = ring(0, "1-base-ring", "1. Донное кольцо", "конус дна и раструб", "Печать: как стоит, Ø52 на столе",
                     0, 22, 22 - zj, "сечение по пазам, Z = 16,8", False)
    s.hdim(cx - 26 * k, cx + 26 * k, b + 24, "Ø52", from_y=b)
    s.hdim(cx - 23.4 * k, cx + 23.4 * k, b + 46, "Ø46,8", from_y=b)
    s.hdim(cx - c.RI * k, cx + c.RI * k, py, "Ø61")

    cx, b, py = ring(1, "2-lower-ring", "2. Нижнее кольцо", "нижняя половина окна", "Печать: юбкой вниз, кайма 4 мм",
                     14, 81, 50, "сечение по окну, Z = 50", True)
    s.vdim(b - 8 * k, b, cx + 33 * k + 15, "8", from_x=cx + 30 * k)
    s.hdim(cx - 30.3 * k, cx + 30.3 * k, b + 24, "Ø60,6", from_y=b)
    s.hdim(cx - 20.15 * k, cx + 20.15 * k, py + 25 * k - 9, "40,3")
    s.hdim(cx - 17.8 * k, cx + 17.8 * k, py + 12 * k, "35,6", from_y=py + 20 * k)

    cx, b, py = ring(2, "3-upper-ring", "3. Верхнее кольцо", "верхняя половина окна", "Печать: вверх ногами, кайма 4 мм",
                     73, 140, 110, "сечение по окну, Z = 110", True)
    s.vdim(b - 8 * k, b, cx + 33 * k + 15, "8", from_x=cx + 30 * k)
    s.hdim(cx - 30.3 * k, cx + 30.3 * k, b + 24, "Ø60,6", from_y=b)
    s.hdim(cx - c.RI * k, cx + c.RI * k, py, "Ø61")

    cx, b, py = ring(3, "4-rim", "4. Ободок", "полупрозрачный PETG", "Печать: вверх ногами",
                     132, 156, 153, "сечение по стойкам, Z = 153", False)
    s.hdim(cx - 30.3 * k, cx + 30.3 * k, b + 24, "Ø60,6", from_y=b)
    s.hdim(cx - 26.2 * k, cx + 26.2 * k, py, "3 × М2,5 на Ø52,4")
    s.text(cx, b - 24 * k - 8, "отверстие Ø46,5", 12.5, 400, MUTE, "middle")

    # 5. Диск порта
    cx, y = place(4, "5. Диск порта", "выступ и отверстия под пины", "Печать: плоской стороной вниз")
    b = y + 122
    s.shape(cut(body["5-port-disc"], "y", 0.01), lambda p: (cx - p[0] * k, b - (p[1] - 151.6) * k), FILL["5-port-disc"])
    s.vdim(b, b - 6.4 * k, cx - 33 * k - 16, "6,4", from_x=cx - 25 * k)
    s.hdim(cx - 23 * k, cx + 23 * k, b + 24, "Ø46", from_y=b)
    s.hdim(cx - 27.8 * k, cx + 27.8 * k, b + 46, "Ø55,6", from_y=b)
    py = b + 80 + 30 * k
    s.shape(cut(body["5-port-disc"], "z", 153.2), lambda p: (cx + p[1] * k, py + p[0] * k), FILL["5-port-disc"])
    for (r, a), n in zip(c.PINS, ("DATA", "+5V", "GND")):
        px, pyy = c.polar(r, a)
        s.text(cx + pyy * k + 9, py + px * k + 4, n, 12, 700, INK)
    for i, t in enumerate(("пины Ø2,6 на радиусах 0, 8 и 15", "4 выреза для светодиодов 6 мм",
                           "3 выреза под стойки ободка", "широкий вырез под язычок")):
        s.text(cx, py + 30 * k + 16 + i * 19, t, 12.5, 400, MUTE, "middle")

    # A. Чаша
    cx, y = place(6, "A. Чаша", "внутреннее основание", "Печать: как стоит")
    b = y + 92 + 15 * k + 10
    s.shape(cut(body["a-cup"], "y", 0.01), lambda p: (cx - p[0] * k, b - (p[1] - 3) * k), FILL["a-cup"])
    s.vdim(b, b - 15 * k, cx - 33 * k - 16, "15", from_x=cx - 20 * k)
    s.hdim(cx - 18.25 * k, cx + 18.25 * k, b + 24, "Ø36,5", from_y=b)
    s.hdim(cx - 30.2 * k, cx + 30.2 * k, b + 46, "Ø60,4", from_y=b - 8 * k)
    py = b + 72 + 30 * k
    s.shape(cut(body["a-cup"], "z", 11.5), lambda p: (cx + p[1] * k, py + p[0] * k), FILL["a-cup"])
    s.hdim(cx - 12.62 * k, cx + 12.62 * k, py - 18 * k + 40, "25,2", from_y=py - 18 * k)
    s.vdim(py - 18.02 * k, py + 18.02 * k, cx + 24.2 * k, "36", from_x=cx + 13 * k)
    for i, t in enumerate(("4 стойки под М2,5, высота 3,5", "2 гнезда под шипы 7 × 3 и 6 × 3",
                           "плата питания Ø54 с вырезами")):
        s.text(cx, py + 30 * k + 20 + i * 19, t, 12.5, 400, MUTE, "middle")

    # 6. Панель: вид спереди
    cx, y = place(5, "6. Лицевая панель", "вид спереди, толщина 3", "Печать: лицом вниз")
    top = y + 92
    Z = lambda z: top + (123.35 - z) * k
    s.shape(cut(body["6-panel"], "x", 24.95), lambda p: (cx + p[0] * k, Z(p[1])), "#e9ecef")
    s.shape(cut(body["6-panel"], "x", 22.7), lambda p: (cx + p[0] * k, Z(p[1])), "none", LINE, 0.9)
    s.hdim(cx - 20 * k, cx + 20 * k, Z(28.6) + 26, "40", from_y=Z(31))
    s.vdim(Z(30.7), Z(122.6), cx - 33 * k - 16, "91,9", from_x=cx - 20 * k)
    for z, t in ((c.LCD_Z, "экран"), (c.BUTTONS_Z, "кнопки"), (c.TREND_Z, "тренд"), (c.USB_Z, "USB-C")):
        s.line(cx + 20.5 * k, Z(z), cx + 23 * k, Z(z), INK)
        s.text(cx + 24 * k, Z(z) - 1, num(z - 30.7), 12.5, 700, INK, font=MONO)
        s.text(cx + 24 * k, Z(z) + 13, t, 11.5)
    for i, t in enumerate(("окно 31 × 41,2, стекло 34,6 × 48,3", "кнопки 6 × 6 × 7, шаг 10,16",
                           "лента 34,8 × 12; USB-C 9,4 × 3,7", "справа — высота оси от низа панели")):
        s.text(cx, Z(28.6) + 52 + i * 19, t, 12.5, 400, MUTE, "middle")

    # B. Хребет: вид со стороны DevKit
    cx, y = place(7, "B. Хребет", "вид со стороны ESP32", "Печать: этой стороной вниз")
    top = y + 96
    Z = lambda z: top + (c.Z_SPINE_TOP - z) * k
    tr = lambda p: (cx - p[0] * k, Z(p[1]))
    s.shape(cut(body["b-spine"], "y", 1.0), tr, FILL["b-spine"])
    s.vdim(Z(8.2), Z(131.8), cx - 33 * k - 16, "123,6", from_x=cx - 15 * k)
    s.hdim(cx - 13 * k, cx + 27.3 * k, Z(131.8) - 8, "40,3")
    s.hdim(cx - 23 * k, cx + 26.5 * k, Z(8.2) + 22, "49,5", from_y=Z(19))
    s.hdim(cx - 6.43 * k, cx + 16.43 * k, Z(121.5), "22,86")
    s.text(cx + 9.25 * k, Z(44), "аккум.", 12, 400, "#1864ab", "middle")
    for i, t in enumerate(("аккумулятор до 30 × 41 × 9", "щели подходят рядам 22,86 и 25,4")):
        s.text(cx, Z(8.2) + 52 + i * 19, t, 12.5, 400, MUTE, "middle")
    s.save("05-case-parts.svg")


def main():
    body = {n: mesh(f()) for n, f in c.PARTS.items()}
    parts = {n: mesh(p) for n, p in electronics().items()}
    section_sheet(body, parts)
    parts_sheet(body)


if __name__ == "__main__":
    main()
