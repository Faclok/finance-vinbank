"""Проверка корпуса: пересечения деталей, ход сборки и место под электронику.

    uv run --with cadquery --with trimesh --with manifold3d crypto-vinbank/hardware/3d/check.py

Электроника здесь — габаритные макеты, а не точные модели плат.
"""

import sys
from pathlib import Path

import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import case as c  # noqa: E402

# что стоит на панели, когда её заводят в окно; провода гибкие и не считаются
PANEL_UNIT = ("lcd", "lcd-glass", "lcd-plug", "lcd-screws", "buttons", "trend", "trend-leds", "usb")
PANEL_SHIFTS = sorted(
    ((x / 10, z / 10) for x in range(-6, 17, 2) for z in range(-3, 25, 3)),
    key=lambda s: abs(s[0]) + abs(s[1]),
)
LIMIT = 0.5  # мм³: меньше — шум сетки на касающихся гранях


def electronics():
    """Габариты покупных деталей на своих местах."""
    dk, zd = c.DEVKIT_X, c.Z_DEVKIT
    t = c.SPINE_T / 2
    rows = c.cq.Workplane()
    for s in (-11.43, 11.43):
        x = dk + s
        rows = rows.add(
            c.box(x - 1.27, x + 1.27, t, t + 2.5, zd + 7.96 - 0.8, zd + 61.3 + 0.8).union(
                c.box(x - 0.32, x + 0.32, -4.9, t, zd + 7.7, zd + 61.6)
            )
        )
    y = t + 2.5
    devkit = (
        c.box(dk - 12.7, dk + 12.7, y, y + 1.6, zd, zd + 62.9)
        .union(c.box(dk - 9, dk + 9, y + 1.6, y + 4.8, zd + 41, zd + 60.5))
        .union(c.box(dk - 9, dk - 1.5, y + 1.6, y + 4.8, zd - 1, zd + 6.5))
        .union(c.box(dk + 1.5, dk + 9, y + 1.6, y + 4.8, zd - 1, zd + 6.5))
    )
    xb = c.X_BACK
    lz, bz, tz, uz = c.LCD_Z, c.BUTTONS_Z, c.TREND_Z, c.USB_Z
    buttons = c.box(xb - 3.7, xb - 2.1, -19, 19, bz - 3.8, bz + 3.8).intersect(
        c.box(0, 40, -17.6, 17.6, 0, 200)
    )
    for yb in (-c.BUTTON_PITCH, 0, c.BUTTON_PITCH):
        buttons = buttons.union(c.box(xb - 2.1, xb + 1.4, yb - 3, yb + 3, bz - 3, bz + 3))
        buttons = buttons.union(c.cyl_x(1.75, xb + 1.4, xb + 4.9, yb, bz))
    xl = c.X_LCD_PCB
    lcd = c.box(xl - c.LCD_PCB_T, xl, -c.LCD_PCB_HW, c.LCD_PCB_HW, lz + c.LCD_PCB[0], lz + c.LCD_PCB[1])
    for yl in (-15, 15):
        for dz in c.LCD_HOLES:
            lcd = lcd.cut(c.cyl_x(1.1, xl - 5, xl + 5, yl, lz + dz))
    lcd_glass = c.box(xl, xl + c.LCD_GLASS_T, -c.LCD_GLASS_HW, c.LCD_GLASS_HW,
                      lz + c.LCD_GLASS[0], lz + c.LCD_GLASS[1])
    # разъём PH2.0 и вставленная в него вилка с изгибом проводов
    back = xl - c.LCD_PCB_T
    lcd_plug = c.box(back - 5.6, back, -9.95, 9.95, lz + c.LCD_PLUG[0], lz + c.LCD_PLUG[1])
    lcd_wires = c.box(back - 5.6, back - 0.6, -9, 9, lz + c.LCD_PLUG[1], lz + c.LCD_PLUG[1] + 6)
    # головки винтов М2 сзади платы
    screws = c.cq.Workplane()
    for yl in (-15, 15):
        for dz in c.LCD_HOLES:
            screws = screws.add(c.cyl_x(1.9, back - 1.6, back, yl, lz + dz))
    sl, sw = c.TREND_STRIP
    trend = c.box(xb + 1.0, xb + 1.4, -sl / 2, sl / 2, tz - sw / 2, tz + sw / 2)
    trend_leds = c.cq.Workplane()
    for i in range(c.TREND_N):
        yl = (i - (c.TREND_N - 1) / 2) * c.TREND_PITCH
        trend_leds = trend_leds.add(c.box(xb + 1.4, xb + 3, yl - 2.5, yl + 2.5, tz - 2.5, tz + 2.5))
    shelf = uz - 1.65 - 1.6
    lid = c.cyl(c.R_LID_PCB, c.Z_LID_PCB, c.Z_LID_PCB + 1.6)
    for a in c.POSTS:
        lid = lid.cut(c.box(c.R_POST - 1.4, 31, -1.4, 1.4, 140, 160).rotate((0, 0, 0), (0, 0, 1), a))
    lid = lid.cut(c.box(-31, -25.4, -5.8, 5.8, 140, 160))
    leds = c.cq.Workplane()
    for a in c.LEDS:
        x, yl = c.polar(c.R_LED, a)
        leds = leds.add(c.box(x - 1, x + 1, yl - 1, yl + 1, 151.6, 152.5))
    pins = c.cyl(1.0, 151.6, c.Z_PINS)
    for r, a in c.PINS[1:]:
        pins = pins.union(c.cyl(1.0, 151.6, c.Z_PINS, *c.polar(r, a)))
    power = c.cyl(27, c.Z_POWER, c.Z_POWER + 1.6).cut(c.cyl(5, 0, 50))
    power = power.cut(c.box(-31, -15.7, -4.4, 4.4, 0, 50)).cut(c.box(12.9, 24.1, -4.4, 4.4, 0, 50))
    z = c.Z_POWER + 1.6
    parts = c.box(-12, 6, -19, -11, z, z + 4).union(c.box(-6, 6, -8, -3, z, z + 5))
    z = c.Z_RINGS
    copper = c.cyl(3, z, z + 0.05)
    for r0, r1 in ((6, 10), (12.5, 17)):
        copper = copper.union(c.cyl(r1, z, z + 0.05).cut(c.cyl(r0, 0, 9)))
    return {
        "devkit": devkit,
        "header": rows,
        "battery": c.box(-24.25, 5.75, -t - 8.2, -t - 0.1, c.BATTERY_Z[0] + 1, c.BATTERY_Z[0] + 41),
        "lcd": lcd,
        "lcd-glass": lcd_glass,
        "lcd-plug": lcd_plug,
        "lcd-wires": lcd_wires,
        "lcd-screws": screws,
        "buttons": buttons,
        "trend": trend,
        "trend-leds": trend_leds,
        "usb": c.box(xb - 11, xb - 1, -9, 9, shelf, shelf + 1.6).union(
            c.box(xb - 4.5, xb + 2.9, -4.47, 4.47, uz - 1.63, uz + 1.63).edges("|X").fillet(1.2)
        ),
        "lid-pcb": lid,
        "lid-leds": leds,
        "pins": pins,
        "power-pcb": power,
        "power-parts": parts,
        "contact-pcb": c.cyl(18, z + 0.05, z + 1.6),
        "contact-rings": copper,
    }


