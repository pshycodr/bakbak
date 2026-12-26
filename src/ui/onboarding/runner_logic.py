import random
from collections.abc import Callable

from ui.onboarding.constants.game import (
    BANNER_DURATION_S,
    BASE_SPEED,
    FAST_DROP_VELOCITY,
    FLY_HIT_HI,
    FLY_HIT_LO,
    FLY_WIDTH,
    GAME_LEVELS,
    GAME_WIDTH,
    GEM_CULL_X,
    GEM_HEIGHT_HIGH,
    GEM_HEIGHT_LOW,
    GEM_HIT_HI_PAD,
    GEM_HIT_LEFT,
    GEM_HIT_LO_PAD,
    GEM_HIT_RIGHT,
    GEM_SCORE_BONUS,
    GRAVITY,
    HIT_MARGIN,
    JUMP_VELOCITY_FIRST,
    JUMP_VELOCITY_SECOND,
    LOW_HIT_HI,
    LOW_HIT_LO,
    LOW_MIN_WIDTH,
    MAX_LIVES,
    MAX_SPEED,
    OBSTACLE_CULL_X,
    OBSTACLE_PAD_X,
    PLAYER_DUCK_HEIGHT,
    PLAYER_HIT_LEFT,
    PLAYER_HIT_RIGHT,
    PLAYER_STAND_HEIGHT,
    POINTS_PER_LEVEL,
    SAFE_DURATION_S,
    SPAWN_OFFSET_X,
    SPEED_PER_POINT,
    SPELL_WORD,
    TALL_HIT_HI,
    TALL_HIT_LO,
    TALL_MIN_WIDTH,
)
from ui.onboarding.types.models import GameLevel, Gem, Obstacle, ObstacleKind

MeasureFn = Callable[[str], float]


def _default_measure(word: str) -> float:
    return float(len(word) * 14)


