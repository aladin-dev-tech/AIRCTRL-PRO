"""Centralized configuration constants for AIRCTRL Pro."""

from pathlib import Path
from typing import Tuple

# Paths
BASE_DIR: Path = Path(__file__).resolve().parent.parent
MODELS_DIR: Path = BASE_DIR / "models"
HAND_MODEL_PATH: Path = MODELS_DIR / "hand_landmarker.task"
HAND_MODEL_URL: str = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# Operating Modes
MODE_MOUSE: str = "Mouse"
MODE_VOLUME: str = "Volume"
MODE_CANVAS: str = "Canvas"
MODES: Tuple[str, ...] = (MODE_MOUSE, MODE_VOLUME, MODE_CANVAS)
DEFAULT_MODE: str = MODE_MOUSE

# Camera settings (kept at 640x480 for low CPU/RAM usage on 8 GB laptops)
CAMERA_INDEX: int = 0
FRAME_WIDTH: int = 640
FRAME_HEIGHT: int = 480
CAMERA_FPS: int = 30

# Active Region of Interest (ROI) margins in pixels on a 640x480 frame
# Slightly larger bottom margin makes reaching the taskbar comfortable.
ROI_MARGIN_X: int = 90
ROI_MARGIN_TOP: int = 65
ROI_MARGIN_BOTTOM: int = 115

# MediaPipe hand tracking settings
MAX_NUM_HANDS: int = 1
MIN_DETECTION_CONFIDENCE: float = 0.7
MIN_TRACKING_CONFIDENCE: float = 0.6
MIN_PRESENCE_CONFIDENCE: float = 0.6

# Cursor mapping & EMA smoothing
# Lower alpha = smoother (more lag), higher alpha = faster (more jitter).
EMA_ALPHA: float = 0.25
EMA_ALPHA_MIN: float = 0.05
EMA_ALPHA_MAX: float = 0.80

CURSOR_SENSITIVITY: float = 1.15
SENSITIVITY_MIN: float = 0.50
SENSITIVITY_MAX: float = 2.00

DEAD_ZONE_PX: float = 2.0
SCREEN_SAFE_MARGIN_PX: int = 2

# Pinch thresholds (pixels on 640x480 frame) with release hysteresis
LEFT_PINCH_THRESHOLD: float = 34.0
LEFT_PINCH_RELEASE_THRESHOLD: float = 48.0

RIGHT_PINCH_THRESHOLD: float = 32.0
RIGHT_PINCH_RELEASE_THRESHOLD: float = 46.0

# Cooldowns (seconds)
CLICK_COOLDOWN_SEC: float = 0.40
RIGHT_CLICK_COOLDOWN_SEC: float = 0.55

# Scroll settings
SCROLL_SENSITIVITY: float = 0.65
SCROLL_SENSITIVITY_MIN: float = 0.20
SCROLL_SENSITIVITY_MAX: float = 2.00
SCROLL_DEAD_ZONE_PX: float = 3.5
SCROLL_COOLDOWN_SEC: float = 0.025
SCROLL_MAX_STEP: int = 12

# Volume Mode settings (thumb-index pinch distance in pixels on 640x480 frame)
VOLUME_MIN_PINCH_PX: float = 24.0
VOLUME_MAX_PINCH_PX: float = 185.0
VOLUME_SMOOTHING_ALPHA: float = 0.28
VOLUME_SMOOTHING_MIN: float = 0.08
VOLUME_SMOOTHING_MAX: float = 0.80
VOLUME_DEAD_ZONE_PCT: float = 1.0
VOLUME_UPDATE_COOLDOWN_SEC: float = 0.03
VOLUME_DEFAULT_PERCENT: int = 50

# Air Canvas Mode settings
CANVAS_WINDOW_TITLE: str = "AIRCTRL Pro — Air Canvas"
CANVAS_WINDOW_WIDTH: int = 720
CANVAS_WINDOW_HEIGHT: int = 560
CANVAS_BRUSH_THICKNESS: int = 6
CANVAS_BRUSH_MIN: int = 2
CANVAS_BRUSH_MAX: int = 24
CANVAS_SMOOTHING_ALPHA: float = 0.35
CANVAS_LIFT_PINCH_THRESHOLD: float = 38.0
CANVAS_LIFT_RELEASE_THRESHOLD: float = 52.0
CANVAS_OVERLAY_ALPHA: float = 0.90
CANVAS_BG_BGR: Tuple[int, int, int] = (24, 18, 13)  # Matches dark theme (#0d1117)
CANVAS_DEFAULT_COLOR: str = "#22d3ee"
CANVAS_COLORS: Tuple[Tuple[str, str], ...] = (
    ("Cyan", "#22d3ee"),
    ("Emerald", "#10b981"),
    ("Rose", "#f43f5e"),
    ("Amber", "#f59e0b"),
    ("Violet", "#a78bfa"),
    ("White", "#f8fafc"),
)

# UI / Theme settings
APP_TITLE: str = "AIRCTRL Pro — Touchless AI Control"
WINDOW_WIDTH: int = 1060
WINDOW_HEIGHT: int = 670
UI_REFRESH_MS: int = 16  # ~60 Hz UI poll cap without blocking CV loop

COLOR_BG: str = "#0d1117"
COLOR_PANEL: str = "#161b22"
COLOR_CARD: str = "#1f2633"
COLOR_BORDER: str = "#30363d"
COLOR_TEXT: str = "#e6edf3"
COLOR_MUTED: str = "#8b949e"
COLOR_ACCENT: str = "#22d3ee"
COLOR_ACTIVE: str = "#10b981"
COLOR_PAUSED: str = "#f59e0b"
COLOR_ERROR: str = "#f43f5e"
COLOR_IDLE: str = "#64748b"
COLOR_CANVAS_ACCENT: str = "#a78bfa"
