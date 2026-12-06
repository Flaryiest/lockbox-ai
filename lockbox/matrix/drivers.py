"""Hardware drivers for the 32x64 RGB LED matrix."""

from __future__ import annotations

import os
from typing import Protocol

WIDTH = 64
HEIGHT = 32

Color = tuple[int, int, int]
Frame = list[list[Color]]


class MatrixDriver(Protocol):
    """Abstract output driver for a 32x64 RGB matrix."""

    def show(self, frame: Frame) -> None:
        """Push a 32x64 RGB framebuffer to the display."""

    def close(self) -> None:
        """Release any hardware resources."""


class NullDriver:
    """No-op driver used when no matrix hardware is attached."""

    def show(self, frame: Frame) -> None:
        pass

    def close(self) -> None:
        pass


class MemoryDriver:
    """In-memory framebuffer driver for tests and local preview."""

    def __init__(self) -> None:
        self.last_frame: Frame | None = None
        self.frame_count: int = 0

    def show(self, frame: Frame) -> None:
        self.last_frame = [row[:] for row in frame]
        self.frame_count += 1

    def close(self) -> None:
        pass


class RpiRgbMatrixDriver:
    """HUB75 LED matrix driver backed by ``rpi-rgb-led-matrix`` (``rgbmatrix``)."""

    def __init__(
        self,
        rows: int | None = None,
        cols: int | None = None,
        hardware_mapping: str | None = None,
        brightness: int | None = None,
        gpio_slowdown: int | None = None,
    ) -> None:
        from rgbmatrix import RGBMatrix, RGBMatrixOptions  # type: ignore[import-not-found]

        options = RGBMatrixOptions()
        options.rows = rows or int(os.getenv("LOCKBOX_MATRIX_ROWS", str(HEIGHT)))
        options.cols = cols or int(os.getenv("LOCKBOX_MATRIX_COLS", str(WIDTH)))
        options.chain_length = int(os.getenv("LOCKBOX_MATRIX_CHAIN", "1"))
        options.parallel = int(os.getenv("LOCKBOX_MATRIX_PARALLEL", "1"))
        options.hardware_mapping = hardware_mapping or os.getenv(
            "LOCKBOX_MATRIX_HARDWARE_MAPPING", "adafruit-hat"
        )
        options.brightness = brightness or int(os.getenv("LOCKBOX_MATRIX_BRIGHTNESS", "60"))
        options.gpio_slowdown = gpio_slowdown or int(os.getenv("LOCKBOX_MATRIX_GPIO_SLOWDOWN", "2"))

        self._matrix = RGBMatrix(options=options)
        self._canvas = self._matrix.CreateFrameCanvas()

    def show(self, frame: Frame) -> None:
        for y, row in enumerate(frame[:HEIGHT]):
            for x, (r, g, b) in enumerate(row[:WIDTH]):
                self._canvas.SetPixel(x, y, r, g, b)
        self._canvas = self._matrix.SwapOnVSync(self._canvas)

    def close(self) -> None:
        self._matrix.Clear()
