from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QKeyEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QWidget

from ui.onboarding.constants.game import (
    FRAME_INTERVAL_MS,
    GAME_HEIGHT,
    GAME_WIDTH,
    GEM_SIZE,
    GROUND_Y,
    MAX_DT_S,
    MAX_LIVES,
    PLAYER_CENTER_X,
    PLAYER_MASCOT_SIZE,
    SPELL_WORD,
)
from ui.onboarding.constants.tokens import (
    COLOR_ERROR,
    COLOR_FOREST,
    COLOR_INK,
    COLOR_LIME,
    COLOR_MUTED,
    COLOR_UM_PINK,
    COLOR_WHITE,
)
from ui.onboarding.runner_logic import RunnerGame
from ui.onboarding.utils.fonts import script_font
from ui.onboarding.widgets.mascot import draw_mascot_eyes, get_outlined_mascot


def _draw_round_rect(
    painter: QPainter,
    rect: QRectF,
    radius: float,
    fill: str,
) -> None:
    painter.setBrush(QColor(fill))
    painter.setPen(QPen(QColor(COLOR_INK), 2.5))
    painter.drawRoundedRect(rect, radius, radius)


def _draw_centered_text(
    painter: QPainter,
    text: str,
    x: float,
    y: float,
    size: int,
    color: str,
    align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignHCenter,
) -> None:
    font = script_font("devanagari", size, QFont.Weight.ExtraBold)
    painter.setFont(font)
    painter.setPen(QColor(color))
    width = 560.0
    if align == Qt.AlignmentFlag.AlignLeft:
        rect = QRectF(x, y - size, width, size * 2.0)
    elif align == Qt.AlignmentFlag.AlignRight:
        rect = QRectF(x - width, y - size, width, size * 2.0)
    else:
        rect = QRectF(x - width / 2.0, y - size, width, size * 2.0)
    painter.drawText(rect, align | Qt.AlignmentFlag.AlignVCenter, text)


