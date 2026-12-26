"""Печатный корпус банки crypto-vinbank: 6 деталей корпуса и 2 детали внутреннего основания.

Запуск из корня репозитория:

    uv run --with cadquery --with trimesh --with manifold3d crypto-vinbank/hardware/3d/case.py

Результат: hardware/3d/stl/*.stl (сразу в положении для печати) и
hardware/3d/step/crypto-vinbank.step (сборка для CAD).

Оси: +X смотрит в окно, Z вверх, Z = 0 — стол. Все размеры в миллиметрах.
Деталь моделируется там, где она стоит в собранной банке.

Донное кольцо, ободок, диск порта и чаша — общие с finance-vinbank: это стандарт тары,
от него зависит стыковка. Своё у крипто-банки: панель с цветным экраном 2,0", рифлёные
кольца корпуса и хребет, сдвинутый назад ради разъёма экрана.
"""

from math import cos, radians, sin
from pathlib import Path

import cadquery as cq

# --- Наружные размеры банки (со схем 02-layout и 07-contacts) ---------------
R = 33.0  # наружный радиус, Ø66
WALL = 2.5
RI = R - WALL  # внутренний радиус корпуса
Z_BASE = 22.0  # стык: донное кольцо / нижнее кольцо
Z_MID = 81.0  # стык: нижнее / верхнее кольцо
Z_TOP = 140.0  # стык: верхнее кольцо / ободок
Z_RIM = 156.0  # верх ободка, сюда встаёт верхняя банка
Z_BOSS = 158.0  # верх выступа Ø46
R_BOSS = 23.0
Z_PINS = 159.6  # кончики пинов порта ВВЕРХ
Z_RINGS = 3.0  # плоскость колец порта ВНИЗ

# --- Зазоры. Если детали сидят туго или болтаются, править здесь ------------
FIT = 0.2  # радиальный зазор стыка «юбка в раструб»
LUG_FIT = 0.2  # зазор кулачка в пазу
PANEL_FIT = 0.15  # зазор панели в окне, на сторону
TENON_FIT = 0.1  # зазор шипа хребта в гнезде, на сторону

# --- Стык: юбка + байонет ----------------------------------------------------
SKIRT_H = 8.0
SKIRT_RO = RI - FIT
SKIRT_RI = 28.3
TWIST = 18.0  # поворот до защёлкивания, по часовой стрелке сверху
LUGS = (0, 100, 180, 260)  # несимметрично: иначе как правильно не собрать
LUGS_MID = (100, 180, 260)  # на среднем стыке спереди окно
LUG_W = 14.0  # градусов
LUG_DZ = 5.2  # центр кулачка ниже плоскости стыка
LUG_OUT = 1.2  # вылет кулачка
LUG_ROOT = 2.0  # полувысота у юбки, дальше скос 45°

# --- Окно и лицевая панель ---------------------------------------------------
X_FACE = 25.0  # лицевая плоскость
PANEL_T = 3.0
X_BACK = X_FACE - PANEL_T  # плоскость упора панели
PANEL_HW = 20.0  # половина ширины, окно 40 мм
Z_WIN0, Z_WIN1 = 30.5, 122.8
FRAME_IN = 17.8  # рамка-упор за панелью начинается отсюда по |Y|
FRAME_X = 19.5
JAMB_ANGLE = 52.0  # дальше этого угла косяков окна уже нет

USB_Z = 38.0
TREND_Z = 47.0
BUTTONS_Z = 57.2
BUTTON_PITCH = 10.16

# --- Экран 2,0" 240×320, размеры из заводской 3D-модели Waveshare 2inch LCD Module ---
LCD_Z = 92.1  # центр видимой области
LCD_LIP = 0.9  # толщина рамки перед стеклом
LCD_VIEW = (30.6, 40.8)
LCD_GLASS = (-26.13, 22.2)  # стекло с подсветкой по высоте, от центра экрана
LCD_GLASS_HW = 17.3
LCD_GLASS_T = 2.32
LCD_PCB = (-30.71, 27.29)
LCD_PCB_HW = 17.5
LCD_PCB_T = 1.6
LCD_HOLES = (-28.21, 24.79)  # М2 на ±15 мм
LCD_PLUG = (14.54, 23.04)  # разъём PH2.0 сзади, высота 5,6 мм
X_LCD_PCB = X_FACE - LCD_LIP - 0.1 - LCD_GLASS_T  # лицо платы экрана