def mesh(part, tolerance=0.03, angle=0.2):
    if part.solids().size() > 1 or part.size() > 1:
        part = part.combine()
    verts, faces = part.val().tessellate(tolerance, angle)
    return trimesh.Trimesh([v.toTuple() for v in verts], faces, process=True)


def overlap(a, b):
    both = trimesh.boolean.intersection([a, b], engine="manifold")
    return 0.0 if both.is_empty else abs(both.volume)


def turned(m, angle=0.0, dz=0.0):
    m = m.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(c.radians(angle), (0, 0, 1)))
    m.apply_translation((0, 0, dz))
    return m


def main():
    body = {n: mesh(f()) for n, f in c.PARTS.items()}
    parts = {n: mesh(p) for n, p in electronics().items()}
    bad = 0

    def report(title, volume, limit=LIMIT):
        nonlocal bad
        if volume > limit:
            bad += 1
            print(f"  ПЛОХО  {title}: {volume:.1f} мм³")

    for n, m in body.items():
        assert m.is_watertight, n

    print("1. Собранная банка: детали не пересекаются")
    names = list(body)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            report(f"{a} × {b}", overlap(body[a], body[b]))

    print("2. Электроника помещается")
    everything = {**body, **parts}
    names = list(everything)
    for i, a in enumerate(names):
        for b in names[max(i + 1, len(body)):]:
            report(f"{a} × {b}", overlap(everything[a], everything[b]))

    print("3. Сборка: опустить с поворотом +18°, довернуть до щелчка")
    inside = ["a-cup", "b-spine", "devkit", "header", "battery", "power-pcb", "power-parts"]
    steps = (
        ("2-lower-ring", ["1-base-ring", *inside]),
        ("3-upper-ring", ["1-base-ring", "2-lower-ring", *inside]),
        ("4-rim", ["2-lower-ring", "3-upper-ring", "6-panel", *inside]),
    )
    for name, fixed in steps:
        moving = body[name]
        for dz in (0, 2, 4, 6, 8, 12, 20, 35, 50, 70, 90, 110):
            for other in fixed:
                v = overlap(turned(moving, c.TWIST, dz), everything[other])
                report(f"{name} опускается, +{dz} мм × {other}", v)
        for angle in range(2, int(c.TWIST), 2):
            for other in fixed:
                v = overlap(turned(moving, angle), everything[other])
                # бугорок-фиксатор обязан слегка мешать: это и есть щелчок
                click = 3.0 if other[0] in "123" else LIMIT
                report(f"{name} поворот {angle}° × {other}", v, click)

    print("   Панель с экраном: завести низ язычками и прижать верх")
    unit = trimesh.util.concatenate([body["6-panel"], *(parts[n] for n in PANEL_UNIT)])
    walls = [body["2-lower-ring"], body["3-upper-ring"], body["b-spine"], parts["devkit"], parts["header"]]
    pivot = (c.X_BACK + 0.7, 0, c.Z_WIN0)
    for angle in (12, 10, 8, 6, 5, 4, 3, 2, 1, 0):
        best = None
        for dx, dz in PANEL_SHIFTS:
            m = unit.copy()
            m.apply_transform(trimesh.transformations.rotation_matrix(c.radians(angle), (0, 1, 0), pivot))
            m.apply_translation((dx, 0, dz))
            v = sum(overlap(m, w) for w in walls)
            best = v if best is None else min(best, v)
            if best <= LIMIT:
                break
        # последние градусы пружинит защёлка: небольшое сцепление и есть щелчок
        report(f"панель под углом {angle}°", best, 6.0 if 0 < angle < 4 else LIMIT)

    print("4. Байонет держит: деталь не вытянуть вверх")
    for name, under in (("2-lower-ring", "1-base-ring"), ("3-upper-ring", "2-lower-ring"),
                        ("4-rim", "3-upper-ring")):
        v = overlap(turned(body[name], 0, 1.0), body[under])
        print(f"  {name}: сцепление при подъёме на 1 мм {v:.0f} мм³")
        bad += v < 5

    print("5. Две банки в стопке")
    gap = c.Z_RIM
    for a in ("4-rim", "5-port-disc"):
        for b in ("1-base-ring", "a-cup"):
            report(f"{a} × верхняя {b}", overlap(body[a], turned(body[b], 40, gap)))
    print(f"  пин сжат на {c.Z_PINS - (gap + c.Z_RINGS):.1f} мм")

    print("Всё в порядке" if not bad else f"Проблем: {bad}")
    return bad


if __name__ == "__main__":
    sys.exit(bool(main()))
