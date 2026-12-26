"""Схемы банки crypto-vinbank: экраны, расчёт стоимости, распиновка.

    uv run --with cadquery --with trimesh --with manifold3d crypto-vinbank/hardware/schemes.py

Результат: hardware/svg/01-screens.svg, 02-valuation.svg и 03-wiring.svg.
Числа примера считаются здесь же из курсов ниже, а не вписаны руками.
"""

import sys
from decimal import ROUND_HALF_UP, Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "3d"))
from drawings import HEAD, INK, MONO, MUTE, Sheet  # noqa: E402

# Курсы — настоящие, сняты 26.12.2026 в 23:09 UTC: BTC/USDT — Bybit spot (bid1Price и
# price24hPcnt), доллар — ЦБ РФ через зеркало. Курс USDT — доллар ЦБ плюс надбавка. Количество BTC придумано для примера.
WALLETS = (("Холодный", D("0.015")), ("Телефон", D("0.005")))
BTC_USDT, BTC_CHANGE = D("49358.8"), D("-0.0139")
CBR_USD, MARKUP = D("81.9040"), D("3")
USDT_RUB = (CBR_USD * (1 + MARKUP / 100)).quantize(D("0.01"), ROUND_HALF_UP)

AMOUNT = sum(q for _, q in WALLETS)
TOTAL_USDT = AMOUNT * BTC_USDT
TOTAL = TOTAL_USDT * USDT_RUB
CHANGE = BTC_CHANGE * 100

BG, FG, DIM, SOFT, RULE = "#070a0e", "#ffffff", "#8fa0b0", "#c4cfd9", "#232b34"
RED = "#ff7b72"


def fmt(v, digits=0):
    """1234.5 → «1 234,50» с неразрывными пробелами и настоящим минусом."""
    v = D(v).quantize(D(1).scaleb(-digits), ROUND_HALF_UP)
    return f"{v:,.{digits}f}".replace(",", "\u00a0").replace(".", ",").replace("-", "−")


def short(v):
    return f"{v.normalize():f}".replace(".", ",")


# --- 1. Экраны ---------------------------------------------------------------
class Screen:
    """Экран 240 × 320 в масштабе 1:1, верхний левый угол в (x, y)."""

    def __init__(self, s, x, y):
        self.s, self.x, self.y = s, x, y
        s.add(f'<rect x="{x - 10}" y="{y - 10}" width="260" height="340" rx="10" fill="#262b30"/>')
        s.add(f'<rect x="{x}" y="{y}" width="240" height="320" fill="{BG}"/>')

    def t(self, x, y, text, size=14, color=FG, weight=400, anchor="start"):
        self.s.text(self.x + x, self.y + y, text, size, weight, color, anchor)

    def rule(self, y):
        self.s.add(f'<rect x="{self.x + 12}" y="{self.y + y}" width="216" height="1" fill="{RULE}"/>')

    def dot(self, x, y, color):
        self.s.add(f'<circle cx="{self.x + x}" cy="{self.y + y}" r="5" fill="{color}"/>')

    def head(self, left, right="14:05", color=DIM):
        self.t(12, 23, left, 14, DIM, 500)
        self.t(228, 23, right, 14, color, 500, "end")

    def row(self, y, label, value, color=FG):
        self.t(12, y, label, 14, DIM)
        self.t(228, y, value, 17, color, 500, "end")


def main_screen(sc, state="ok"):
    stale, hidden = state == "stale", state == "hidden"
    main, soft = (DIM, DIM) if stale else (FG, SOFT)
    sc.head("Биткоин", "нет связи 12 мин" if stale else "14:05", "#ffb454" if stale else DIM)
    sc.t(12, 54, "Стоило в 13:53" if stale else "Если продать сейчас", 14, soft)
    sc.t(12, 94, "• • • • • ₽" if hidden else f"{fmt(TOTAL)} ₽", 37, main, 700)
    sc.t(12, 120, "≈ • • • USDT" if hidden else f"≈ {fmt(TOTAL_USDT, 2)} USDT", 15, soft)
    if state == "ok":
        sc.t(228, 120, f"{fmt(CHANGE, 1)} %", 16, RED, 600, "end")
    sc.rule(136)
    sc.row(168, "В кошельке", "• • • BTC" if hidden else f"{short(AMOUNT)} BTC", main)
    sc.row(206, "BTC / USDT", fmt(BTC_USDT, 2), main)
    sc.row(244, "USDT / RUB", f"{fmt(USDT_RUB, 2)} ₽", main)
    sc.rule(270)
    sc.t(12, 296, "Bybit 13:53" if stale else "Bybit 14:05", 13, DIM)
    sc.t(228, 296, f"ЦБ 26.12 + {MARKUP} %", 13, DIM, anchor="end")


