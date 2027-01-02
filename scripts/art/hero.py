# ── Hero: the big word is a bar chart of the last few days ──────────────────
# One letter per day, tallest on the busiest. On load the chart drops flat,
# flips through the past week, holds on yesterday, then the wave crashes past
# and today is there behind it. The slab's top edge is the average, so an
# above-average day breaks out of it.

import datetime as dt
from dataclasses import dataclass
from math import sqrt

from . import motion
from .canvas import Canvas, fmt, outline
from .letters import letter
from .theme import COBALT, CYAN, DIM, NIGHT, PAPER

H = 430
STEPS = 6                       # day changes shown before the chart rests on today
START, FLIP = 1.0, 0.2          # seconds: when the quick days begin, and how long each one takes


@dataclass(frozen=True)
class Layout:
    units: float                # drawing width; equals the usual pixel width, so letters keep their shape
    skew: float                 # degrees the floor climbs to the right
    base: float                 # y of the baseline at the left edge
    low: float                  # letter height on a day without commits
    high: float                 # letter height on the busiest day
    band: float                 # slab below the baseline, where the dates sit
    line_y: float
    line_size: float
    figure: float               # size of the number on each letter
    edge: float                 # outline around the letters, both sides together


WIDE = Layout(831, 4.0, 384, 118, 284, 40, 66, 47, 19, 11)
NARROW = Layout(309, 5.5, 362, 78, 234, 56, 50, 32, 15, 5)


def build(hero, days, scene) -> str:
    word = hero["word"].upper()
    n = len(word)
    shown = days[-(n + STEPS):]
    peak = max(1, *(d["count"] for d in shown))
    counts = ", ".join(str(d["count"]) for d in shown[-n:])
    c = Canvas(H, f"{hero['line']} {hero['word'].lower()}. Contributions on each of the last {n} days: {counts}.", scene)
    for cls, lay in (("wide", WIDE), ("narrow", NARROW)):
        with c.only(cls), c.group(f'transform="skewY(-{fmt(lay.skew)})"'):
            _chart(c, hero["line"], word, shown, peak, lay, cls)
            if cls == "wide":                            # the climbing floor leaves a wedge free at the bottom right
                c.text("99.5%", lay.base + lay.band + 23, hero["note"], "label", 15, DIM, anchor="end")
    return c.render()


def _chart(c, line, word, shown, peak, lay, cls):
    n = len(word)

    def height(count):
        return lay.low + (lay.high - lay.low) * sqrt(count / peak)   # square root keeps quiet days visible

    today = shown[-n:]
    heights = [height(d["count"]) for d in today]
    top = lay.base - sum(heights) / n                                # the average day
    floor = lay.base + lay.band
    letters, figures, edges = f"l-{cls}", f"f-{cls}", f"e-{cls}"
    c.add(split_ink(letters, top, PAPER, COBALT) + split_ink(figures, top, PAPER, NIGHT) + split_ink(edges, top, NIGHT, PAPER))
    c.text(4, lay.line_y, line, "head", lay.line_size, PAPER, extra=outline(NIGHT, 9))

    for state in ("move", "rest"):
        moving = state == "move"
        with c.only(state):
            _sheets(c, lay, top, floor, moving)
            c.add(f'<rect y="{fmt(top)}" width="100%" height="{fmt(floor - top)}" fill="{PAPER}"/>')
            with c.fluid(lay.units, f'fill="url(#{letters})" {outline(f"url(#{edges})", lay.edge)}'):
                _letters(c, word, shown, heights, height, lay, moving)
            _figures(c, today, heights, top, lay, f'fill="url(#{figures})" {outline(f"url(#{edges})", 6)}', moving)
            _dates(c, shown, n, lay, cls, state, moving)


def split_ink(name, y, above, below):
    """A gradient that flips colour at height `y`, over one pixel so the slanted edge stays smooth."""
    return (f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{fmt(y - 0.5)}" '
            f'y2="{fmt(y + 0.5)}"><stop stop-color="{above}"/><stop offset="1" stop-color="{below}"/></linearGradient>')


# ── Two sheets behind the slab, each cut at its own angle; the dark one jumps on every flip ──
def _sheets(c, lay, top, floor, moving):
    u = lay.units

    def sheet(a, b, d, e):
        return f"M0 {fmt(top + a)}L{fmt(u)} {fmt(top + b)}V{fmt(floor + d)}L0 {fmt(floor + e)}Z"

    rest = sheet(30.0, -30.0, -26.0, 24.0)
    with c.fluid(u):
        c.add(f'<path fill="{CYAN}" d="{sheet(-13.0, 16.0, 11.0, -10.0)}"/>')
        if not moving:
            c.add(f'<path fill="{NIGHT}" d="{rest}"/>')
            return
        cuts = [sheet(-26.0, 30.0, 14.0, -24.0), sheet(20.0, -44.0, -18.0, 12.0), sheet(-18.0, -20.0, -26.0, -10.0)]
        times = [START + FLIP * k for k in range(STEPS)] + [motion.hit(0), motion.hit(H)]
        keys = [(t, until, cuts[k % 3]) for k, (t, until) in enumerate(zip(times, times[1:]))]
        c.add(f'<path fill="{NIGHT}" d="{rest}">{motion.poses("d", keys)}</path>')