# --- Шкала тренда: 5 светодиодов, отрезок ленты WS2812B 144 шт./м ------------
TREND_N = 5
TREND_PITCH = 1000 / 144
TREND_STRIP = (34.8, 12.0)

# --- Рифление «гурт монеты»: пояс у среднего стыка ---------------------------
# На всю высоту нельзя: каждое большое кольцо печаталось бы на 1 ч 50 мин дольше.
REED_BANDS = ((52.0, 68.0), (86.0, 102.0))  # раструб с пазами байонета не ослабляем
REED_STEP = 5.0  # градусов
REED_DEPTH = 0.5
REED_HW = 0.65
REED_FROM = 65.0  # от этого угла и до −65° через спину

# --- Внутреннее основание ----------------------------------------------------
Z_CUP_FLOOR = 9.0
Z_CUP_TOP = 13.85
Z_POWER = 12.5  # низ платы питания
Z_SOCKET = 18.0  # верх гнёзд под шипы хребта
Z_TENON = 8.2
TENON_REAR = (-25.5, -18.5)
TENON_FRONT = (15.5, 21.5)

# --- Хребет ------------------------------------------------------------------
SPINE_X = (-23.0, 13.0)  # на 4 мм дальше от окна, чем у finance-vinbank
SPINE_T = 3.0
Z_SPINE_TOP = 131.8
DEVKIT_X = -5.0  # ось платы
Z_DEVKIT = 65.0  # низ платы, сторона USB
PIN_SLOT = (10.9, 13.2)  # от оси платы: подходят ряды 22,86 и 25,4 мм
BATTERY_X = (-24.5, 6.0)  # отсек аккумулятора до 30 × 41 × 9 мм
BATTERY_Z = (25.0, 67.0)

# --- Крышка ------------------------------------------------------------------
Z_LID_PCB = 150.0
PCB_T = 1.6
R_LID_PCB = 27.5
R_DISC = 27.8
POSTS = (0, 90, 270)
R_POST = 26.2
LEDS = (45, 135, 225, 315)
R_LED = 24.6
PINS = ((0.0, 0), (8.0, 60), (15.0, -60))  # DATA, +5V, GND: радиус и угол


# --- Помощники ---------------------------------------------------------------
def revolve(points, start=0.0, sweep=360.0):
    """Тело вращения вокруг Z из контура (r, z). Углы против часовой стрелки сверху."""
    wire = cq.Wire.makePolygon([cq.Vector(r, 0, z) for r, z in points], close=True)
    solid = cq.Solid.revolve(wire, [], sweep, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
    return cq.Workplane(obj=solid.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), start))


def box(x0, x1, y0, y1, z0, z1):
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )


def cyl(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((x, y, z0))


def cyl_x(r, x0, x1, y, z, r2=None):
    """Цилиндр или конус вдоль X: r на x0, r2 на x1."""
    solid = cq.Solid.makeCone(
        r, r if r2 is None else r2, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0)
    ) if r2 is not None and r2 != r else cq.Solid.makeCylinder(
        r, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0)
    )
    return cq.Workplane(obj=solid)


def prism_y(points, hw):
    """Призма: контур в плоскости XZ, вытянутый на ±hw по Y."""
    wire = cq.Wire.makePolygon([cq.Vector(x, -hw, z) for x, z in points], close=True)
    return cq.Workplane(obj=cq.Solid.extrudeLinear(wire, [], cq.Vector(0, 2 * hw, 0)))


def polar(r, angle):
    return r * cos(radians(angle)), r * sin(radians(angle))


# --- Стык --------------------------------------------------------------------
def skirt_profile(z):
    """Низ верхней детали: юбка с конусным заплечиком 45°."""
    return [
        (SKIRT_RI, z - SKIRT_H),
        (SKIRT_RO - 0.4, z - SKIRT_H),
        (SKIRT_RO, z - SKIRT_H + 0.4),
        (SKIRT_RO, z - 1.6),
        (SKIRT_RO + 1.6, z),
        (R, z),
    ]