def screens_sheet():
    s = Sheet(1300, 800, "Что показывает банка", "Экран 2,0″, 240 × 320 точек. Курсы настоящие, на 26.12.2026, количество BTC — пример")
    names = (("1. Главный", "весь расчёт на одном экране"), ("2. Кошельки", "где сколько лежит"),
             ("Нет связи", "последняя сумма и её время"), ("Суммы скрыты", "курсы видны, деньги — нет"))
    scr = []
    for i, (title, sub) in enumerate(names):
        x = 40 + i * 310
        s.card(x, 110, 290, 430, title, sub)
        scr.append(Screen(s, x + 25, 190))
    main_screen(scr[0])
    main_screen(scr[2], "stale")
    main_screen(scr[3], "hidden")

    sc = scr[1]
    sc.head("Кошельки")
    price = BTC_USDT * USDT_RUB
    for i, (name, q) in enumerate(WALLETS):
        y = 60 + i * 74
        sc.dot(17, y - 5, "#f7a93b")
        sc.t(29, y, name, 16, FG, 600)
        sc.t(29, y + 24, f"{short(q)} BTC", 15, SOFT)
        sc.t(228, y + 24, f"{fmt(q * price)} ₽", 16, FG, 500, "end")
        sc.rule(y + 40)
    sc.t(12, 224, "Всего", 14, SOFT)
    sc.t(12, 254, f"{short(AMOUNT)} BTC", 24, FG, 700)
    sc.t(12, 296, "Остатки: 3 минуты назад", 13, DIM)

    s.card(40, 560, 600, 200, "Кнопки")
    for i, (key, note) in enumerate((("▲ ▼", "переключают экраны: главный и кошельки"), ("OK", "обновить сейчас"),
                                     ("OK, 2 с", "скрыть суммы: вместо чисел точки, шкала гаснет"))):
        y = 628 + i * 42
        s.add(f'<rect x="60" y="{y - 20}" width="84" height="30" rx="8" fill="{INK}"/>')
        s.text(102, y, key, 14, 700, "#ffffff", "middle")
        s.text(160, y, note, 15, 400, INK)
    s.card(660, 560, 600, 200, "Шкала тренда", "как изменился BTC к USDT за 24 часа")
    cases = (("−3 % и ниже", (1, 1, 2, 0, 0)), ("от −3 до −0,5 %", (0, 1, 2, 0, 0)), ("около нуля", (0, 0, 2, 0, 0)),
             ("от 0,5 до 3 %", (0, 0, 2, 3, 0)), ("3 % и выше", (0, 0, 2, 3, 3)))
    for i, (label, leds) in enumerate(cases):
        x = 680 + i * 114
        for j, led in enumerate(leds):
            col = ("#3a424a", "#ff4a3d", "#dfe8f2", "#37c871")[led]
            s.add(f'<rect x="{x + j * 20}" y="650" width="16" height="16" rx="3" fill="{col}" stroke="#56616b" stroke-width=".8"/>')
        s.text(x + 48, 692, label, 12.5, 400, INK, "middle")
    s.text(680, 730, f"В примере {fmt(CHANGE, 1)} %: горят центр и один красный слева", 14)
    s.save("01-screens.svg")


