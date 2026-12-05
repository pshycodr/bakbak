import math

from PySide6.QtGui import QColor


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return min(hi, max(lo, v))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def mod(a: float, n: float) -> float:
    return ((a % n) + n) % n


def out(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def inn(t: float) -> float:
    t = clamp(t)
    return t**3


def in_out(t: float) -> float:
    t = clamp(t)
    if t < 0.5:
        return 4.0 * (t**3)
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def back(t: float) -> float:
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def hash01(n: float) -> float:
    x = math.sin(n * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def mix_color(c1: QColor, c2: QColor, t: float) -> QColor:
    t = clamp(t)
    r = round(lerp(c1.red(), c2.red(), t))
    g = round(lerp(c1.green(), c2.green(), t))
    b = round(lerp(c1.blue(), c2.blue(), t))
    a = round(lerp(c1.alpha(), c2.alpha(), t))
    return QColor(r, g, b, a)


def blink_at(u: float) -> float:
    p = mod(u, 3.4)
    if p < 0.14:
        return math.sin((p / 0.14) * math.pi)
    return 0.0