def socket_profile(z):
    """Верх нижней детали: раструб с фаской 45°."""
    return [(R, z), (RI + 1.55, z), (RI, z - 1.55)]


def add_lugs(part, z, angles):
    zc = z - LUG_DZ
    r0, r1 = SKIRT_RO, SKIRT_RO + LUG_OUT
    contour = [
        (r0 - 0.5, zc - LUG_ROOT),
        (r0, zc - LUG_ROOT),
        (r1, zc - LUG_ROOT + LUG_OUT),
        (r1, zc + LUG_ROOT - LUG_OUT),
        (r0, zc + LUG_ROOT),
        (r0 - 0.5, zc + LUG_ROOT),
    ]
    for a in angles:
        part = part.union(revolve(contour, a - LUG_W / 2, LUG_W))
    return part


def cut_lug_slots(part, z, angles):
    """Г-образный паз: вход сверху, поворот на TWIST, бугорок-фиксатор в конце."""
    zc = z - LUG_DZ
    r1 = SKIRT_RO + LUG_OUT + LUG_FIT + 0.05
    half = LUG_ROOT + LUG_FIT  # полувысота на радиусе юбки, дальше скос 45°
    r0 = RI - 0.6
    k = lambda r: half - (r - SKIRT_RO)
    track = [(r0, zc - k(r0)), (r1, zc - k(r1)), (r1, zc + k(r1)), (r0, zc + k(r0))]
    entry = [(r0, zc), (r1, zc), (r1, z + 1), (r0, z + 1)]
    pad = 0.8
    for a in angles:
        part = part.cut(revolve(track, a - LUG_W / 2 - pad, TWIST + LUG_W + 2 * pad))
        part = part.cut(revolve(entry, a + TWIST - LUG_W / 2 - pad, LUG_W + 2 * pad))
        x, y = polar(r1 + 0.2, a + LUG_W / 2 + 1.5)
        part = part.union(cyl(0.65, zc - 1.6, zc + 1.6, x, y))
    return part


# --- Окно --------------------------------------------------------------------
def scoop():
    """Всё, что срезано спереди: плоскость окна и скосы 45° до цилиндра."""
    d = 12
    return prism_y(
        [
            (X_FACE, Z_WIN0),
            (X_FACE, Z_WIN1),
            (X_FACE + d, Z_WIN1 + d),
            (X_FACE + d, Z_WIN0 - d),
        ],
        40,
    )


def window_frame():
    """Косяки, пороги и рамка-упор вокруг панели, для обоих колец сразу."""
    skin = WALL * 2**0.5
    top = X_FACE - skin
    block = prism_y(
        [
            (FRAME_X, 28.0),
            (FRAME_X, Z_WIN1 - (top - FRAME_X)),
            (top, Z_WIN1),
            (top + 11, Z_WIN1 + 11),
            (40, Z_WIN1 + 11),
            (40, 28.0 - 11),
            (FRAME_X + 11, 28.0 - 11),
        ],
        24,
    )
    clip = cyl(SKIRT_RI + 0.5, 10, Z_BASE).union(cyl(RI + 0.5, Z_BASE, 135))
    block = block.intersect(clip).cut(scoop())
    block = block.cut(box(0, X_BACK + 1, -FRAME_IN, FRAME_IN, Z_WIN0 + 2.3, Z_WIN1))
    hw = PANEL_HW + PANEL_FIT
    block = block.cut(box(X_BACK, 40, -hw, hw, Z_WIN0, Z_WIN1))
    # пазы: два нижних под язычки панели, верхний под защёлку
    for y in (-11, 11):
        block = block.cut(box(X_BACK, X_BACK + 1.7, y - 4.3, y + 4.3, Z_WIN0 - 2.4, Z_WIN0 + 1))
    return block.cut(box(X_BACK - 2, X_BACK + 1.7, -5.6, 5.6, Z_WIN1 - 1, Z_WIN1 + 1.1))


