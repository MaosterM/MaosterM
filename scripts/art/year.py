# ── Year: the total, the languages, and a word with one letter per month ────
# GitHub's yearly calendar touches 13 months: the same month last year through
# this one. CONTRIBUTIONS has 13 letters. As in the hero, the slab's upper edge
# is the average, and it is also where the page ends.

import datetime as dt
from dataclasses import dataclass
from math import sqrt

from . import fonts, languages, motion
from .canvas import Canvas, fmt, outline
from .hero import split_ink
from .letters import letter
from .theme import COBALT, CYAN, DIM, NIGHT, PAPER

H = 432
WORD = "CONTRIBUTIONS"


@dataclass(frozen=True)
class Layout:
    units: float
    skew: float
    base: float
    low: float
    high: float
    band: float             # slab below the baseline
    total_y: float
    total_size: float
    month: float            # size of the month labels
    figure: float
    edge: float             # outline around the letters, both sides together


# `high` is as tall as a month can be without touching the languages card, whichever month it is
WIDE = Layout(831, 4.0, 385, 66, 150, 42, 104, 92, 15, 16, 7)
NARROW = Layout(309, 4.6, 387, 42, 104, 40, 52, 50, 11.5, 12, 3)


def months(days, n=len(WORD)):
    """[(short name, contributions)] for the last n calendar months, this one included."""
    totals = {}
    for d in days:
        totals[d["date"][:7]] = totals.get(d["date"][:7], 0) + d["count"]
    last = dt.date.fromisoformat(days[-1]["date"]).replace(day=1)
    keys = []
    for _ in range(n):
        keys.append(last)
        last = (last - dt.timedelta(days=1)).replace(day=1)
    return [(f"{k:%b}", totals.get(f"{k:%Y-%m}", 0)) for k in reversed(keys)]


def build(live, also, y, scene) -> str:
    data = months(live["days"])
    total = sum(d["count"] for d in live["days"])
    big, rest = languages.ranked(live["languages"], also)
    c = Canvas(H, f"{total:,} contributions in the last twelve months. {languages.describe(big, rest)}".strip(), scene)
    for cls, lay in (("wide", WIDE), ("narrow", NARROW)):
        with c.only(cls):
            with c.group(f'transform="skewY(-{fmt(lay.skew)})"'):
                _chart(c, data, total, lay, cls, y)
            if big:
                languages.card(c, big, rest, cls, y)
    return c.render()


def _chart(c, data, total, lay, cls, y):
    n = len(WORD)
    peak = max(1, *(v for _, v in data))
    heights = [lay.low + (lay.high - lay.low) * sqrt(v / peak) for _, v in data]
    top, floor, u = lay.base - sum(heights) / n, lay.base + lay.band, lay.units
    start = motion.hit(y + lay.base - lay.high)
    c.add(split_ink(f"l-{cls}", top, PAPER, COBALT) + split_ink(f"f-{cls}", top, PAPER, NIGHT)
          + split_ink(f"e-{cls}", top, NIGHT, PAPER))
    # ── The total: a longer number gets smaller, not wider. Its caption sits under it, or beside it on a phone ──
    figure, room = f"{total:,}", languages.LAYOUTS["wide"].left / 100 * c.narrow_below - 12
    size = lay.total_size * min(1, room / fonts.measure(figure, "head", lay.total_size))
    c.text(4, lay.total_y, figure, "head", size, PAPER, extra=outline(NIGHT, 11))
    note = (7, lay.total_y + 27) if cls == "wide" else (fonts.measure(figure, "head", size) + 15, lay.total_y)
    c.text(*note, "in the last year", "label", languages.LAYOUTS[cls].text, DIM)
    with c.fluid(u):
        c.add(f'<path fill="{NIGHT}" d="M0 {fmt(top + 26)}L{fmt(u)} {fmt(top - 30)}V{fmt(floor - 20)}L0 {fmt(floor - 20)}Z"/>'
              f'<path fill="{CYAN}" d="M0 {fmt(top - 11)}L{fmt(u)} {fmt(top + 14)}V{fmt(floor - 20)}L0 {fmt(floor - 20)}Z"/>')
    c.add(f'<rect y="{fmt(top)}" width="100%" height="{fmt(floor - top)}" fill="{PAPER}"/>')

    # ── Letters rise month by month, oldest first, so the year is drawn in the order it happened ──
    col = u / n

    def d(i, h, digits=1):
        return letter(WORD[i], col * 0.92, h, (i + 0.04) * col, lay.base, digits)

    with c.fluid(u, f'fill="url(#l-{cls})" {outline(f"url(#e-{cls})", lay.edge)}'):
        for i, h in enumerate(heights):
            pose, flat, at = d(i, h), d(i, lay.low), start + i * 0.05
            c.clear(i * col, lay.base - h, col, h, pad=6)
            frames = [(motion.DROP, pose, ""), (motion.DROP + 0.25, flat, motion.SNAP), (at, flat, ""),
                      (at + 0.2, d(i, h + 9, 0), motion.SNAP), (at + 0.36, pose, motion.SETTLE)]
            c.add(f'<path class="rest" d="{pose}"/>'
                  f'<path class="move" d="{pose}">{motion.animate("d", frames) if data[i][1] else ""}</path>')
    _labels(c, data, heights, top, peak, lay, cls, start + n * 0.05 + 0.3)


def _labels(c, data, heights, top, peak, lay, cls, back):
    n = len(data)
    crowded = cls == "narrow" and peak >= 1000               # four figures don't fit side by side on a phone
    for i, (name, count) in enumerate(data):
        x, now = f"{(i + 0.5) / n * 100:.2f}%", i == n - 1
        text = name[0] if cls == "narrow" else name          # J F M on a phone, Jan Feb Mar on a desktop
        c.text(x, lay.base + 24, text, "strong" if now else "label", lay.month, COBALT if now else NIGHT,
               anchor="middle", clear=False)
        if not count or (crowded and not now and count != peak):
            continue
        y = lay.base - heights[i] - 8
        if y - lay.figure < top < y + 4:                     # never let the slab's edge run through a figure
            y = top - 6
        for state in ("move", "rest"):
            with c.group(f'class="{state}" fill="url(#f-{cls})" {outline(f"url(#e-{cls})", 5)}'):
                if state == "move":
                    c.add(motion.animate("opacity", [(motion.DROP - 0.1, 1, ""), (motion.DROP, 0, motion.LINEAR),
                                                     (back, 0, ""), (back + 0.15, 1, motion.SNAP)]))
                c.text(x, y, f"{count:,}", "strong", lay.figure, anchor="middle")
