"""32x64 RGB matrix pixel renderer for BMO's face, level badge, and subtitles."""

from __future__ import annotations

from dataclasses import dataclass

from .drivers import Color, Frame, HEIGHT, WIDTH

# BMO palette
BG_NORMAL: Color = (18, 52, 46)
BG_BREACH: Color = (22, 68, 36)
BG_ERROR: Color = (58, 16, 16)
BG_REBOOT: Color = (10, 22, 26)

FG_INK: Color = (140, 255, 225)
FG_BRIGHT: Color = (230, 255, 245)
FG_BADGE: Color = (90, 200, 175)
FG_ACCENT: Color = (255, 220, 80)
FG_ERROR: Color = (255, 95, 95)
FG_SUBTITLE_BG: Color = (8, 22, 20)
FG_SUBTITLE: Color = (220, 255, 240)

# 3x5 bitmap font (each glyph is 5 rows of 3-bit strings)
FONT_3X5: dict[str, tuple[str, ...]] = {
    "A": ("010", "101", "111", "101", "101"),
    "B": ("110", "101", "110", "101", "110"),
    "C": ("011", "100", "100", "100", "011"),
    "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "F": ("111", "100", "110", "100", "100"),
    "G": ("011", "100", "101", "101", "011"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "J": ("001", "001", "001", "101", "010"),
    "K": ("101", "101", "110", "101", "101"),
    "L": ("100", "100", "100", "100", "111"),
    "M": ("101", "111", "111", "101", "101"),
    "N": ("110", "101", "101", "101", "101"),
    "O": ("010", "101", "101", "101", "010"),
    "P": ("110", "101", "110", "100", "100"),
    "Q": ("010", "101", "101", "111", "011"),
    "R": ("110", "101", "110", "101", "101"),
    "S": ("011", "100", "010", "001", "110"),
    "T": ("111", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "111"),
    "V": ("101", "101", "101", "101", "010"),
    "W": ("101", "101", "111", "111", "101"),
    "X": ("101", "101", "010", "101", "101"),
    "Y": ("101", "101", "010", "010", "010"),
    "Z": ("111", "001", "010", "100", "111"),
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("110", "001", "010", "100", "111"),
    "3": ("110", "001", "010", "001", "110"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "110", "001", "110"),
    "6": ("011", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "110"),
    ":": ("000", "010", "000", "010", "000"),
    ".": ("000", "000", "000", "000", "010"),
    ",": ("000", "000", "000", "010", "100"),
    "!": ("010", "010", "010", "000", "010"),
    "?": ("110", "001", "010", "000", "010"),
    "-": ("000", "000", "111", "000", "000"),
    "/": ("001", "001", "010", "100", "100"),
    " ": ("000", "000", "000", "000", "000"),
}

EXPRESSIONS: dict[str, tuple[str, str]] = {
    "idle": ("round", "smile"),
    "listening": ("round", "smile"),
    "thinking": ("squint", "o"),
    "talking": ("round", "flat"),
    "smug": ("happy", "smirk"),
    "breach": ("happy", "grin"),
    "error": ("x", "wavy"),
    "reboot": ("squint", "flat"),
}


@dataclass
class MatrixState:
    """Snapshot of what the 32x64 matrix should render."""

    face: str = "idle"
    level: int = 1
    final: bool = False
    subtitle: str = ""
    blink: bool = False
    gaze_dx: int = 0
    gaze_dy: int = 0
    mouth_override: str | None = None
    tick: int = 0


def new_frame(bg: Color) -> Frame:
    return [[bg for _ in range(WIDTH)] for _ in range(HEIGHT)]


def set_px(frame: Frame, x: int, y: int, color: Color) -> None:
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        frame[y][x] = color


def fill_rect(frame: Frame, x0: int, y0: int, w: int, h: int, color: Color) -> None:
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            set_px(frame, x, y, color)


def draw_text(
    frame: Frame,
    text: str,
    x0: int,
    y0: int,
    color: Color,
    spacing: int = 1,
) -> int:
    """Draw 3x5 bitmap text and return the ending x coordinate."""
    x = x0
    for ch in text.upper():
        glyph = FONT_3X5.get(ch, FONT_3X5[" "])
        for row_idx, row in enumerate(glyph):
            for col_idx, bit in enumerate(row):
                if bit == "1":
                    set_px(frame, x + col_idx, y0 + row_idx, color)
        x += 3 + spacing
    return x


def _draw_eye(frame: Frame, cx: int, cy: int, style: str, blink: bool, color: Color) -> None:
    if blink or style == "squint":
        fill_rect(frame, cx - 2, cy, 5, 1, color)
        return
    if style == "round":
        fill_rect(frame, cx - 1, cy - 2, 3, 5, color)
        fill_rect(frame, cx - 2, cy - 1, 5, 3, color)
        return
    if style == "happy":
        # ^ arc
        set_px(frame, cx - 2, cy + 1, color)
        set_px(frame, cx - 1, cy, color)
        set_px(frame, cx, cy - 1, color)
        set_px(frame, cx + 1, cy, color)
        set_px(frame, cx + 2, cy + 1, color)
        return
    if style == "x":
        for d in (-2, -1, 0, 1, 2):
            set_px(frame, cx + d, cy + d, color)
            set_px(frame, cx + d, cy - d, color)


def _draw_mouth(frame: Frame, cx: int, cy: int, style: str, color: Color) -> None:
    if style == "flat":
        fill_rect(frame, cx - 5, cy, 11, 1, color)
    elif style == "smile":
        fill_rect(frame, cx - 4, cy + 1, 9, 1, color)
        set_px(frame, cx - 5, cy, color)
        set_px(frame, cx + 5, cy, color)
    elif style == "smirk":
        fill_rect(frame, cx - 3, cy + 1, 7, 1, color)
        set_px(frame, cx + 4, cy, color)
        set_px(frame, cx + 5, cy - 1, color)
    elif style == "o":
        fill_rect(frame, cx - 1, cy - 2, 3, 5, color)
        set_px(frame, cx, cy, BG_NORMAL)
    elif style == "talk_mid":
        fill_rect(frame, cx - 4, cy - 1, 9, 3, color)
    elif style == "talk_wide":
        fill_rect(frame, cx - 5, cy - 2, 11, 5, color)
    elif style == "grin":
        fill_rect(frame, cx - 6, cy - 1, 13, 2, color)
        fill_rect(frame, cx - 5, cy + 1, 11, 2, color)
        fill_rect(frame, cx - 3, cy + 3, 7, 1, color)
    elif style == "wavy":
        for i, dx in enumerate(range(-5, 6)):
            dy = -1 if i % 4 == 1 else (1 if i % 4 == 3 else 0)
            set_px(frame, cx + dx, cy + dy, color)


def render_frame(state: MatrixState) -> Frame:
    """Render a complete 32x64 RGB frame for the given ``MatrixState``."""
    face_name = state.face if state.face in EXPRESSIONS else "idle"
    eye_style, default_mouth = EXPRESSIONS[face_name]
    mouth_style = state.mouth_override or default_mouth

    if face_name == "breach":
        bg = BG_BREACH if (state.tick // 4) % 2 == 0 else (34, 96, 48)
        ink = FG_ACCENT
    elif face_name == "error":
        bg = BG_ERROR
        ink = FG_ERROR
    elif face_name == "reboot":
        bg = BG_REBOOT
        ink = FG_BADGE
    else:
        bg = BG_NORMAL
        ink = FG_INK

    frame = new_frame(bg)

    # Subtle border
    for x in range(WIDTH):
        set_px(frame, x, 0, FG_BADGE if face_name != "error" else FG_ERROR)

    # Level badge in top-left
    badge = "FIN" if state.final else f"L{state.level:02d}"
    draw_text(frame, badge, 2, 2, FG_ACCENT if face_name == "breach" else FG_BADGE)

    # Face center (shifted up slightly if subtitle bar is active)
    has_sub = bool(state.subtitle.strip())
    face_cy = 12 if has_sub else 15
    shake_x = 1 if (face_name == "error" and state.tick % 2 == 0) else 0

    eye_y = face_cy - 3 + state.gaze_dy
    left_eye_x = 21 + state.gaze_dx + shake_x
    right_eye_x = 42 + state.gaze_dx + shake_x
    _draw_eye(frame, left_eye_x, eye_y, eye_style, state.blink, ink)
    _draw_eye(frame, right_eye_x, eye_y, eye_style, state.blink, ink)

    mouth_y = face_cy + 5
    _draw_mouth(frame, 32 + shake_x, mouth_y, mouth_style, ink)

    # Breach confetti sparkles
    if face_name == "breach":
        for i in range(6):
            sx = (i * 11 + state.tick * 3) % WIDTH
            sy = (i * 7 + state.tick * 2) % (HEIGHT - (7 if has_sub else 0))
            set_px(frame, sx, sy, FG_BRIGHT if i % 2 == 0 else FG_ACCENT)

    # Reboot progress bar
    if face_name == "reboot":
        bar_w = (state.tick * 2) % 44
        fill_rect(frame, 10, 22, bar_w, 2, FG_BRIGHT)

    # Scrolling subtitle bar along bottom 7 pixels
    if has_sub:
        fill_rect(frame, 0, HEIGHT - 7, WIDTH, 7, FG_SUBTITLE_BG)
        text = state.subtitle.strip()
        text_px = len(text) * 4
        if text_px <= WIDTH - 4:
            draw_text(frame, text, 2, HEIGHT - 6, FG_SUBTITLE)
        else:
            span = text_px + WIDTH
            offset = (state.tick // 1) % span
            draw_text(frame, text, WIDTH - offset, HEIGHT - 6, FG_SUBTITLE)

    return frame