def reeds(part, lo, hi):
    """Вертикальные канавки, как на ребре монеты: удобно крутить, банку узнаёшь на ощупь."""
    groove = prism_y(
        [(R - REED_DEPTH, lo), (R + 1, lo - 1 - REED_DEPTH),
         (R + 1, hi + 1 + REED_DEPTH), (R - REED_DEPTH, hi)], REED_HW,
    )
    count = int((360 - 2 * REED_FROM) / REED_STEP)
    cutters = [
        groove.val().rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), REED_FROM + i * REED_STEP)
        for i in range(count + 1)
    ]
    return part.cut(cq.Workplane(obj=cq.Compound.makeCompound(cutters)))


def body_ring(z0, z1, lugs, band):
    """Кольцо корпуса: юбка снизу, раструб сверху, вырез окна, рифление."""
    skirt = skirt_profile(z0)
    part = revolve(skirt + socket_profile(z1) + [(RI, z0 + 3.2), (SKIRT_RI, z0 + 1)])
    part = part.cut(scoop())
    hw = PANEL_HW + PANEL_FIT
    part = part.cut(box(X_BACK, 40, -hw, hw, max(z0, Z_WIN0), min(z1, Z_WIN1)))
    if z0 > Z_WIN0:  # средний стык: спереди окно, юбка нужна только сзади
        lo = -(JAMB_ANGLE + TWIST)
        gap = [(20, z0 - 20), (40, z0 - 20), (40, z0), (20, z0)]
        part = part.cut(revolve(gap, lo, JAMB_ANGLE - lo))
        slab = box(-40, 40, -40, 40, z0, z1)
    else:
        slab = box(-40, 40, -40, 40, z0 - SKIRT_H, z1)
    part = part.union(window_frame().intersect(slab))
    return add_lugs(reeds(part, *band), z0, lugs)


# --- Детали корпуса ----------------------------------------------------------
def base_ring():
    """1. Донное кольцо: конус дна, выемка под выступ нижней банки, раструб."""
    part = revolve(
        [(23.4, 0), (26, 0), (R, 9)]
        + socket_profile(Z_BASE)
        + [(RI, 10.1), (23.4, 3.0)]
    )
    part = cut_lug_slots(part, Z_BASE, LUGS)
    key = box(-RI - 0.5, -28.9, -2, 2, 7, 13.6)  # шпонка: чаша встаёт одним способом
    cone = revolve([(0, 3), (23.35, 3), (RI, 10.15), (RI, 20), (0, 20)])
    return part.union(key.intersect(cone.union(revolve([(28, 7), (31, 7), (31, 14), (28, 14)]))))


def lower_ring():
    """2. Нижнее кольцо корпуса."""
    return cut_lug_slots(body_ring(Z_BASE, Z_MID, LUGS, REED_BANDS[0]), Z_MID, LUGS_MID)


def upper_ring():
    """3. Верхнее кольцо корпуса."""
    return cut_lug_slots(body_ring(Z_MID, Z_TOP, LUGS_MID, REED_BANDS[1]), Z_TOP, LUGS)


def rim():
    """4. Светящийся ободок: полка сверху, стойки под винты, язычок над хребтом."""
    lip = 154.0
    part = revolve(
        skirt_profile(Z_TOP)
        + [
            (R, Z_RIM - 0.8),
            (R - 0.8, Z_RIM),
            (R_BOSS + 0.25, Z_RIM),
            (R_BOSS + 0.25, lip),
            (30.6, lip),
            (30.6, Z_TOP + 3),
            (SKIRT_RI, Z_TOP + 0.7),
        ]
    )
    z_pcb = Z_LID_PCB + PCB_T
    for a in POSTS:
        post = cyl(2.8, z_pcb, lip + 0.5, R_POST).union(
            box(R_POST, 31, -2.8, 2.8, z_pcb, lip + 0.5)
        )
        post = post.cut(cyl(1.05, z_pcb, 155.0, R_POST))
        part = part.union(post.rotate((0, 0, 0), (0, 0, 1), a))
        x, y = polar(R_POST, a)
        part = part.cut(cyl(1.05, z_pcb, 155.0, x, y))
    z0 = Z_TOP - SKIRT_H
    tab = [(25.9, z0), (SKIRT_RI + 0.5, z0), (SKIRT_RI + 0.5, z0 + 4.9), (25.9, z0 + 2)]
    part = part.union(revolve(tab, 170, 20))
    return add_lugs(part, Z_TOP, LUGS)