class RunnerGame:
    def __init__(
        self,
        *,
        rng: Callable[[], float] | None = None,
        measure_text: MeasureFn | None = None,
        best_score: int = 0,
    ) -> None:
        self._rng = rng if rng is not None else random.random
        self._measure = measure_text if measure_text is not None else _default_measure
        self.best = best_score
        self.paused = False
        self.ground_offset = 0.0
        self.y = 0.0
        self.velocity = 0.0
        self.jumps = 0
        self.ducking = False
        self.score = 0
        self.lives = MAX_LIVES
        self.speed = BASE_SPEED
        self.level = 0
        self.next_spawn = 1.0
        self.safe_time = 0.0
        self.banner_time = BANNER_DURATION_S
        self.spell = 0
        self.over = False
        self.obstacles: list[Obstacle] = []
        self.gems: list[Gem] = []

    def reset(self) -> None:
        self.y = 0.0
        self.velocity = 0.0
        self.jumps = 0
        self.ducking = False
        self.score = 0
        self.lives = MAX_LIVES
        self.speed = BASE_SPEED
        self.level = 0
        self.next_spawn = 1.0
        self.safe_time = 0.0
        self.banner_time = BANNER_DURATION_S
        self.spell = 0
        self.over = False
        self.obstacles = []
        self.gems = []

    def current_level(self) -> GameLevel:
        return GAME_LEVELS[self.level % len(GAME_LEVELS)]

    def player_height(self) -> float:
        return (
            PLAYER_DUCK_HEIGHT
            if (self.ducking and self.y == 0.0)
            else PLAYER_STAND_HEIGHT
        )

    def set_duck(self, *, is_down: bool) -> None:
        self.ducking = is_down
        if is_down and self.y > 0.0:
            self.velocity = min(self.velocity, FAST_DROP_VELOCITY)

    def down(self, key: str) -> None:
        if self.paused:
            return
        if key == "ArrowDown":
            self.set_duck(is_down=True)
            return
        if key not in ("Space", "ArrowUp"):
            return
        if self.over:
            self.reset()
            return
        if self.jumps < 2:
            self.velocity = JUMP_VELOCITY_SECOND if self.jumps else JUMP_VELOCITY_FIRST
            self.jumps += 1

    def up(self, key: str) -> None:
        if key == "ArrowDown":
            self.set_duck(is_down=False)

    def step(self, dt: float) -> None:
        if self.paused or self.over:
            return
        self.banner_time -= dt
        self.safe_time -= dt
        self.next_spawn -= dt
        self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_PER_POINT)
        self.ground_offset = (self.ground_offset + self.speed * dt) % 60.0
        new_level = self.score // POINTS_PER_LEVEL
        if new_level != self.level:
            self.level = new_level
            self.banner_time = BANNER_DURATION_S
        if self.next_spawn < 0.0:
            self._spawn()
        self.velocity -= GRAVITY * dt
        self.y = max(0.0, self.y + self.velocity * dt)
        if self.y == 0.0:
            self.velocity = 0.0
            self.jumps = 0
        height = self.player_height()
        top = self.y + height
        self._update_obstacles(dt, top)
        self._update_gems(dt, height)

    def _spawn(self) -> None:
        kind = self._pick_obstacle_kind()
        words = self.current_level().words
        word = words[int(self._rng() * len(words)) % len(words)]
        text_w = self._measure(word)
        if kind == "fly":
            width = FLY_WIDTH
        elif kind == "tall":
            width = max(TALL_MIN_WIDTH, text_w + OBSTACLE_PAD_X)
        else:
            width = max(LOW_MIN_WIDTH, text_w + OBSTACLE_PAD_X)
        spawn_x = float(GAME_WIDTH) + SPAWN_OFFSET_X
        self.obstacles.append(Obstacle(x=spawn_x, kind=kind, word=word, width=width))
        if kind == "tall":
            self.next_spawn = 1.2 + self._rng() * 0.3
        else:
            self.next_spawn = max(0.68, 1.05 - self.level * 0.07) + self._rng() * 0.4
        if self._rng() < 0.45:
            gem_h = GEM_HEIGHT_LOW if self._rng() < 0.5 else GEM_HEIGHT_HIGH
            gem_x = spawn_x + self.speed * self.next_spawn * 0.55
            self.gems.append(Gem(x=gem_x, height=gem_h))

    def _pick_obstacle_kind(self) -> ObstacleKind:
        roll = self._rng()
        if self.level < 1:
            return "low" if roll < 0.75 else "fly"
        if roll < 0.45:
            return "low"
        if roll < 0.72:
            return "fly"
        return "tall"

    def _update_obstacles(self, dt: float, top: float) -> None:
        kept: list[Obstacle] = []
        for obs in self.obstacles:
            obs.x -= self.speed * dt
            lo, hi = _obstacle_vertical_range(obs.kind)
            is_overlap_x = (
                obs.x < PLAYER_HIT_RIGHT and obs.x + obs.width > PLAYER_HIT_LEFT
            )
            is_overlap_y = self.y < hi - HIT_MARGIN and top > lo + HIT_MARGIN
            if self.safe_time <= 0.0 and is_overlap_x and is_overlap_y:
                self.lives -= 1
                self.safe_time = SAFE_DURATION_S
                if self.lives <= 0:
                    self.over = True
                    self.best = max(self.best, self.score)
            if not obs.passed and obs.x + obs.width < PLAYER_HIT_LEFT:
                obs.passed = True
                self.score += 1
            if obs.x > OBSTACLE_CULL_X:
                kept.append(obs)
        self.obstacles = kept

    def _update_gems(self, dt: float, height: float) -> None:
        kept: list[Gem] = []
        for gem in self.gems:
            gem.x -= self.speed * dt
            is_hit_x = GEM_HIT_LEFT < gem.x < GEM_HIT_RIGHT
            is_hit_y = (
                self.y - GEM_HIT_LO_PAD < gem.height < self.y + height + GEM_HIT_HI_PAD
            )
            if is_hit_x and is_hit_y:
                self.score += GEM_SCORE_BONUS
                self.spell += 1
                if self.spell >= len(SPELL_WORD):
                    self.spell = 0
                    self.lives = min(MAX_LIVES, self.lives + 1)
                continue
            if gem.x > GEM_CULL_X:
                kept.append(gem)
        self.gems = kept


def _obstacle_vertical_range(kind: ObstacleKind) -> tuple[float, float]:
    if kind == "low":
        return LOW_HIT_LO, LOW_HIT_HI
    if kind == "tall":
        return TALL_HIT_LO, TALL_HIT_HI
    return FLY_HIT_LO, FLY_HIT_HI
