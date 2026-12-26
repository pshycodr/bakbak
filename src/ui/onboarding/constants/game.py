from ui.onboarding.constants.tokens import (
    COLOR_PALE,
    COLOR_PALE_ALT,
    COLOR_WHITE,
)
from ui.onboarding.types.models import GameLevel

GAME_WIDTH = 896
GAME_HEIGHT = 376
GROUND_Y = GAME_HEIGHT - 44

PLAYER_CENTER_X = 152.0
PLAYER_HIT_LEFT = 128.0
PLAYER_HIT_RIGHT = 176.0
PLAYER_STAND_HEIGHT = 78.0
PLAYER_DUCK_HEIGHT = 40.0
PLAYER_MASCOT_SIZE = 110.0

GRAVITY = 2100.0
JUMP_VELOCITY_FIRST = 700.0
JUMP_VELOCITY_SECOND = 600.0
FAST_DROP_VELOCITY = -700.0

BASE_SPEED = 360.0
MAX_SPEED = 720.0
SPEED_PER_POINT = 7.0
SAFE_DURATION_S = 1.4
BANNER_DURATION_S = 2.0
MAX_LIVES = 3
POINTS_PER_LEVEL = 8
MAX_DT_S = 0.05
FRAME_INTERVAL_MS = 16

LOW_HIT_LO = 0.0
LOW_HIT_HI = 46.0
TALL_HIT_LO = 0.0
TALL_HIT_HI = 122.0
FLY_HIT_LO = 52.0
FLY_HIT_HI = 104.0
HIT_MARGIN = 6.0

FLY_WIDTH = 86.0
LOW_MIN_WIDTH = 58.0
TALL_MIN_WIDTH = 54.0
OBSTACLE_PAD_X = 22.0
SPAWN_OFFSET_X = 30.0
OBSTACLE_CULL_X = -120.0
GEM_CULL_X = -40.0
GEM_HIT_LEFT = 120.0
GEM_HIT_RIGHT = 190.0
GEM_HIT_LO_PAD = 10.0
GEM_HIT_HI_PAD = 14.0
GEM_SIZE = 34.0
GEM_HEIGHT_LOW = 40.0
GEM_HEIGHT_HIGH = 130.0
GEM_SCORE_BONUS = 2
SPELL_WORD: tuple[str, ...] = ("ब", "क", "ब", "क")

GAME_LEVELS: tuple[GameLevel, ...] = (
    GameLevel("Hindi", ("क", "म", "हाँ", "ना"), COLOR_WHITE),
    GameLevel("Bengali", ("অ", "ক", "হ্যাঁ", "না"), COLOR_PALE),
    GameLevel("Tamil", ("அ", "க", "ஆம்", "நா"), COLOR_PALE_ALT),
    GameLevel("Telugu", ("అ", "క", "సరే", "మా"), COLOR_WHITE),
    GameLevel("Gujarati", ("અ", "ક", "હા", "ના"), COLOR_PALE),
    GameLevel("Kannada", ("ಅ", "ಕ", "ಹೌದು", "ನಾ"), COLOR_PALE_ALT),
    GameLevel("Malayalam", ("അ", "ക", "അതെ", "നീ"), COLOR_WHITE),
    GameLevel("Punjabi", ("ਅ", "ਕ", "ਹਾਂ", "ਨਾ"), COLOR_PALE),
)