# --- 2. Расчёт ---------------------------------------------------------------
def valuation_sheet():
    s = Sheet(1300, 590, "Сколько рублей получится, если продать сейчас",
              "Курсы настоящие, на 26.12.2026. Количество BTC — пример")
    s.card(40, 110, 1220, 210, "Расчёт")
    cells = (("В кошельке", f"{short(AMOUNT)} BTC", "сумма по адресам", "#fff4de"), "×",
             ("Курс BTC / USDT", fmt(BTC_USDT, 2), "Bybit, цена покупателя", "#e4eefb"), "×",
             ("Курс USDT / RUB", fmt(USDT_RUB, 2), f"доллар ЦБ {fmt(CBR_USD, 4)} + {MARKUP} %", "#e4eefb"), "=",
             ("Если продать", f"{fmt(TOTAL, 2)} ₽", f"или {fmt(TOTAL_USDT, 2)} USDT", "#dcf6e6"))
    x = 60
    for cell in cells:
        if isinstance(cell, str):
            s.text(x + 18, 238, cell, 26, 600, INK, "middle")
            x += 36
            continue
        title, value, note, fill = cell
        w = 268
        s.add(f'<rect x="{x}" y="162" width="{w}" height="130" rx="12" fill="{fill}"/>')
        s.text(x + 16, 192, title, 14, 600, MUTE)
        s.text(x + 16, 234, value, 24, 700, INK, font=HEAD)
        s.text(x + 16, 266, note, 13.5)
        x += w

    s.text(40, 362, "Почему на руки выйдет немного другая сумма", 20, 600, INK, font=HEAD)
    notes = (("Комиссия биржи", f"−{fmt(TOTAL * D('0.001'))} ₽", ("0,1 % со сделки.", "На части тарифов 0,2 %")),
             ("Глубина стакана", "≈ 0 ₽", ("Первый покупатель брал", "0,46 BTC, кошелёк меньше")),
             ("Курс USDT", "ЦБ + 3 %", ("Это оценка. Настоящий курс", "у каждой площадки свой")),
             ("Вывод рублей", "зависит", ("Комиссия сети, площадки", "и банка. Заранее не посчитать")))
    for i, (title, value, lines) in enumerate(notes):
        x = 40 + i * 310
        s.card(x, 384, 290, 170, title)
        s.text(x + 20, 456, value, 24, 700, INK, font=HEAD)
        for j, t in enumerate(lines):
            s.text(x + 20, 492 + j * 21, t, 14)
    s.save("02-valuation.svg")


# --- 3. Распиновка -----------------------------------------------------------
J1 = "3V3 3V3 RST 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14 5V G".split()
J3 = "G 43 44 1 2 42 41 40 39 38 37 36 35 0 45 48 47 21 20 19 G G".split()
AVOID = {"RST", "46", "0", "45", "48", "35", "36", "37", "38"}
PIN_Y = {("L", n): 262 + 24 * i for i, n in enumerate(J1)} | {("R", n): 262 + 24 * i for i, n in enumerate(J3)}