def port_disc():
    """5. Диск порта ВВЕРХ: выступ Ø46 и отверстия под пины."""
    z0, z1 = Z_LID_PCB + PCB_T, 154.0
    part = revolve(
        [
            (0, z0),
            (R_DISC, z0),
            (R_DISC, z1),
            (R_BOSS, z1),
            (R_BOSS, Z_BOSS - 0.8),
            (R_BOSS - 0.8, Z_BOSS),
            (0, Z_BOSS),
        ]
    )
    for a in POSTS:
        notch = cyl(3.1, z0 - 1, z1, R_POST).union(box(R_POST, 31, -3.1, 3.1, z0 - 1, z1))
        part = part.cut(notch.rotate((0, 0, 0), (0, 0, 1), a))
    for a in LEDS:  # окна для света от четырёх WS2812B-2020
        notch = box(R_LED - 1.6, 31, -3, 3, z0 - 1, z1)
        part = part.cut(notch.rotate((0, 0, 0), (0, 0, 1), a))
    part = part.cut(box(-31, -25.4, -5.8, 5.8, z0 - 1, z1))  # проход мимо язычка ободка
    for r, a in PINS:
        x, y = polar(r, a)
        part = part.cut(cyl(1.3, z0 - 1, Z_BOSS + 1, x, y)).cut(cyl(2.1, z0 - 1, z0 + 1.2, x, y))
    return part


def panel():
    """6. Лицевая панель: экран 2,0", кнопки, шкала тренда, USB-C."""
    z0, z1 = Z_WIN0 + 0.2, Z_WIN1 - 0.2
    part = box(X_BACK, X_FACE, -PANEL_HW, PANEL_HW, z0, z1).edges("|X").fillet(0.6)

    # Экран: карман под стекло, скошенное окно спереди, 4 стойки под М2
    zc = LCD_Z
    for y in (-15, 15):
        for dz in LCD_HOLES:
            part = part.union(cyl_x(2.4, X_LCD_PCB, X_BACK + 0.5, y, zc + dz))
    hw = LCD_GLASS_HW + 0.2
    part = part.cut(
        box(X_LCD_PCB - 1, X_FACE - LCD_LIP, -hw, hw, zc + LCD_GLASS[0] - 0.25, zc + LCD_GLASS[1] + 0.25)
    )
    for y in (-15, 15):
        for dz in LCD_HOLES:
            part = part.cut(cyl_x(0.8, X_LCD_PCB, X_FACE - 0.8, y, zc + dz))
    vw, vh = LCD_VIEW
    view = (
        cq.Workplane("YZ", origin=(X_FACE - LCD_LIP, 0, zc))
        .rect(vw + 0.4, vh + 0.4)
        .workplane(offset=LCD_LIP)
        .rect(vw + 0.4 + 2 * LCD_LIP, vh + 0.4 + 2 * LCD_LIP)
        .loft()
    )
    part = part.cut(view)

    # Кнопки 6×6×7 мм: карман под корпус, отверстие под толкатель, стойки под плату
    zc = BUTTONS_Z
    for y in (-BUTTON_PITCH, 0, BUTTON_PITCH):
        part = part.cut(box(X_BACK - 1, X_BACK + 1.4, y - 3.3, y + 3.3, zc - 3.3, zc + 3.3))
        part = part.cut(cyl_x(2.1, X_BACK, X_FACE + 1, y, zc))
        part = part.cut(cyl_x(2.9, X_FACE - 0.8, X_FACE, y, zc, 3.7))
    for y in (-15.24, 15.24):
        part = part.union(cyl_x(2.0, X_BACK - 2.1, X_BACK + 0.5, y, zc))
        part = part.cut(cyl_x(0.85, X_BACK - 2.1, X_FACE - 0.8, y, zc))

    # Шкала тренда: отрезок ленты клеится в карман, светодиоды вровень с лицом
    zc = TREND_Z
    sl, sw = TREND_STRIP
    part = part.cut(box(X_BACK - 1, X_BACK + 1.4, -sl / 2 - 0.3, sl / 2 + 0.3, zc - sw / 2 - 0.2, zc + sw / 2 + 0.2))
    for i in range(TREND_N):
        y = (i - (TREND_N - 1) / 2) * TREND_PITCH
        part = part.cut(box(X_BACK, X_FACE + 1, y - 2.8, y + 2.8, zc - 2.8, zc + 2.8))

    # USB-C: окно и полка под плату гнезда со щелями для стяжки
    zc = USB_Z
    slot = cq.Workplane("YZ", origin=(X_BACK - 1, 0, zc)).slot2D(9.4, 3.7).extrude(PANEL_T + 2)
    shelf = zc - 1.65 - PCB_T
    part = part.union(box(X_BACK - 10, X_BACK + 0.5, -12.8, 12.8, shelf - 1.6, shelf))
    for y in (-12.8, 11.2):
        part = part.union(box(X_BACK - 10, X_BACK + 0.5, y, y + 1.6, shelf - 1.6, zc))
    for y in (-10.6, 8.8):
        part = part.cut(box(X_BACK - 7.5, X_BACK - 3.5, y, y + 1.8, shelf - 3, shelf + 1))
    part = part.cut(slot)

    # Снизу два язычка, сверху пружинная планка с защёлкой
    for y in (-11, 11):
        tongue = [(X_BACK, z0 + 1), (X_BACK, z0 - 2.1), (X_BACK + 0.8, z0 - 2.1),
                  (X_BACK + 1.35, z0 - 1.5), (X_BACK + 1.35, z0 + 1)]
        part = part.union(prism_y(tongue, 4).translate((0, y, 0)))
    part = part.cut(box(X_BACK - 3, X_FACE + 1, -15, 15, z1 - 2.6, z1 - 1.5))
    nub = [(X_BACK, z1 - 0.5), (X_BACK, z1 + 0.1), (X_BACK + 0.5, z1 + 0.75),
           (X_BACK + 0.8, z1 + 0.75), (X_BACK + 1.5, z1), (X_BACK + 1.5, z1 - 0.5)]
    return part.union(prism_y(nub, 5))


