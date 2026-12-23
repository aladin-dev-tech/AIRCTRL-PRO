"""Thread-safe OS system volume controller using pycaw on Windows with safe fallback."""

from __future__ import annotations

import platform
import threading
import time
from typing import Any, Optional

from src import config

_IS_WINDOWS: bool = platform.system() == "Windows"

try:
    if _IS_WINDOWS:
        import comtypes
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        _PYCAW_IMPORT_OK = True
    else:
        comtypes = None  # type: ignore[assignment]
        CLSCTX_ALL = 0
        AudioUtilities = None  # type: ignore[assignment]
        IAudioEndpointVolume = None  # type: ignore[assignment]
        _PYCAW_IMPORT_OK = False
except Exception:
    comtypes = None  # type: ignore[assignment]
    CLSCTX_ALL = 0
    AudioUtilities = None  # type: ignore[assignment]
    IAudioEndpointVolume = None  # type: ignore[assignment]
    _PYCAW_IMPORT_OK = False


class VolumeController:
    """Maps thumb-index pinch distances to smooth real-time system volume.

    On Windows, COM must be initialized per thread that touches Core Audio.
    Call ``init_thread()`` once at the start of a worker thread and
    ``close_thread()`` in its ``finally`` block. If ``pycaw`` or an audio
    endpoint is unavailable, the controller degrades gracefully to a simulated
    in-memory percentage without raising exceptions.
    """

    def __init__(
        self,
        min_pinch_px: float = config.VOLUME_MIN_PINCH_PX,
        max_pinch_px: float = config.VOLUME_MAX_PINCH_PX,
        smoothing_alpha: float = config.VOLUME_SMOOTHING_ALPHA,
        dead_zone_pct: float = config.VOLUME_DEAD_ZONE_PCT,
        update_cooldown_sec: float = config.VOLUME_UPDATE_COOLDOWN_SEC,
    ) -> None:
        self._min_pinch_px = float(min_pinch_px)
        self._max_pinch_px = max(self._min_pinch_px + 10.0, float(max_pinch_px))
        self._smoothing_alpha = self._clamp(
            smoothing_alpha, config.VOLUME_SMOOTHING_MIN, config.VOLUME_SMOOTHING_MAX
        )
        self._dead_zone_pct = float(dead_zone_pct)
        self._update_cooldown_sec = float(update_cooldown_sec)

        self._lock = threading.Lock()
        self._thread_local = threading.local()

        self._backend_available: bool = False
        self._backend_name: str = "Simulated (fallback)"
        self._current_percent: int = config.VOLUME_DEFAULT_PERCENT
        self._smooth_percent: Optional[float] = None
        self._last_update_time: float = 0.0

        # Probe system audio once on the creating thread so UI shows real state immediately.
        self._probe_initial_volume()

    @staticmethod
    def _clamp(value: float, low: float, high: float) -> float:
        return max(low, min(high, value))

    def _create_endpoint(self) -> Any:
        """Obtain the Windows default speaker endpoint volume COM interface."""
        if not _PYCAW_IMPORT_OK or AudioUtilities is None:
            return None

        speakers = AudioUtilities.GetSpeakers()
        if speakers is None:
            return None

        # Newer pycaw exposes speakers.EndpointVolume directly
        endpoint = getattr(speakers, "EndpointVolume", None)
        if endpoint is not None:
            return endpoint

        # Legacy pycaw fallback via COM Activate()
        interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return interface.QueryInterface(IAudioEndpointVolume)

    def _probe_initial_volume(self) -> None:
        """Best-effort check for pycaw endpoint availability and initial volume."""
        if not _IS_WINDOWS:
            with self._lock:
                self._backend_available = False
                self._backend_name = "Simulated (non-Windows)"
            return

        if not _PYCAW_IMPORT_OK:
            with self._lock:
                self._backend_available = False
                self._backend_name = "Simulated (pycaw unavailable)"
            return

        if self.init_thread():
            try:
                endpoint = getattr(self._thread_local, "endpoint", None)
                if endpoint is not None:
                    scalar = float(endpoint.GetMasterVolumeLevelScalar())
                    pct = int(round(self._clamp(scalar * 100.0, 0.0, 100.0)))
                    with self._lock:
                        self._current_percent = pct
                        self._backend_available = True
                        self._backend_name = "Windows Audio (pycaw)"
            except Exception:
                with self._lock:
                    self._backend_available = False
                    self._backend_name = "Simulated (audio error)"
                self.close_thread()
        else:
            with self._lock:
                self._backend_available = False
                self._backend_name = "Simulated (no audio device)"

    def init_thread(self) -> bool:
        """Initialize COM and bind the audio endpoint on the current thread."""
        if not _PYCAW_IMPORT_OK or comtypes is None:
            return False

        if getattr(self._thread_local, "endpoint", None) is not None:
            return True

        com_initialized = False
        try:
            comtypes.CoInitialize()
            com_initialized = True
            endpoint = self._create_endpoint()
            if endpoint is None:
                comtypes.CoUninitialize()
                return False

            self._thread_local.com_initialized = True
            self._thread_local.endpoint = endpoint
            with self._lock:
                self._backend_available = True
                self._backend_name = "Windows Audio (pycaw)"
            return True
        except Exception:
            if com_initialized:
                try:
                    comtypes.CoUninitialize()
                except Exception:
                    pass
            self._thread_local.com_initialized = False
            self._thread_local.endpoint = None
            return False

    def close_thread(self) -> None:
        """Release the current thread's audio endpoint and uninitialize COM."""
        self._thread_local.endpoint = None
        if getattr(self._thread_local, "com_initialized", False):
            self._thread_local.com_initialized = False
            if comtypes is not None:
                try:
                    comtypes.CoUninitialize()
                except Exception:
                    pass

    @property
    def is_available(self) -> bool:
        with self._lock:
            return self._backend_available

    @property
    def backend_name(self) -> str:
        with self._lock:
            return self._backend_name

    @property
    def current_percent(self) -> int:
        with self._lock:
            return self._current_percent

    @property
    def smoothing_alpha(self) -> float:
        with self._lock:
            return self._smoothing_alpha

    def set_smoothing_alpha(self, alpha: float) -> None:
        """Update EMA smoothing alpha for volume pinch control."""
        with self._lock:
            self._smoothing_alpha = self._clamp(
                float(alpha), config.VOLUME_SMOOTHING_MIN, config.VOLUME_SMOOTHING_MAX
            )

    def reset_smoothing(self) -> None:
        """Reset EMA smoothing anchor when entering/leaving Volume mode or losing hand."""
        with self._lock:
            self._smooth_percent = None

    def sync_from_system(self) -> int:
        """Refresh cached volume percentage from the OS endpoint if available."""
        endpoint = getattr(self._thread_local, "endpoint", None)
        if endpoint is None and _PYCAW_IMPORT_OK:
            self.init_thread()
            endpoint = getattr(self._thread_local, "endpoint", None)

        if endpoint is not None:
            try:
                scalar = float(endpoint.GetMasterVolumeLevelScalar())
                pct = int(round(self._clamp(scalar * 100.0, 0.0, 100.0)))
                with self._lock:
                    self._current_percent = pct
                return pct
            except Exception:
                pass
        return self.current_percent

    def _apply_system_percent(self, percent: int) -> None:
        """Write target volume percentage [0, 100] to the OS endpoint if active."""
        scalar = self._clamp(percent / 100.0, 0.0, 1.0)
        endpoint = getattr(self._thread_local, "endpoint", None)
        if endpoint is None and _PYCAW_IMPORT_OK:
            self.init_thread()
            endpoint = getattr(self._thread_local, "endpoint", None)

        if endpoint is not None:
            try:
                endpoint.SetMasterVolumeLevelScalar(scalar, None)
                return
            except Exception:
                # Audio device may have disconnected; drop endpoint and fall back gracefully
                self.close_thread()
                with self._lock:
                    self._backend_available = False
                    self._backend_name = "Simulated (device lost)"

    def set_percent(self, percent: float) -> int:
        """Set system volume immediately to an explicit percentage [0, 100]."""
        clamped = int(round(self._clamp(float(percent), 0.0, 100.0)))
        with self._lock:
            self._current_percent = clamped
            self._smooth_percent = float(clamped)
            self._last_update_time = time.monotonic()

        self._apply_system_percent(clamped)
        return clamped

    def map_pinch_to_percent(self, distance_px: float) -> float:
        """Linearly map thumb-index pinch pixel distance to [0.0, 100.0]."""
        ratio = (distance_px - self._min_pinch_px) / (self._max_pinch_px - self._min_pinch_px)
        return self._clamp(ratio * 100.0, 0.0, 100.0)

    def update_from_pinch(self, distance_px: float, now: Optional[float] = None) -> int:
        """Smoothly update OS volume from thumb-index pinch distance and return percent."""
        timestamp = time.monotonic() if now is None else now
        raw_target = self.map_pinch_to_percent(distance_px)

        with self._lock:
            alpha = self._smoothing_alpha
            if self._smooth_percent is None:
                self._smooth_percent = raw_target
            else:
                self._smooth_percent = alpha * raw_target + (1.0 - alpha) * self._smooth_percent

            new_pct = int(round(self._clamp(self._smooth_percent, 0.0, 100.0)))
            delta = abs(new_pct - self._current_percent)
            elapsed = timestamp - self._last_update_time

            if delta < self._dead_zone_pct or elapsed < self._update_cooldown_sec:
                return self._current_percent

            self._current_percent = new_pct
            self._last_update_time = timestamp

        self._apply_system_percent(new_pct)
        return new_pct
