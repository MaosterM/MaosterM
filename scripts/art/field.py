# ── Field: one ASCII background that runs behind the whole page ─────────────
# It reads like an order book heatmap: each column is a day, and busy days pile
# up denser characters. The page is cut into separate images, so every image
# draws its own window onto the same field; stacked, they join up.
#
# When today lands in the hero, a shock runs down the field. The charts below
# wait for it (see motion.hit), so the page moves as one thing. Anything drawn
# on a canvas keeps the field out of its way (see Canvas.clear).

from math import pi, sin, sqrt
from xml.sax.saxutils import escape

from . import motion
from .canvas import fmt

CELL_W, CELL_H = 10, 16     # px per character
SIZE = 14
COLUMNS = 85                # days shown; 85 x 10px covers GitHub's widest column
# TODO(human): optional. These characters are the texture of the whole background, quiet to loud.
# Swap in your own set: open with a space so quiet days stay empty, and end on the heaviest shapes.
RAMP = " .:-=+*#%@"
PAGES, SECONDS = 10, 0.3    # a flipbook: each wave completes whole turns in 10 pages, so there is no seam


def _grain(c, r):
    """Fixed noise per cell, -1 to 1, so the waves never look ruled."""
    return (sin(c * 127.1 + r * 311.7) * 43758.5453) % 2 - 1


def _activity(days):
    """How busy each column's day was, 0 to 1, softened a little into its neighbours."""
    counts = [d["count"] for d in days[-COLUMNS:]]
    peak = max(1, *counts)
    raw = [sqrt(v / peak) for v in counts]
    padded = [raw[0], *raw, raw[-1]]
    return [(padded[i] + 2 * padded[i + 1] + padded[i + 2]) / 4 for i in range(len(raw))]


def _row(r, turn, activity, boost=0.0):
    usual = sum(activity) / len(activity)                # a day stands out against the usual, so a steady streak stays calm
    out = []
    for c, busy in enumerate(activity):
        wave = 0.6 * sin(0.17 * c + 0.36 * r - turn) + 0.4 * sin(-0.09 * c + 0.23 * r - 2 * turn + 1.3)
        level = 0.16 + 0.29 * wave + 0.14 * _grain(c, r) + 0.58 * (busy - 0.4 * usual) + boost
        out.append(RAMP[max(0, min(len(RAMP) - 1, int(level * len(RAMP))))])
    return "".join(out).rstrip()


FADE_IN, FADE_OUT = 44, 90  # px over which the field appears at the top of the page and dissolves at the end


def draw(c, theme, days, y, page_height):
    """Draw the window of the field that starts `y` px down the page."""
    activity = _activity(days)
    left = -len(activity) * CELL_W
    rows = range(int(y // CELL_H), int((y + c.h) // CELL_H) + 1)

    def sheet(turn, boost=0.0):
        for r in rows:
            line = _row(r, turn, activity, boost)
            if line:
                c.add(f'<text x="{left}" y="{(r + 1) * CELL_H - 3 - y}" xml:space="preserve">{escape(line)}</text>')

    # 1ch is a character's width in whichever system font is used, so this spacing always lands on the grid.
    # (textLength would too, but it makes Chrome draw letter by letter, at four times the cost.)
    c.style(f".ascii{{font:{SIZE}px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre;"
            f"letter-spacing:calc({CELL_W}px - 1ch)}}")
    c.add(_shock_ink(theme, y, c.h) + _fade(y, page_height))
    c.field_ink = "url(#fade)"
    # anchored to the right edge, so a phone shows the most recent days
    with c.group('class="ascii" mask="url(#clear)"'), c.group('x="100%" overflow="visible"', tag="svg"):
        with c.group(f'class="rest" fill="{theme.haze}"'):
            sheet(0.0)
        with c.group(f'class="move" fill="{theme.haze}"'):
            for k in range(PAGES):
                with c.group('visibility="hidden"' if k else ""):
                    c.add(motion.page_of(k, PAGES, SECONDS))
                    sheet(2 * pi * k / PAGES)
        with c.group('class="move" fill="url(#shock)"'):     # one louder sheet, lit only where the shock is
            sheet(0.0, boost=0.34)


def _fade(y, page_height):
    stops = [(0, 0), (FADE_IN / page_height, 1), (1 - FADE_OUT / page_height, 1), (1, 0)]
    return (f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{-y}" y2="{page_height - y}">'
            + "".join(f'<stop offset="{at:.3f}" stop-color="{"#fff" if on else "#000"}"/>' for at, on in stops)
            + "</linearGradient>")


def _shock_ink(theme, y, height):
    """A band of bright ink that crosses this image while the shock passes through it."""
    band, top = motion.SHOCK_BAND, max(motion.SHOCK_FROM, y) - y
    off, enters, leaves = "0 -9999", f"0 {top - band}", f"0 {height}"
    start = motion.hit(y)
    clear = f'stop-color="{theme.blue}" stop-opacity="0"'
    return (f'<linearGradient id="shock" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="0" y2="{band}" '
            f'gradientTransform="translate({off})"><stop {clear}/><stop offset=".8" stop-color="{theme.flare}"/>'
            f'<stop offset="1" {clear}/>'
            + motion.animate("gradientTransform",
                             [(start - 0.01, off, motion.LINEAR), (start, enters, motion.LINEAR),
                              (start + (height - top + band) / motion.SHOCK_SPEED, leaves, motion.LINEAR)], kind="translate")
            + "</linearGradient>")
