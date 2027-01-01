# ── Hero: the big word is a bar chart of the last few days ──────────────────
# One letter per day, tallest on the busiest. On load the chart flips through
# the past week, holds on yesterday, then cuts to today: the day change.
# The slab's top edge is the average, so an above-average day breaks out of it.

import datetime as dt
from dataclasses import dataclass
from math import sqrt

from . import motion
from .canvas import Canvas, fmt
from .letters import letter

H = 430
STEPS = 6                       # day changes shown before the chart rests on today

# ── Timeline in seconds: quick flips, a held breath, one hard cut ──
START = 0.7                     # the word stands still first, so it can be read
FLIP = 0.2                      # each quick day
CUT_AT = 2.8                    # yesterday is held until here, then today lands
CUT_TIME = 0.34                 # how long the blade takes to cross
HIT_TIME = 0.14                 # a letter's jump to today's height
LAND = 0.16                     # settling back from the overshoot
DONE = CUT_AT + CUT_TIME + 0.2  # everything has landed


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


WIDE = Layout(831, 4.0, 386, 118, 286, 44, 66, 47, 19)
NARROW = Layout(309, 5.5, 364, 78, 236, 60, 50, 32, 15)


def _labels(day, stacked):
    d = dt.date.fromisoformat(day["date"])
    return (f"{d:%a}", str(d.day)) if stacked else (f"{d:%a} {d.day}",)


def build(theme, hero, days) -> str:
    word = hero["word"].upper()
    n = len(word)
    shown = days[-(n + STEPS):]
    peak = max(1, *(d["count"] for d in shown))
    counts = ", ".join(str(d["count"]) for d in shown[-n:])
    c = Canvas(H, f"{hero['line']} {hero['word'].lower()}. Contributions on each of the last {n} days: {counts}.")

    for cls, lay in (("wide", WIDE), ("narrow", NARROW)):
        with c.only(cls):
            with c.group(f'transform="skewY(-{fmt(lay.skew)})"'):
                _scene(c, theme, hero["line"], word, shown, peak, lay, cls)
        if cls == "wide":
            _note(c, theme, hero["note"], lay)
    return c.render()


def _note(c, theme, note, lay):
    """Caption in the wedge the climbing floor leaves free at the bottom right."""
    with c.only("wide"), c.group(f'transform="skewY(-{fmt(lay.skew)})"'):
        c.text("99.5%", lay.base + lay.band + 23, note, "label", 15, theme.dim, anchor="end")


def _scene(c, theme, line, word, shown, peak, lay, cls):
    n = len(word)

    def height(count):
        return lay.low + (lay.high - lay.low) * sqrt(count / peak)   # square root keeps quiet days visible

    today = shown[-n:]
    heights = [height(d["count"]) for d in today]
    top = lay.base - sum(heights) / n                                # the average day
    floor = lay.base + lay.band

    c.text(4, lay.line_y, line, "head", lay.line_size, theme.ink)

    # ── Two-tone inks: one colour on the page, another from the slab's edge down ──
    letters, figures = f"l-{cls}", f"f-{cls}"
    c.add(split_ink(letters, top, theme.blue, theme.paper) + split_ink(figures, top, theme.ink, theme.paper))

    for state in ("move", "rest"):
        moving = state == "move"
        with c.only(state):
            _sliver(c, theme, lay, top, floor, moving)
            c.add(f'<rect y="{fmt(top)}" width="100%" height="{fmt(floor - top)}" fill="{theme.blue}"/>')
            with c.fluid(lay.units, f'fill="url(#{letters})"'):
                _letters(c, word, shown, heights, height, lay, moving)
            _figures(c, today, heights, top, lay, f"url(#{figures})", moving)
            _dates(c, theme, shown, n, lay, cls, state, moving)
            if moving:
                _cut(c, theme, lay)


def split_ink(name, y, above, below):
    """A gradient that flips colour at height `y`, over one pixel so the slanted edge stays smooth."""
    return (f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{fmt(y - 0.5)}" '
            f'y2="{fmt(y + 0.5)}"><stop stop-color="{above}"/><stop offset="1" stop-color="{below}"/></linearGradient>')


# ── Sliver: a darker sheet behind the slab that snaps to a new angle on every flip ──
def _sliver(c, theme, lay, top, floor, moving):
    u = lay.units

    def pose(a, b, d, e):
        return f"M0 {fmt(top + a)}L{fmt(u)} {fmt(top + b)}V{fmt(floor + d)}L0 {fmt(floor + e)}Z"

    rest = pose(34.0, -24.0, -30.0, 26.0)
    with c.fluid(u):
        if not moving:
            c.add(f'<path fill="{theme.deep}" d="{rest}"/>')
            return
        poses = [pose(-20.0, 26.0, 10.0, -24.0), pose(20.0, -38.0, -18.0, 12.0), pose(-12.0, -14.0, -26.0, -10.0)]
        times = [START + FLIP * k for k in range(STEPS)] + [CUT_AT, CUT_AT + CUT_TIME]
        keys = [(0.0, rest)] + [(t, poses[k % 3]) for k, t in enumerate(times[:-1])] + [(times[-1], rest)]
        c.add(f'<path fill="{theme.deep}" d="{rest}">{motion.step("d", keys)}</path>')


