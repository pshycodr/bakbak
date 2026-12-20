import math
from dataclasses import dataclass

from PySide6.QtGui import QPainter

from ui.pill.constants import SPARK_ANGLE_A, SPARK_ANGLE_B
from ui.pill.draw.shadow import draw_shadow
from ui.pill.draw.sparks import draw_spark
from ui.pill.easing import back, clamp
from ui.pill.handsfree.constants import (
    BOB_AMPLITUDE_Y,
    BOB_OMEGA,
    BOB_RAMP_SECONDS,
    BOB_RAMP_START_SECONDS,
    JUMP_DURATION_SECONDS,
    JUMP_OFFSET_Y,
    JUMP_SQUASH_X,
    JUMP_STRETCH_Y,
    LIFT_GLOW,
    LIFT_OFFSET_Y,
    SHADOW_BASE_RX,
    SHADOW_BOB_RX,
    SHADOW_LIFT_RX,
    SHADOW_MIN_RX,
    SHADOW_RY_RATIO,
    SHADOW_X,
    SHADOW_Y,
    SPARK_DELAY_SECONDS,
    SPARK_FADE_SECONDS,
    SPARK_FADE_START_SECONDS,
    SPARK_GROW_SECONDS,
    SPARK_ONE_LEN,
    SPARK_ONE_X,
    SPARK_ONE_Y,
    SPARK_TWO_LEN,
    SPARK_TWO_X,
    SPARK_TWO_Y,
)
from ui.pill.theme import PillTheme


@dataclass(frozen=True)
class MascotModifiers:
    dy: float = 0.0
    sx: float = 1.0
    sy: float = 1.0
    glow: float = 0.0


def lift_off_modifiers(
    enter_seconds: float,
    amount: float,
    clock_seconds: float,
) -> MascotModifiers:
    jump = (
        math.sin(enter_seconds / JUMP_DURATION_SECONDS * math.pi)
        if 0.0 <= enter_seconds < JUMP_DURATION_SECONDS
        else 0.0
    )
    ramp = clamp((enter_seconds - BOB_RAMP_START_SECONDS) / BOB_RAMP_SECONDS)
    bob = math.sin(clock_seconds * BOB_OMEGA) * BOB_AMPLITUDE_Y * amount * ramp
    return MascotModifiers(
        dy=-LIFT_OFFSET_Y * amount - JUMP_OFFSET_Y * jump + bob,
        sx=1.0 - JUMP_SQUASH_X * jump,
        sy=1.0 + JUMP_STRETCH_Y * jump,
        glow=LIFT_GLOW * amount,
    )


def draw_lift_off_shadow(
    painter: QPainter,
    theme: PillTheme,
    enter_seconds: float,
    amount: float,
    clock_seconds: float,
) -> None:
    if amount <= 0.0:
        return
    ramp = clamp((enter_seconds - BOB_RAMP_START_SECONDS) / BOB_RAMP_SECONDS)
    bob = math.sin(clock_seconds * BOB_OMEGA) * amount * ramp
    rx = max(
        SHADOW_MIN_RX, SHADOW_BASE_RX - SHADOW_LIFT_RX * amount + SHADOW_BOB_RX * bob
    )
    draw_shadow(painter, theme, SHADOW_X, SHADOW_Y, rx, rx * SHADOW_RY_RATIO, amount)


def draw_lift_off_sparks(
    painter: QPainter,
    theme: PillTheme,
    enter_seconds: float,
) -> None:
    grow = back(clamp((enter_seconds - SPARK_DELAY_SECONDS) / SPARK_GROW_SECONDS))
    fade = 1.0 - clamp((enter_seconds - SPARK_FADE_START_SECONDS) / SPARK_FADE_SECONDS)
    if fade <= 0.0:
        return
    draw_spark(
        painter,
        SPARK_ONE_X,
        SPARK_ONE_Y,
        SPARK_ONE_LEN * grow,
        SPARK_ANGLE_A,
        theme.a3,
        fade,
    )
    draw_spark(
        painter,
        SPARK_TWO_X,
        SPARK_TWO_Y,
        SPARK_TWO_LEN * grow,
        SPARK_ANGLE_B,
        theme.a1,
        fade,
    )
