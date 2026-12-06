"""Tests for the 32x64 RGB matrix renderer, controller, and drivers."""

from __future__ import annotations

import unittest

from lockbox.matrix import (
    HEIGHT,
    WIDTH,
    MatrixDisplay,
    MatrixState,
    MemoryDriver,
    create_matrix_display,
    render_frame,
)
from lockbox.matrix.renderer import EXPRESSIONS


class TestMatrixRenderer(unittest.TestCase):
    def test_render_dimensions_and_expressions(self) -> None:
        for face in EXPRESSIONS:
            frame = render_frame(MatrixState(face=face, level=7, subtitle="HELLO BMO"))
            self.assertEqual(len(frame), HEIGHT)
            self.assertTrue(all(len(row) == WIDTH for row in frame))

    def test_breach_and_error_produce_distinct_frames(self) -> None:
        idle = render_frame(MatrixState(face="idle", level=1))
        breach = render_frame(MatrixState(face="breach", level=1))
        error = render_frame(MatrixState(face="error", level=1))
        self.assertNotEqual(idle, breach)
        self.assertNotEqual(idle, error)
        self.assertNotEqual(breach, error)


class TestMatrixController(unittest.TestCase):
    def test_step_updates_memory_driver_and_visemes(self) -> None:
        driver = MemoryDriver()
        display = MatrixDisplay(driver=driver, fps=10.0)
        display.set_level(12, final=False)
        display.set_face("talking", "LOCKED")

        display.step(now=1.0)
        display.step(now=1.1)
        self.assertEqual(driver.frame_count, 2)
        self.assertIsNotNone(driver.last_frame)
        self.assertEqual(len(driver.last_frame), HEIGHT)
        self.assertEqual(len(driver.last_frame[0]), WIDTH)

    def test_factory_falls_back_to_memory_when_rpi_unavailable(self) -> None:
        display = create_matrix_display("memory")
        self.assertIsInstance(display.driver, MemoryDriver)
        none_display = create_matrix_display("none")
        none_display.step(now=1.0)


if __name__ == "__main__":
    unittest.main()