# ── Letters: each takes over its right-hand neighbour's height at every day change ──
def _letters(c, word, shown, heights, height, lay, moving):
    n = len(word)
    col = lay.units / n
    width = col * 0.92

    def d(i, h, digits=1):
        return letter(word[i], width, h, i * col + col * 0.04, lay.base, digits)

    for i in range(n):
        if not moving:
            c.add(f'<path d="{d(i, heights[i])}"/>')
            continue
        lag = (n - 1 - i) * 0.014                         # new days arrive from the right
        cut = _blade_over((i + 0.5) / n)                  # today appears in the blade's wake
        flat = d(i, lay.low)
        past = [height(shown[i + s]["count"]) for s in range(STEPS)]
        over = heights[i] + (9 if heights[i] >= past[-1] else -6)    # land slightly past the pose
        frames = [(0.0, flat, motion.CUT), (START + lag, flat, motion.CUT)]
        frames += [(START + lag + FLIP * (s + 1), d(i, h, 0), motion.SNAP) for s, h in enumerate(past)]
        frames += [
            (cut, d(i, past[-1], 0), motion.CUT),
            (cut + HIT_TIME, d(i, max(over, lay.low), 0), motion.SNAP),
            (cut + HIT_TIME + LAND, d(i, heights[i]), motion.SETTLE),
            (motion.RESET, d(i, heights[i]), motion.CUT),
            (motion.CYCLE, flat, motion.SNAP),
        ]
        c.add(f'<path d="{flat}">{motion.animate("d", frames)}</path>')


# ── The count on each letter, shown only once the chart has landed ──
def _figures(c, today, heights, top, lay, fill, moving):
    n = len(today)
    with c.group(f'fill="{fill}"' + (' opacity="0"' if moving else "")):
        if moving:
            c.add(motion.animate("opacity", [(0.0, 0, motion.CUT), (DONE, 0, motion.CUT),
                                             (DONE + 0.15, 1, motion.SNAP), (motion.RESET - 0.2, 1, motion.CUT),
                                             (motion.RESET, 0, motion.CUT)]))
        for i, (day, h) in enumerate(zip(today, heights)):
            y = lay.base - h - 9
            if y - lay.figure < top < y + 4:             # never let the slab's edge run through a figure
                y = top - 7
            c.text(f"{(i + 0.5) / n * 100:.2f}%", y, str(day["count"]), "strong", lay.figure, anchor="middle")


# ── Dates: one long strip that slides a column per day under a fixed "today" marker ──
def _dates(c, theme, shown, n, lay, cls, state, moving):
    col = 100 / n
    stacked = cls == "narrow"
    y = lay.base + (24 if stacked else 29)
    chip = f"c-{cls}-{state}"
    rect = (f'<rect x="{fmt(100 - col)}%" y="{fmt(lay.base + 6)}" width="{fmt(col)}%" '
            f'height="{fmt(lay.band - 5)}"')
    c.add(f'<clipPath id="{chip}">{rect}/></clipPath>{rect} fill="{theme.paper}"/>')

    first = len(shown) - n
    for fill, clip in ((theme.paper, ""), (theme.blue, f' clip-path="url(#{chip})"')):
        # the white copy stops at the marker; the blue copy only shows inside it
        with c.group(f'fill="{fill}"{clip}'), c.group('x="0%" overflow="visible"', tag="svg"):
            if moving:
                def at(steps_left):
                    return f"{fmt(steps_left * col)}%"
                frames = [(0.0, at(STEPS), motion.CUT), (START + FLIP, at(STEPS), motion.CUT)]
                frames += [(START + FLIP * (s + 1), at(STEPS - s), motion.SNAP) for s in range(1, STEPS)]
                frames += [(CUT_AT, at(1), motion.CUT), (CUT_AT + CUT_TIME, at(0), motion.SNAP),
                           (motion.RESET, at(0), motion.CUT), (motion.CYCLE, at(STEPS), motion.SNAP)]
                c.add(motion.animate("x", frames))
            for j, day in enumerate(shown if moving else shown[-n:]):
                column = j - first if moving else j
                x = f"{fmt((column + 0.5) * col)}%"
                for k, part in enumerate(_labels(day, stacked)):
                    c.text(x, y + k * 18, part, "strong" if clip else "label", 15, anchor="middle")


# ── The cut: three leaning slivers of bare page that slice yesterday off the slab ──
BLADE_FROM, BLADE_TO = 1.05, -0.3       # travel, in widths of the image
BLADE_LEAN, BLADE_WIDTH = 0.16, 0.075


def _blade_over(x):
    """When the wide blade covers the point `x` (0 left, 1 right)."""
    middle = (BLADE_LEAN + BLADE_WIDTH) / 2
    return CUT_AT + CUT_TIME * (BLADE_FROM + middle - x) / (BLADE_FROM - BLADE_TO)


def _cut(c, theme, lay):
    u, tall = lay.units, H + 90
    away, gone = fmt(u * BLADE_FROM), fmt(u * BLADE_TO)
    with c.fluid(u, f'fill="{theme.page}"'):
        for width, late in ((BLADE_WIDTH, 0.0), (0.02, 0.05), (0.006, 0.08)):
            start = CUT_AT + late
            with c.group(f'x="{away}" overflow="visible" width="{fmt(u)}" height="{tall}"', tag="svg"):
                c.add(motion.animate("x", [(0.0, away, motion.CUT), (start, away, motion.CUT),
                                           (start + CUT_TIME, gone, motion.CUT), (motion.CYCLE, gone, motion.CUT)]))
                c.add(f'<path d="M{fmt(u * BLADE_LEAN)} 0h{fmt(u * width)}L{fmt(u * width)} {tall}H0Z"/>')