# --- Внутреннее основание ----------------------------------------------------
def cup():
    """A. Чаша: снизу плата с кольцами Ø36, сверху плата питания и гнёзда хребта."""
    part = revolve(
        [
            (18.25, Z_RINGS),
            (23.35, Z_RINGS),
            (30.2, 9.85),
            (30.2, Z_CUP_TOP),
            (27.7, Z_CUP_TOP),
            (27.7, Z_CUP_FLOOR),
            (13.6, Z_CUP_FLOOR),
            (18.25, 4.35),
        ]
    )
    for a in (55, 125, 235, 305):
        x, y = polar(22, a)
        part = part.union(cyl(3.25, Z_CUP_FLOOR - 1, Z_POWER, x, y))
        part = part.cut(cyl(1.05, 6, Z_POWER + 1, x, y))
    for (a, b), (c, d) in ((TENON_REAR, (-27.2, -16)), (TENON_FRONT, (13.2, 23.8))):
        tower = box(c, d, -4, 4, Z_CUP_FLOOR - 0.5, Z_SOCKET)
        f = TENON_FIT
        hw = SPINE_T / 2 + f
        part = part.union(tower)
        part = part.cut(box(a - f, b + f, -hw, hw, Z_TENON - 0.2, Z_SOCKET + 1))
    return part.cut(box(-31, -28.6, -2.25, 2.25, 0, 20))


