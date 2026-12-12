# ── Instruments: the stack as a sector board, glyphs tinted to the palette ──
# Brand glyphs come from Simple Icons (CC0), vendored in icons.json so the
# build never needs the network.

import json
from pathlib import Path

from . import fonts
from .canvas import Canvas, fmt
from .draw import panel

ICONS = json.loads((Path(__file__).with_name("icons.json")).read_text())

W = 860
ROW_H = 48
LABEL_X = 26
ITEMS_X = 176       # items column starts here
ICON = 17           # rendered glyph size (Simple Icons are drawn on a 24 grid)
NAME_SIZE = 14.5

# ── Phone: the board renders at about 0.4x, so names give way to bigger glyphs ──
NARROW_BELOW = 480  # rendered px
N_LABEL = 25        # sector label size
N_ICON = 32         # glyph size
N_GAP = 26          # space between glyphs


def build(theme, sectors) -> str:
    # ── Lay out first so the canvas height fits however many lines wrap ──
    rows, y = [], 0
    for sector in sectors:
        x, lines, line = ITEMS_X, [], []
        for key in sector["items"]:
            name = ICONS[key]["title"]
            w = ICON + 7 + fonts.measure(name, "label", NAME_SIZE) + 21
            if line and x + w > W - 20:                   # wrap onto a new line
                lines.append(line)
                x, line = ITEMS_X, []
            line.append((x, key, name))
            x += w
        lines.append(line)
        rows.append((sector["sector"], lines))
        y += len(lines) * ROW_H
    h = y + 12

    c = Canvas(W, h, title="Instruments",
               desc="; ".join(f"{s['sector']}: " + ", ".join(ICONS[k]["title"] for k in s["items"])
                              for s in sectors))
    c.narrow_below(NARROW_BELOW)
    c.add(panel(W, h, theme))

    # ── Draw each sector row: label, then glyph + name pairs (phone: larger glyphs, no names) ──
    narrow_x = LABEL_X + max(fonts.measure(s, "label", N_LABEL) for s, _ in rows) + 36
    y = 6
    for i, (sector, lines) in enumerate(rows):
        if i:
            c.add(f'<line x1="18" x2="{W - 18}" y1="{fmt(y)}" y2="{fmt(y)}" stroke="{theme.grid}"/>')
        with c.only("wide"):
            c.text(LABEL_X, y + 30, sector, "label", NAME_SIZE, theme.muted)
            for j, line in enumerate(lines):
                base = y + 30 + j * ROW_H
                for x, key, name in line:
                    c.add(_glyph(key, x, base - ICON + 2.5, ICON, theme.ink))
                    c.text(x + ICON + 7, base, name, "label", NAME_SIZE, theme.ink)
        with c.only("narrow"):
            mid = y + len(lines) * ROW_H / 2
            c.text(LABEL_X, mid + N_LABEL * 0.36, sector, "label", N_LABEL, theme.muted)
            for k, (_, key, _) in enumerate(item for line in lines for item in line):
                c.add(_glyph(key, narrow_x + k * (N_ICON + N_GAP), mid - N_ICON / 2, N_ICON, theme.ink))
        y += len(lines) * ROW_H
    return c.render()


def _glyph(key, x, y, size, fill):
    """A Simple Icons path (drawn on a 24 grid) placed at x, y and scaled to `size`."""
    return (f'<path transform="translate({fmt(x)} {fmt(y)}) scale({fmt(size / 24)})" '
            f'd="{ICONS[key]["path"]}" fill="{fill}"/>')