def wiring_sheet():
    s = Sheet(1300, 960, "Распиновка: ESP32-S3 и модули",
              "Пины тары 6, 7, 17, 18, 21 те же, что у finance-vinbank. Все провода экрана идут к одному ряду J1")
    core, mod = "#495057", "#1c7ed6"
    left = (
        (122, "Шкала тренда · trend-bar", mod, ("GPIO5 → 330 Ом → DIN ленты", "питание V_JAR, 470 мкФ у ленты"), (("5", "#0ca5b0"),)),
        (222, "Контроль питания", core, ("GPIO6 ← V_JAR через 100k / 100k", "GPIO7 ← аккумулятор (по желанию)"), (("6", "#795548"), ("7", "#795548"))),
        (322, "Подсветка экрана", mod, ("GPIO15 → BL, яркость через ШИМ",), (("15", "#7048e8"),)),
        (402, "Порты стыковки · тара", core, ("GPIO17 ↔ порт ВНИЗ (UART1)", "GPIO18 ↔ порт ВВЕРХ (UART2)"), (("17", "#c99700"), ("18", "#c99700"))),
        (502, "Кнопка OK · buttons", mod, ("GPIO3 → кнопка → GND",), (("3", "#2f9e44"),)),
        (582, "Экран 2,0″ ST7789 · tft-display", mod,
         ("GPIO10 → CS", "GPIO11 → DIN", "GPIO12 → CLK", "GPIO13 → DC", "GPIO14 → RST", "VCC — только 3V3, как и логика"),
         (("10", mod), ("11", mod), ("12", mod), ("13", mod), ("14", mod))),
        (766, "Плата питания · power", core, ("5V ← V_JAR, после диодов", "GND — общая земля стопки"), (("5V", "#e8251a"), ("G", INK))),
    )
    right = (
        (290, "Кнопки ▲ ▼ · buttons", mod, ("GPIO1 → ▲ → GND", "GPIO2 → ▼ → GND"), (("1", "#2f9e44"), ("2", "#2f9e44"))),
        (614, "Светодиоды стыковки · тара", core, ("GPIO21 → 4 × WS2812B-2020 в крышке",), (("21", "#12b886"),)),
        (700, "USB-C на лицевой панели", core, ("D+ → GPIO20", "D− → GPIO19", "VBUS → плата питания", "CC1, CC2 → 5,1 кОм на GND"),
         (("20", "#868e96"), ("19", "#868e96"))),
    )
    used = {}

    def side(cards, x, wire_x, chip_x, key):
        wires = []
        for y, title, dot, lines, pins in cards:
            h = 44 + 20 * len(lines) + 4
            s.add(f'<rect x="{x}" y="{y}" width="320" height="{h}" rx="10" fill="#fff" stroke="#d5dbe0" stroke-width="1.4"/>')
            s.add(f'<circle cx="{x + 18}" cy="{y + 22}" r="6" fill="{dot}"/>')
            s.text(x + 32, y + 27, title, 15, 700, INK, font=HEAD)
            for i, t in enumerate(lines):
                s.text(x + 18, y + 51 + 20 * i, t, 13.5)
            for i, (pin, color) in enumerate(pins):
                used[key, pin] = color
                wires.append((y + 46 + 20 * i, PIN_Y[key, pin] if pin != "G" else PIN_Y[key, "G"], color))
        out = 1 if key == "L" else -1
        # провода не пересекаются: идущие вниз занимают каналы от платы, вверх — от карточек
        down = [w for w in wires if w[1] >= w[0]]
        for a, b, color in wires:
            order = down.index((a, b, color)) if b >= a else len(wires) - 1 - wires.index((a, b, color))
            ch = chip_x - out * (39 + 9.5 * order)
            s.add(f'<path d="M{wire_x},{a} H{ch} V{b} H{chip_x}" fill="none" stroke="{color}" stroke-width="2.2"/>')
            s.add(f'<circle cx="{wire_x}" cy="{a}" r="5" fill="{color}" stroke="#fff" stroke-width="1.5"/>')

    side(left, 60, 380, 545, "L")
    side(right, 920, 920, 755, "R")
    s.add('<rect x="520" y="150" width="260" height="686" rx="14" fill="#22272b"/>'
          '<rect x="600" y="160" width="100" height="150" rx="5" fill="#c5ccd3" stroke="#8a939b"/>'
          '<rect x="612" y="172" width="76" height="96" rx="3" fill="#dfe3e7"/>'
          '<rect x="600" y="806" width="38" height="22" rx="7" fill="#9aa5ae"/>'
          '<rect x="662" y="806" width="38" height="22" rx="7" fill="#9aa5ae"/>')
    s.text(650, 214, "ESP32-S3", 14, 700, "#343a40", "middle")
    s.text(650, 233, "WROOM-1", 12, 400, "#495057", "middle")
    s.text(650, 500, "ESP32-S3-", 15, 700, "#e9ecef", "middle")
    s.text(650, 524, "DevKitC-1", 15, 700, "#e9ecef", "middle")
    s.text(650, 552, "вид сверху", 12, 400, "#adb5bd", "middle")
    s.text(650, 796, "USB · UART", 11, 400, "#ced4da", "middle")
    s.text(538, 140, "J1", 14, 700, MUTE, "middle")
    s.text(761, 140, "J3", 14, 700, MUTE, "middle")
    for key, names, x, tx, anchor in (("L", J1, 545, 557, "start"), ("R", J3, 755, 743, "end")):
        for i, n in enumerate(names):
            y = 262 + 24 * i
            on = (key, n) in used and (n != "G" or (key == "L"))
            col = used.get((key, n)) if on else {"3V3": "#f08c00", "G": "#111417"}.get(n, "#5c636a" if n in AVOID else "#d4a63a")
            s.add(f'<rect x="{x - 6}" y="{y - 6}" width="12" height="12" rx="2" fill="{col}" stroke="#0b0d0f"/>')
            s.text(tx, y + 4.5, n, 12.5, 700 if on else 400, "#6c757d" if n in AVOID else "#ffffff", anchor, MONO)
    s.add('<rect x="920" y="400" width="320" height="196" rx="10" fill="#e1e7eb"/>')
    s.text(938, 428, "Не занимать", 15, 700, INK, font=HEAD)
    for i, t in enumerate(("35, 36, 37 — PSRAM на платах N8R8", "0, 45, 46 — strapping-пины",
                           "38 или 48 — RGB-светодиод платы")):
        s.text(938, 452 + 20 * i, t, 13.5)
    s.text(938, 528, "Свободны", 15, 700, INK, font=HEAD)
    s.text(938, 552, "4, 8, 9, 16, 39–44, 47", 13.5, font=MONO)
    s.text(938, 574, "8 и 9 — шина I2C для своих датчиков", 13.5)
    for x, col, t in ((60, core, "тара bank-core"), (260, mod, "модуль")):
        s.add(f'<circle cx="{x}" cy="920" r="6" fill="{col}"/>')
        s.text(x + 14, 925, t, 14)
    s.text(1240, 925, "Серые пины на плате лучше не трогать", 14, anchor="end")
    s.save("03-wiring.svg")


if __name__ == "__main__":
    screens_sheet()
    valuation_sheet()
    wiring_sheet()