class RunnerView(QWidget):
    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        best_score: int = 0,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(GAME_WIDTH, GAME_HEIGHT)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        measure_font = script_font("devanagari", 22, QFont.Weight.ExtraBold)
        metrics = QFontMetrics(measure_font)
        self.game = RunnerGame(
            measure_text=lambda word: float(metrics.horizontalAdvance(word)),
            best_score=best_score,
        )
        self._elapsed = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(FRAME_INTERVAL_MS)
        self._timer.timeout.connect(self._on_tick)

    def start(self) -> None:
        self._elapsed.start()
        if not self._timer.isActive():
            self._timer.start()
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def stop(self) -> None:
        self._timer.stop()

    def set_paused(self, *, is_paused: bool) -> None:
        self.game.paused = is_paused
        if not is_paused:
            self._elapsed.restart()
        self.update()

    def best_score(self) -> int:
        return self.game.best

    def hideEvent(self, event) -> None:
        self.stop()
        super().hideEvent(event)

    def _on_tick(self) -> None:
        if not self._elapsed.isValid():
            self._elapsed.start()
            return
        dt = min(MAX_DT_S, self._elapsed.restart() / 1000.0)
        self.game.step(dt)
        self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.isAutoRepeat():
            return
        key = event.key()
        if key == Qt.Key.Key_Space:
            self.game.down("Space")
            event.accept()
            return
        if key == Qt.Key.Key_Up:
            self.game.down("ArrowUp")
            event.accept()
            return
        if key == Qt.Key.Key_Down:
            self.game.down("ArrowDown")
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.isAutoRepeat():
            return
        if event.key() == Qt.Key.Key_Down:
            self.game.up("ArrowDown")
            event.accept()
            return
        super().keyReleaseEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(
            QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0), 21.0, 21.0
        )
        painter.setClipPath(clip)
        painter.fillRect(self.rect(), QColor(COLOR_WHITE))
        self._paint_ground(painter)
        self._paint_obstacles(painter)
        self._paint_gems(painter)
        self._paint_player(painter)
        self._paint_hud(painter)
        if self.game.over:
            self._paint_game_over(painter)
        painter.setClipping(False)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(6, 22, 42, 36), 2.0))
        painter.drawPath(clip)

    def _paint_ground(self, painter: QPainter) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(COLOR_INK))
        painter.drawRect(QRectF(0.0, float(GROUND_Y), float(GAME_WIDTH), 3.0))
        painter.setBrush(QColor(6, 22, 42, 56))
        pos = -self.game.ground_offset
        while pos < GAME_WIDTH:
            painter.drawRect(QRectF(pos, float(GROUND_Y + 14), 24.0, 4.0))
            pos += 60.0

    def _paint_obstacles(self, painter: QPainter) -> None:
        fill = self.game.current_level().tile_fill
        for obs in self.game.obstacles:
            if obs.kind == "fly":
                rect = QRectF(obs.x, float(GROUND_Y - 104), obs.width, 52.0)
                _draw_round_rect(painter, rect, 26.0, COLOR_UM_PINK)
                _draw_centered_text(
                    painter,
                    "um\u2026",
                    obs.x + obs.width / 2.0,
                    float(GROUND_Y - 77),
                    22,
                    COLOR_INK,
                )
            elif obs.kind == "low":
                rect = QRectF(obs.x, float(GROUND_Y - 48), obs.width, 46.0)
                _draw_round_rect(painter, rect, 11.0, fill)
                _draw_centered_text(
                    painter,
                    obs.word,
                    obs.x + obs.width / 2.0,
                    float(GROUND_Y - 24),
                    22,
                    COLOR_INK,
                )
            else:
                for tier in (0, 1):
                    top_y = float(GROUND_Y - 62 - tier * 60)
                    tier_fill = COLOR_LIME if tier == 1 else fill
                    rect = QRectF(obs.x, top_y, obs.width, 58.0)
                    _draw_round_rect(painter, rect, 11.0, tier_fill)
                    _draw_centered_text(
                        painter,
                        obs.word,
                        obs.x + obs.width / 2.0,
                        float(GROUND_Y - 32 - tier * 60),
                        22,
                        COLOR_INK,
                    )

    def _paint_gems(self, painter: QPainter) -> None:
        next_char = SPELL_WORD[self.game.spell % len(SPELL_WORD)]
        half = GEM_SIZE / 2.0
        for gem in self.game.gems:
            rect = QRectF(
                gem.x - half,
                float(GROUND_Y) - gem.height - GEM_SIZE,
                GEM_SIZE,
                GEM_SIZE,
            )
            _draw_round_rect(painter, rect, half, COLOR_LIME)
            _draw_centered_text(
                painter,
                next_char,
                gem.x,
                float(GROUND_Y) - gem.height - 16.0,
                19,
                COLOR_INK,
            )

    def _paint_player(self, painter: QPainter) -> None:
        if self.game.safe_time > 0.0 and int(self.game.safe_time * 10.0) % 2 == 0:
            return
        pix = get_outlined_mascot(int(PLAYER_MASCOT_SIZE), include_shadow=False)
        if pix.isNull():
            return
        painter.save()
        is_duck = self.game.ducking and self.game.y == 0.0
        painter.translate(PLAYER_CENTER_X, float(GROUND_Y) - self.game.y)
        painter.scale(1.12 if is_duck else 1.0, 0.55 if is_duck else 1.0)
        local_x = -0.36 * PLAYER_MASCOT_SIZE
        local_y = -42.0 - 0.54 * PLAYER_MASCOT_SIZE
        painter.drawPixmap(QPointF(local_x - 4.0, local_y - 4.0), pix)
        draw_mascot_eyes(
            painter,
            QPointF(local_x, local_y),
            PLAYER_MASCOT_SIZE,
            is_happy=(self.game.y > 0.0),
        )
        painter.restore()

    def _paint_hud(self, painter: QPainter) -> None:
        level_info = self.game.current_level()
        _draw_centered_text(
            painter,
            f"Score {self.game.score}",
            16.0,
            26.0,
            28,
            COLOR_INK,
            Qt.AlignmentFlag.AlignLeft,
        )
        _draw_centered_text(
            painter,
            f"Best {max(self.game.best, self.game.score)}",
            16.0,
            56.0,
            16,
            COLOR_MUTED,
            Qt.AlignmentFlag.AlignLeft,
        )
        hearts = "\u2665" * self.game.lives + "\u2661" * (MAX_LIVES - self.game.lives)
        _draw_centered_text(
            painter,
            hearts,
            float(GAME_WIDTH - 16),
            26.0,
            28,
            COLOR_ERROR,
            Qt.AlignmentFlag.AlignRight,
        )
        _draw_centered_text(
            painter,
            f"Level {self.game.level + 1} \u00b7 {level_info.name}",
            GAME_WIDTH / 2.0,
            26.0,
            20,
            COLOR_FOREST,
        )
        progress_chars = " ".join(
            ch if idx < self.game.spell else "_" for idx, ch in enumerate(SPELL_WORD)
        )
        _draw_centered_text(
            painter,
            f"Collect \u092c \u0915 \u092c \u0915 for a life: {progress_chars}",
            float(GAME_WIDTH - 16),
            56.0,
            16,
            COLOR_MUTED,
            Qt.AlignmentFlag.AlignRight,
        )
        if self.game.banner_time > 0.0 and not self.game.over and self.game.level > 0:
            _draw_centered_text(
                painter,
                f"{level_info.name} level. Faster now!",
                GAME_WIDTH / 2.0,
                100.0,
                28,
                COLOR_FOREST,
            )

    def _paint_game_over(self, painter: QPainter) -> None:
        box = QRectF(GAME_WIDTH / 2.0 - 190.0, 110.0, 380.0, 140.0)
        _draw_round_rect(painter, box, 22.0, COLOR_WHITE)
        _draw_centered_text(
            painter,
            f"Out of breath! Score {self.game.score}",
            GAME_WIDTH / 2.0,
            155.0,
            28,
            COLOR_INK,
        )
        _draw_centered_text(
            painter,
            "Press Space or Jump to run again",
            GAME_WIDTH / 2.0,
            205.0,
            18,
            COLOR_MUTED,
        )
