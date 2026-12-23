"""Thread-safe Air Canvas drawing buffer with EMA smoothing and overlay helpers."""

from __future__ import annotations

import threading
from typing import Optional, Tuple

import cv2
import numpy as np

from src import config

Point = Tuple[int, int]
BGRColor = Tuple[int, int, int]


def hex_to_bgr(hex_color: str, fallback: BGRColor = (238, 211, 34)) -> BGRColor:
    """Convert a ``#RRGGBB`` hex color string to an OpenCV ``(B, G, R)`` tuple."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        return fallback
    try:
        r = int(cleaned[0:2], 16)
        g = int(cleaned[2:4], 16)
        b = int(cleaned[4:6], 16)
        return (b, g, r)
    except ValueError:
        return fallback


class AirCanvas:
    """Stores smooth finger-drawn strokes and renders camera/window overlays."""

    def __init__(
        self,
        width: int = config.FRAME_WIDTH,
        height: int = config.FRAME_HEIGHT,
        color_hex: str = config.CANVAS_DEFAULT_COLOR,
        thickness: int = config.CANVAS_BRUSH_THICKNESS,
        smoothing_alpha: float = config.CANVAS_SMOOTHING_ALPHA,
        overlay_alpha: float = config.CANVAS_OVERLAY_ALPHA,
        bg_bgr: BGRColor = config.CANVAS_BG_BGR,
    ) -> None:
        self.width = int(width)
        self.height = int(height)
        self._bg_bgr = bg_bgr
        self._overlay_alpha = max(0.1, min(1.0, float(overlay_alpha)))
        self._smoothing_alpha = max(0.05, min(1.0, float(smoothing_alpha)))

        self._lock = threading.Lock()
        self._canvas = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        self._mask = np.zeros((self.height, self.width), dtype=np.uint8)

        self._color_hex: str = color_hex
        self._color_bgr: BGRColor = hex_to_bgr(color_hex)
        self._thickness: int = max(config.CANVAS_BRUSH_MIN, min(config.CANVAS_BRUSH_MAX, int(thickness)))

        self._smooth_pt: Optional[Tuple[float, float]] = None
        self._prev_pt: Optional[Point] = None
        self._version: int = 0

    @property
    def color_hex(self) -> str:
        with self._lock:
            return self._color_hex

    @property
    def color_bgr(self) -> BGRColor:
        with self._lock:
            return self._color_bgr

    @property
    def thickness(self) -> int:
        with self._lock:
            return self._thickness

    @property
    def version(self) -> int:
        with self._lock:
            return self._version

    def set_color(self, hex_color: str) -> None:
        """Update brush color safely from the UI thread."""
        bgr = hex_to_bgr(hex_color, fallback=self.color_bgr)
        with self._lock:
            self._color_hex = hex_color
            self._color_bgr = bgr

    def set_thickness(self, thickness: int) -> None:
        """Update brush thickness safely from the UI thread."""
        clamped = max(config.CANVAS_BRUSH_MIN, min(config.CANVAS_BRUSH_MAX, int(round(thickness))))
        with self._lock:
            self._thickness = clamped

    def clear(self) -> None:
        """Erase all strokes and lift the pen."""
        with self._lock:
            self._canvas.fill(0)
            self._mask.fill(0)
            self._smooth_pt = None
            self._prev_pt = None
            self._version += 1

    def lift_pen(self) -> None:
        """Break the active stroke so the next touch starts cleanly."""
        with self._lock:
            self._smooth_pt = None
            self._prev_pt = None

    def draw_to(self, x: int, y: int) -> Point:
        """Extend the active stroke smoothly to pixel coordinate ``(x, y)``."""
        cx = float(max(0, min(self.width - 1, x)))
        cy = float(max(0, min(self.height - 1, y)))

        with self._lock:
            if self._smooth_pt is None:
                self._smooth_pt = (cx, cy)
            else:
                a = self._smoothing_alpha
                self._smooth_pt = (
                    a * cx + (1.0 - a) * self._smooth_pt[0],
                    a * cy + (1.0 - a) * self._smooth_pt[1],
                )

            pt = (int(round(self._smooth_pt[0])), int(round(self._smooth_pt[1])))
            color = self._color_bgr
            thick = self._thickness

            if self._prev_pt is None:
                cv2.circle(self._canvas, pt, max(1, thick // 2), color, -1, cv2.LINE_AA)
                cv2.circle(self._mask, pt, max(1, thick // 2), 255, -1, cv2.LINE_AA)
            else:
                cv2.line(self._canvas, self._prev_pt, pt, color, thick, cv2.LINE_AA)
                cv2.line(self._mask, self._prev_pt, pt, 255, thick, cv2.LINE_AA)

            self._prev_pt = pt
            self._version += 1
            return pt

    def _draw_cursor(
        self,
        img_bgr: np.ndarray,
        cursor_pos: Point,
        drawing: bool,
        color_bgr: BGRColor,
        thick: int,
    ) -> None:
        """Render a clear pen nib indicator (filled when drawing, hollow when lifted)."""
        radius = max(5, thick // 2 + 3)
        if drawing:
            cv2.circle(img_bgr, cursor_pos, radius, color_bgr, -1, cv2.LINE_AA)
            cv2.circle(img_bgr, cursor_pos, radius + 2, (255, 255, 255), 1, cv2.LINE_AA)
        else:
            cv2.circle(img_bgr, cursor_pos, radius + 1, (11, 158, 245), 2, cv2.LINE_AA)
            cv2.circle(img_bgr, cursor_pos, 2, (255, 255, 255), -1, cv2.LINE_AA)

    def overlay_on_frame(
        self,
        frame_bgr: np.ndarray,
        cursor_pos: Optional[Point] = None,
        drawing: bool = False,
    ) -> np.ndarray:
        """Blend drawn strokes onto a BGR camera frame and return it."""
        with self._lock:
            has_pixels = bool(np.any(self._mask))
            if has_pixels:
                alpha = self._overlay_alpha
                blended = cv2.addWeighted(frame_bgr, 1.0 - alpha, self._canvas, alpha, 0.0)
                active = self._mask > 0
                frame_bgr[active] = blended[active]
            color_bgr = self._color_bgr
            thick = self._thickness

        if cursor_pos is not None:
            self._draw_cursor(frame_bgr, cursor_pos, drawing, color_bgr, thick)
        return frame_bgr

    def get_canvas_rgb(
        self,
        cursor_pos: Optional[Point] = None,
        drawing: bool = False,
    ) -> np.ndarray:
        """Return an RGB image of the standalone dark Air Canvas with optional cursor."""
        out = np.full((self.height, self.width, 3), self._bg_bgr, dtype=np.uint8)

        with self._lock:
            active = self._mask > 0
            if np.any(active):
                out[active] = self._canvas[active]
            color_bgr = self._color_bgr
            thick = self._thickness

        if cursor_pos is not None:
            self._draw_cursor(out, cursor_pos, drawing, color_bgr, thick)

        return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
