import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainterPath

from ui.pill.constants import CLIP_RADIUS, PILL_H, PILL_RADIUS, PILL_W
from ui.pill.easing import clamp, lerp

DONE_INSET = 1.2
DONE_RADIUS = 24.8


def rounded_rect_path(x: float, y: float, w: float, h: float, r: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(QRectF(x, y, w, h), r, r)
    return path


@lru_cache(maxsize=1)
def pill_clip_path() -> QPainterPath:
    return rounded_rect_path(0.0, 0.0, float(PILL_W), float(PILL_H), float(CLIP_RADIUS))


@lru_cache(maxsize=1)
def pill_body_path() -> QPainterPath:
    return rounded_rect_path(
        0.5, 0.5, float(PILL_W - 1), float(PILL_H - 1), float(PILL_RADIUS)
    )


@lru_cache(maxsize=1)
def done_outline_path() -> QPainterPath:
    x = DONE_INSET
    y = DONE_INSET
    w = float(PILL_W) - 2.0 * DONE_INSET
    h = float(PILL_H) - 2.0 * DONE_INSET
    r = DONE_RADIUS
    d = 2.0 * r

    path = QPainterPath()
    path.moveTo(x + r, y)
    path.lineTo(x + w - r, y)
    path.arcTo(QRectF(x + w - d, y, d, d), 90.0, -90.0)
    path.lineTo(x + w, y + h - r)
    path.arcTo(QRectF(x + w - d, y + h - d, d, d), 0.0, -90.0)
    path.lineTo(x + r, y + h)
    path.arcTo(QRectF(x, y + h - d, d, d), 270.0, -90.0)
    path.lineTo(x, y + r)
    path.arcTo(QRectF(x, y, d, d), 180.0, -90.0)
    return path


def polyline_prefix(points: list[tuple[float, float]], fraction: float) -> QPainterPath:
    path = QPainterPath()
    frac = clamp(fraction)
    if len(points) < 2 or frac <= 0.0:
        return path

    seg_lengths: list[float] = []
    total = 0.0
    for i in range(len(points) - 1):
        dx = points[i + 1][0] - points[i][0]
        dy = points[i + 1][1] - points[i][1]
        length = math.hypot(dx, dy)
        seg_lengths.append(length)
        total += length

    if total <= 0.0:
        return path

    target = total * frac
    acc = 0.0
    path.moveTo(QPointF(points[0][0], points[0][1]))
    for i, seg_len in enumerate(seg_lengths):
        p0 = points[i]
        p1 = points[i + 1]
        if acc + seg_len <= target:
            path.lineTo(QPointF(p1[0], p1[1]))
            acc += seg_len
        else:
            rem = (target - acc) / max(seg_len, 1e-9)
            path.lineTo(QPointF(lerp(p0[0], p1[0], rem), lerp(p0[1], p1[1], rem)))
            break
    return path
