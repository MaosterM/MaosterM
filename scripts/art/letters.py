# ── Letters that work as bars ───────────────────────────────────────────────
# Archivo capitals drawn to an exact width and any height. Only the gaps
# between a letter's horizontal strokes stretch, so a tall E keeps the same
# arm thickness as a short one. Every height of a letter has the same points
# in the same order, which is what lets the browser morph one into another.

import io
from functools import lru_cache

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from .fonts import trimmed_bytes

CAP = 686            # cap height in font units
RATIO = 0.93         # letter width / cap height before stretching (the widest M still fits)
WEIGHT = 900

# ── Horizontal strokes per letter, as (bottom, top) fractions of the cap height ──
# These bands move but never stretch. Letters made only of stems and diagonals
# (K, M, N, V, W, X, Y) need none.
BANDS = {
    "A": [(.14, .37)],
    "B": [(0, .23), (.41, .61), (.78, 1)],
    "C": [(0, .22), (.78, 1)],
    "D": [(0, .24), (.77, 1)],
    "E": [(0, .24), (.39, .62), (.77, 1)],
    "F": [(.36, .59), (.77, 1)],
    "G": [(0, .22), (.36, .56), (.78, 1)],
    "H": [(.38, .63)],
    "J": [(0, .22)],
    "L": [(0, .25)],
    "O": [(0, .22), (.78, 1)],
    "P": [(.32, .55), (.77, 1)],
    "Q": [(0, .22), (.78, 1)],
    "R": [(.34, .56), (.78, 1)],
    "S": [(0, .21), (.34, .69), (.8, 1)],
    "T": [(.75, 1)],
    "U": [(0, .22)],
    "Z": [(0, .24), (.77, 1)],
}

# A plain I is a thin stick that leaves its column half empty, so the I here has
# slab serifs, drawn to match the E and T. Coordinates are fractions of width and height.
SLAB_I = [(0, 0), (0, .24), (.31, .24), (.31, .76), (0, .76), (0, 1),
          (1, 1), (1, .76), (.69, .76), (.69, .24), (1, .24), (1, 0)]
BANDS["I"] = [(0, .24), (.76, 1)]


@lru_cache(maxsize=None)
def _font():
    return TTFont(io.BytesIO(trimmed_bytes()))


def _ink(pen_value):
    xs = [p[0] for _, pts in pen_value for p in pts]
    return min(xs), max(xs)


def _draw(ch, width_axis):
    font = _font()
    glyphs = font.getGlyphSet(location={"wght": WEIGHT, "wdth": width_axis})
    pen = DecomposingRecordingPen(glyphs)
    glyphs[font.getBestCmap()[ord(ch)]].draw(pen)
    return pen.value


# ── Outline at natural height: the width axis is searched until the ink fills the column ──
@lru_cache(maxsize=None)
def _outline(ch):
    """[(command, [(x, y), ...])] with x in 0..1 of the width and y in 0..1 of the cap height."""
    if ch == "I":
        return [("M" if i == 0 else "L", [p]) for i, p in enumerate(SLAB_I)] + [("Z", [])]
    lo, hi = 62.0, 125.0
    for _ in range(11):                                   # halving 63 axis units 11 times: within 0.03
        mid = (lo + hi) / 2
        x0, x1 = _ink(_draw(ch, mid))
        lo, hi = (mid, hi) if (x1 - x0) / CAP < RATIO else (lo, mid)
    value = _draw(ch, lo)
    x0, x1 = _ink(value)

    def norm(p):
        return ((p[0] - x0) / (x1 - x0), p[1] / CAP)

    out, here = [], None
    for op, pts in value:
        if op == "moveTo":
            out.append(("M", [norm(pts[0])]))
        elif op == "lineTo":
            out.append(("L", [norm(pts[0])]))
        elif op == "qCurveTo":                             # TrueType curves: split at the implied points
            *offs, end = pts
            for i, off in enumerate(offs):
                on = end if i == len(offs) - 1 else tuple((a + b) / 2 for a, b in zip(off, offs[i + 1]))
                out.append(("Q", [norm(off), norm(on)]))
        else:
            out.append(("Z", []))
        here = pts[-1] if pts else here
    return out


# ── Stretch: extra height is shared between the gaps, in proportion to their size ──
def _gap_below(y, bands):
    y = min(max(y, 0), 1)
    return y - sum(max(0, min(y, top) - bottom) for bottom, top in bands)


@lru_cache(maxsize=None)                                  # both colour schemes draw the same shapes
def letter(ch, width, height, x=0.0, baseline=0.0, digits=1) -> str:
    """Path data for one capital, `width` wide and `height` tall, standing on `baseline`.

    `digits` is the precision; frames that are only passed through can use 0.
    """
    natural = width / RATIO
    bands = BANDS.get(ch, [])
    extra, gaps = height - natural, _gap_below(1, bands)

    def place(p):
        y = p[1] * natural + extra * _gap_below(p[1], bands) / gaps
        return _n(x + p[0] * width, digits), _n(baseline - y, digits)

    # H and V are chosen from the outline itself, never from rounded numbers, so
    # every height of a letter keeps the same commands and the browser can morph it.
    out, here = [], None
    for cmd, pts in _outline(ch):
        if cmd == "L" and abs(pts[0][0] - here[0]) < 1e-6:
            out.append("V" + place(pts[0])[1])
        elif cmd == "L" and abs(pts[0][1] - here[1]) < 1e-6:
            out.append("H" + place(pts[0])[0])
        else:
            out.append(cmd + " ".join(" ".join(place(p)) for p in pts))
        here = pts[-1] if pts else here
    return "".join(out)


def _n(v, digits) -> str:
    return f"{round(v, digits) + 0.0:g}"                  # + 0.0 turns -0.0 into 0