def spine():
    """B. Хребет: спереди DevKit, сзади аккумулятор, снизу шипы."""
    x0, x1 = SPINE_X
    b0, b1 = BATTERY_X
    bz0, bz1 = BATTERY_Z
    t = SPINE_T / 2
    part = box(b0 - 2, 23, -t, t, Z_SOCKET, bz0 - 2)  # подошва
    part = part.union(box(b0 - 2, b1 + 2, -t, t, Z_SOCKET, bz1 + 2))
    part = part.union(box(x0, x1, -t, t, 52, Z_SPINE_TOP))
    part = part.union(box(-27.3, x1, -4, t, 127.5, Z_SPINE_TOP))  # верхняя перекладина
    for a, b in (TENON_REAR, TENON_FRONT):
        tenon = box(a, b, -t, t, Z_TENON, Z_SOCKET + 1).edges("|Y and <Z").chamfer(0.8)
        part = part.union(tenon)

    # рёбра жёсткости и полки аккумулятора
    for x, z0, z1 in ((b0 - 2, Z_SOCKET, bz1 + 2), (b1, bz0 - 2, bz1 + 2),
                      (x0, bz1, 128), (x1 - 2, 52, 128)):
        part = part.union(box(x, x + 2, -7.5, t, z0, z1))
    for z in (bz0 - 2, bz1):
        part = part.union(box(b0 - 2, b1 + 2, -7.5, t, z, z + 2))

    # DevKit: штыри проходят в щели, плата ложится на пластик гребёнок
    a, b = PIN_SLOT
    z0, z1 = Z_DEVKIT + 7.3, Z_DEVKIT + 62.0
    for lo, hi in ((DEVKIT_X - b, DEVKIT_X - a), (DEVKIT_X + a, DEVKIT_X + b)):
        part = part.cut(box(lo - 1.6, hi + 1.6, -10, -0.1, z0 - 1, z1 + 0.3))
        part = part.cut(box(lo, hi, -10, 10, z0, z1))
    part = part.cut(box(DEVKIT_X - 8, DEVKIT_X + 8, -10, 10, 74, 105))  # облегчение
    part = part.cut(box(b0 + 5, b1 - 5, -10, 10, bz0 + 7, bz1 - 9))

    # щели для стяжки, которая держит DevKit за экран модуля
    for x in (x0 + 2, x1 - 2 - 1.8):
        part = part.cut(box(x, x + 1.8, -10, 10, 110, 114))
    return part


PARTS = {
    "1-base-ring": base_ring,
    "2-lower-ring": lower_ring,
    "3-upper-ring": upper_ring,
    "4-rim": rim,
    "5-port-disc": port_disc,
    "6-panel": panel,
    "a-cup": cup,
    "b-spine": spine,
}

# Как положить деталь на стол: ось и угол поворота
PRINT_POSE = {
    "3-upper-ring": ((1, 0, 0), 180),
    "4-rim": ((1, 0, 0), 180),
    "6-panel": ((0, 1, 0), 90),
    "b-spine": ((1, 0, 0), -90),
}

COLORS = {
    "1-base-ring": (0.13, 0.15, 0.17),
    "2-lower-ring": (0.78, 0.55, 0.16),
    "3-upper-ring": (0.86, 0.64, 0.24),
    "4-rim": (0.35, 0.90, 0.62),
    "5-port-disc": (0.93, 0.94, 0.95),
    "6-panel": (0.09, 0.10, 0.11),
    "a-cup": (0.98, 0.69, 0.25),
    "b-spine": (0.36, 0.60, 0.95),
}


def print_pose(name, part):
    axis, angle = PRINT_POSE.get(name, ((0, 0, 1), 0))
    part = part.rotate((0, 0, 0), axis, angle)
    b = part.val().BoundingBox()
    return part.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def main():
    out = Path(__file__).resolve().parent
    (out / "stl").mkdir(exist_ok=True)
    (out / "step").mkdir(exist_ok=True)
    assembly = cq.Assembly(name="crypto-vinbank")
    for name, make in PARTS.items():
        part = make()
        shape = part.val()
        solids = part.solids().vals()
        assert len(solids) == 1 and shape.isValid(), f"{name}: тел {len(solids)}"
        cq.exporters.export(
            print_pose(name, part), str(out / "stl" / f"{name}.stl"),
            tolerance=0.02, angularTolerance=0.15,
        )
        assembly.add(part, name=name, color=cq.Color(*COLORS[name]))
        b = print_pose(name, part).val().BoundingBox()
        print(f"{name:14} {b.xlen:6.1f} × {b.ylen:5.1f} × {b.zlen:5.1f} мм  {shape.Volume() / 1000:5.1f} см³")
    assembly.export(str(out / "step" / "crypto-vinbank.step"))


if __name__ == "__main__":
    main()
