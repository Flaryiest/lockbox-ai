"""Background animation loop and thread-safe controller for the 32x64 matrix."""

from __future__ import annotations

import os
import random
import threading
import time

from .drivers import Frame, MatrixDriver, MemoryDriver, NullDriver, RpiRgbMatrixDriver
from .renderer import MatrixState, render_frame

TALK_VISEMES = ("talk_mid", "talk_wide", "o", "talk_mid", "flat")


class MatrixDisplay:
    """Drives a ``MatrixDriver`` in a background thread from ``MatrixState``."""

    def __init__(self, driver: MatrixDriver, fps: float = 15.0) -> None:
        self.driver = driver
        self.fps = fps
        self._state = MatrixState()
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_frame: Frame | None = None
        self._next_blink_at: float = time.monotonic() + 3.0
        self._blink_until: float = 0.0
        self._next_wander_at: float = time.monotonic() + 4.0
        self._wander_until: float = 0.0

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="lockbox-matrix", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        self.driver.close()

    def set_face(self, face: str, subtitle: str | None = None) -> None:
        with self._lock:
            self._state.face = face
            self._state.mouth_override = None
            if subtitle is not None:
                self._state.subtitle = subtitle

    def set_level(self, level: int, final: bool = False) -> None:
        with self._lock:
            self._state.level = level
            self._state.final = final

    def set_subtitle(self, subtitle: str) -> None:
        with self._lock:
            self._state.subtitle = subtitle

    def snapshot(self) -> MatrixState:
        with self._lock:
            return MatrixState(
                face=self._state.face,
                level=self._state.level,
                final=self._state.final,
                subtitle=self._state.subtitle,
                blink=self._state.blink,
                gaze_dx=self._state.gaze_dx,
                gaze_dy=self._state.gaze_dy,
                mouth_override=self._state.mouth_override,
                tick=self._state.tick,
            )

    def last_frame(self) -> Frame | None:
        with self._lock:
            return [row[:] for row in self._last_frame] if self._last_frame is not None else None

    def step(self, now: float | None = None) -> Frame:
        """Advance animations by one tick and push a frame to the driver."""
        t = time.monotonic() if now is None else now
        with self._lock:
            self._state.tick += 1

            # Blinking
            if t >= self._next_blink_at and self._state.face in ("idle", "listening", "talking"):
                self._blink_until = t + 0.14
                self._next_blink_at = t + random.uniform(2.5, 5.5)
            self._state.blink = t < self._blink_until

            # Idle eye wander
            if self._state.face == "idle":
                if t >= self._next_wander_at:
                    self._state.gaze_dx = random.choice((-2, -1, 0, 1, 2))
                    self._state.gaze_dy = random.choice((-1, 0, 1))
                    self._wander_until = t + random.uniform(0.8, 1.5)
                    self._next_wander_at = t + random.uniform(3.0, 6.0)
                elif t >= self._wander_until:
                    self._state.gaze_dx = 0
                    self._state.gaze_dy = 0
            else:
                self._state.gaze_dx = 0
                self._state.gaze_dy = 0

            # Talking mouth visemes
            if self._state.face == "talking":
                self._state.mouth_override = TALK_VISEMES[(self._state.tick // 2) % len(TALK_VISEMES)]
            else:
                self._state.mouth_override = None

            frame = render_frame(self._state)
            self._last_frame = frame

        self.driver.show(frame)
        return frame

    def _run(self) -> None:
        interval = 1.0 / max(self.fps, 1.0)
        while not self._stop_event.is_set():
            self.step()
            self._stop_event.wait(interval)


def create_matrix_display(driver_name: str | None = None) -> MatrixDisplay:
    """Create a ``MatrixDisplay`` using ``LOCKBOX_MATRIX_DRIVER`` (auto|rpi|memory|none)."""
    choice = (driver_name or os.getenv("LOCKBOX_MATRIX_DRIVER", "auto")).strip().lower()
    driver: MatrixDriver
    if choice == "none":
        driver = NullDriver()
    elif choice == "memory":
        driver = MemoryDriver()
    elif choice == "rpi":
        driver = RpiRgbMatrixDriver()
    else:
        try:
            driver = RpiRgbMatrixDriver()
        except ImportError:
            driver = MemoryDriver()
    return MatrixDisplay(driver=driver)