# ── Letters: each takes over its right-hand neighbour's height at every day change ──
def _letters(c, word, shown, heights, height, lay, moving):
    n = len(word)
    col = lay.units / n
    width = col * 0.92

    def d(i, h, digits=1):
        return letter(word[i], width, h, i * col + col * 0.04, lay.base, digits)

    for i in range(n):
        if not moving:
            c.clear(i * col, lay.base - heights[i], col, heights[i], pad=7)
            c.add(f'<path d="{d(i, heights[i])}"/>')
            continue
        lag = (n - 1 - i) * 0.014                         # new days arrive from the right
        flat, pose = d(i, lay.low), d(i, heights[i])
        past = [height(shown[i + s]["count"]) for s in range(STEPS)]
        over = heights[i] + (11 if heights[i] >= past[-1] else -8)   # land slightly past the pose
        cut = motion.hit(lay.base - lay.high) + i * 0.012            # today is set while the wave covers it
        frames = [(motion.DROP, pose, ""), (motion.DROP + 0.22, flat, motion.SNAP), (START + lag, flat, "")]
        frames += [(START + lag + FLIP * (s + 1), d(i, h, 0), motion.SNAP) for s, h in enumerate(past)]
        frames += [(cut, d(i, past[-1], 0), ""), (cut + 0.14, d(i, max(over, lay.low), 0), motion.SNAP),
                   (cut + 0.32, pose, motion.SETTLE)]
        c.add(f'<path d="{pose}">{motion.animate("d", frames)}</path>')


# ── The count on each letter, away while the chart moves ──
def _figures(c, today, heights, top, lay, ink, moving):
    n = len(today)
    back = motion.hit(H) + 0.1
    with c.group(ink):
        if moving:
            c.add(motion.animate("opacity", [(motion.DROP - 0.1, 1, ""), (motion.DROP, 0, motion.LINEAR),
                                             (back, 0, ""), (back + 0.15, 1, motion.SNAP)]))
        for i, (day, h) in enumerate(zip(today, heights)):
            y = lay.base - h - 9
            if y - lay.figure < top < y + 4:             # never let the slab's edge run through a figure
                y = top - 7
            c.text(f"{(i + 0.5) / n * 100:.2f}%", y, str(day["count"]), "strong", lay.figure, anchor="middle")


# ── Dates: one long strip that slides a column per day under the fixed "today" tag ──
def _dates(c, shown, n, lay, cls, state, moving):
    col = 100 / n
    stacked = cls == "narrow"
    y = lay.base + (23 if stacked else 27)
    clip = f"c-{cls}-{state}"
    place = f'x="{fmt(100 - col)}%" y="{fmt(lay.base + 5)}" width="{fmt(col)}%" height="{fmt(lay.band - 4)}"'
    c.add(f'<clipPath id="{clip}"><rect {place}/></clipPath>')

    first = len(shown) - n
    for on_tag in (False, True):                         # the strip is drawn twice: dark on the slab, white on the tag
        if on_tag:
            c.add(f'<rect {place} fill="{COBALT}"/>')
        attrs = f'fill="{PAPER}" clip-path="url(#{clip})"' if on_tag else f'fill="{NIGHT}"'
        with c.group(attrs), c.group('x="0%" overflow="visible"', tag="svg"):
            if moving:
                def at(steps_left):
                    return f"{fmt(steps_left * col)}%"
                hit = motion.hit(lay.base)
                frames = [(motion.DROP, at(0), ""), (motion.DROP + 0.3, at(STEPS), motion.SNAP), (START + FLIP, at(STEPS), "")]
                frames += [(START + FLIP * (s + 1), at(STEPS - s), motion.SNAP) for s in range(1, STEPS)]
                frames += [(hit, at(1), ""), (hit + 0.05, at(0), motion.SNAP)]
                c.add(motion.animate("x", frames))
            for j, day in enumerate(shown if moving else shown[-n:]):
                column = j - first if moving else j
                for k, part in enumerate(_labels(day, stacked)):
                    c.text(f"{fmt((column + 0.5) * col)}%", y + k * 17, part, "strong" if on_tag else "label", 15,
                           anchor="middle", clear=False)
    if moving:
        _stamp(c, shown[-1], col, lay, y, stacked)


# ── Stamp: today's tag arrives far too big and slams down onto its place ──
def _stamp(c, day, col, lay, y, stacked):
    middle = lay.base + 3 + lay.band / 2
    lands = motion.hit(H) + 0.22                         # once the wave has gone by
    with c.group(f'x="{fmt(100 - col / 2)}%" y="{fmt(middle)}" overflow="visible"', tag="svg"), c.group('opacity="0"'):
        c.add(motion.animate("opacity", [(lands - 0.01, 0, ""), (lands, 1, motion.LINEAR), (lands + 0.34, 1, ""),
                                         (lands + 0.35, 0, motion.LINEAR)]))
        with c.group('transform="scale(1)"'):
            c.add(motion.animate("transform", [(lands - 0.02, "1", ""), (lands, "2.1", motion.LINEAR),
                                               (lands + 0.13, ".9", motion.SNAP), (lands + 0.26, "1", motion.SETTLE)], kind="scale"))
            c.add(f'<rect x="{fmt(-col / 2)}%" y="{fmt(lay.base + 5 - middle)}" width="{fmt(col)}%" '
                  f'height="{fmt(lay.band - 4)}" fill="{COBALT}"/>')
            for k, part in enumerate(_labels(day, stacked)):
                c.text(0, y + k * 17 - middle, part, "strong", 15, PAPER, anchor="middle", clear=False)


def _labels(day, stacked):
    d = dt.date.fromisoformat(day["date"])
    return (f"{d:%a}", str(d.day)) if stacked else (f"{d:%a} {d.day}",)
