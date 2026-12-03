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
    c.add(panel(W, h, theme))

    # ── Draw each sector row: label, then glyph + name pairs ──
    y = 6
    for i, (sector, lines) in enumerate(rows):
        if i:
            c.add(f'<line x1="18" x2="{W - 18}" y1="{fmt(y)}" y2="{fmt(y)}" stroke="{theme.grid}"/>')
        c.text(LABEL_X, y + 30, sector, "label", NAME_SIZE, theme.muted)
        for j, line in enumerate(lines):
            base = y + 30 + j * ROW_H
            for x, key, name in line:
                scale = ICON / 24
                c.add(f'<path transform="translate({fmt(x)} {fmt(base - ICON + 2.5)}) scale({fmt(scale)})" '
                      f'd="{ICONS[key]["path"]}" fill="{theme.ink}"/>')
                c.text(x + ICON + 7, base, name, "label", NAME_SIZE, theme.ink)
        y += len(lines) * ROW_H
    return c.render()
