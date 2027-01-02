# ── Stack: one slab cut in two, languages on the dark side, tools on the light one ──
# A language is as tall as its share of the code in the public repos, measured
# every night. The ones used elsewhere come from profile.toml and share one
# height, because nothing measures them. The ones still planned are empty
# outlines, and fill in by themselves the day they show up in the code.
#
# The slab closes when the charts drop. Once the wave has passed, a slash cuts
# it open again.

from contextlib import contextmanager
from dataclasses import dataclass

from . import fonts, motion
from .canvas import Canvas, fmt
from .letters import letter
from .theme import COBALT, CYAN, DIM, NIGHT, PAPER

H = 318
BIGGEST = 5                 # languages shown with their share
LANGUAGES, TOOLS = "Languages, by share of my public code", "Frameworks and tools"

# GitHub counts file types; these belong together, or are not languages at all
SAME = {"Jupyter Notebook": "Python", "HTML": "HTML/CSS", "CSS": "HTML/CSS", "SCSS": "HTML/CSS", "PLpgSQL": "SQL",
        "TSQL": "SQL", "PLSQL": "SQL", "PowerShell": "Shell", "Batchfile": "Shell"}
IGNORE = {"Dockerfile", "Makefile", "Procfile"}


@dataclass(frozen=True)
class Side:
    corners: tuple          # its plane: four (percent, px), clockwise from the top left
    tilt: float             # degrees, around its own middle
    shut: tuple             # px it moves to close the cut
    label: float            # baseline of its label
    rows: tuple             # languages: a baseline for each row; tools: top and bottom of the block


@dataclass(frozen=True)
class Layout:
    units: float            # the page width, in px, this layout is drawn for
    low: float              # the shortest and the tallest a measured language can be
    high: float
    caption: float          # size of the small words on top of the names
    lean: float             # degrees the labels are off by
    languages: Side
    tools: Side
    slash: tuple            # four corners, like a plane
    away: tuple             # (percent, px) along the cut, from its place to out of sight


LAYOUTS = {
    "wide": Layout(846, 28, 78, 13, -2,
                   Side(((0.7, 30), (56.6, 20), (47.6, 290), (1.7, 300)), -1.6, (7.6, 0), 26, (150, 211, 269)),
                   Side(((58.4, 20), (99.3, 30), (98.4, 296), (49.4, 290)), 1.4, (-7.6, 0), 38, (62, 272)),
                   ((57.2, 2), (58.5, 2), (48.8, 308), (47.5, 308)), (9.7, -308)),
    "narrow": Layout(309, 18, 36, 11.5, -0.4,
                     Side(((0.8, 24), (99.4, 20), (98.8, 164), (1.4, 178)), -1.3, (0, 5.5), 20, (80, 120, 158)),
                     Side(((1.2, 189), (99.0, 175), (99.2, 307), (0.8, 313)), -1.3, (0, -5.5), 187, (203, 302)),
                     ((-1, 181), (101, 166), (101, 172), (-1, 188)), (-102, 15)),
}


def sort_out(measured, also, planned):
    """([(name, share)] of the biggest, [other names used], [names only planned])."""
    sizes = {}
    for name, size in measured:
        if name not in IGNORE:
            name = SAME.get(name, name)
            sizes[name] = sizes.get(name, 0) + size
    total = sum(sizes.values())
    shares = sorted(((name, size / total) for name, size in sizes.items()), key=lambda item: -item[1])
    big = [(name, share) for name, share in shares[:BIGGEST] if share >= 0.005]      # never a "0%"
    known, started = dict(big), [name for name in planned if has_started(sizes.get(name, 0), total)]
    used = [name for name in dict.fromkeys([*also, *started]) if name not in known]
    return big, used, [name for name in planned if name not in known and name not in started]


def has_started(size, total) -> bool:
    """Whether a planned language counts as used: `size` is its bytes of public code, out of `total`."""
    # TODO(human): one small file is enough for now. Decide how much code it should take.
    return size > 0


def describe(big, used, planned, tools) -> str:
    """The slab in words, for the image's alt text."""
    lists = ((LANGUAGES, [f"{name} {share:.0%}" for name, share in big]), ("Also used", used), ("Next", planned),
             (TOOLS, [name for row in tools for name in row]))
    return " ".join(f"{title}: {', '.join(names)}." for title, names in lists if names)


def build(measured, stack, y, scene) -> str:
    big, used, planned = sort_out(measured, stack["also"], stack["next"])
    c = Canvas(H, describe(big, used, planned, stack["tools"]), scene, narrow_below=640, calm=True)
    for cls, lay in LAYOUTS.items():
        # the names rise while the wave covers them; the cut comes right behind it
        for state, rise, cut in (("rest", 0, 0), ("move", motion.hit(y + 90), motion.hit(y + H) + 0.06)):
            with c.only(cls), c.only(state):
                with _half(c, lay.languages, NIGHT, CYAN, cut):
                    _languages(c, big, used, planned, lay, rise)
                    _label(c, lay.languages, LANGUAGES, lay.lean)
                _slash(c, lay, cut)
                with _half(c, lay.tools, PAPER, COBALT, cut):
                    _tools(c, stack["tools"], lay)
                    _label(c, lay.tools, TOOLS, lay.lean)
    return c.render()


# ── The two halves, and the cut between them. Without a time for the cut, everything stands still ──
def _plane(corners, fill) -> str:
    return f'<path fill="{fill}" d="M{"L".join(f"{fmt(float(x))} {fmt(float(y))}" for x, y in corners)}Z"/>'


@contextmanager
def _half(c, side, fill, edge, cut):
    """One plane. Everything drawn inside tilts with it, and travels with it when the slab closes."""
    (x, y), still = side.shut, "0 0"
    slipped = [(px + dx, py + dy) for (px, py), (dx, dy) in zip(side.corners, ((-0.3, 8), (0.3, -6), (0.5, 8), (-0.7, 5)))]
    with c.group(""):
        if cut:
            shut, wide = f"{x} {y}", f"{-x / 2} {-y / 2}"
            c.add(motion.animate("transform", [
                (motion.DROP, still, ""), (motion.DROP + 0.2, shut, motion.SNAP), (cut + 0.05, shut, ""),
                (cut + 0.19, wide, motion.SNAP), (cut + 0.37, still, motion.SETTLE)], "translate"))
        with c.fluid(100):
            c.add(_plane(slipped, edge) + _plane(side.corners, fill))
        middle = sum(px for px, _ in side.corners) / 4
        with c.group(f'style="transform:skewY({side.tilt}deg);transform-origin:{fmt(middle)}% 0"'):
            yield


def _slash(c, lay, cut):
    with c.fluid(100), c.group(""):
        if cut:
            away = f"{lay.away[0]} {lay.away[1]}"
            c.add(motion.animate("transform", [(motion.DROP, "0 0", ""), (motion.DROP + 0.2, away, motion.SNAP), (cut, away, ""),
                                               (cut + 0.16, "0 0", motion.SNAP)], "translate"))
        c.add(_plane(lay.slash, CYAN))


# ── Type: names set to fill a row exactly, and the rows follow the slant of the cut ──
PAD = 2.3                   # percent between a plane's edge and the type on it
SPACE = 1.15                # between two names, counted in letters
THIN = {".": 0.45, "/": 0.7, "-": 0.6, "'": 0.4, " ": 0.8}      # characters that need less than a letter's room


def _length(name) -> float:
    return sum(THIN.get(ch, 1) for ch in name)


def _between(side, top, bottom):
    """Where a row starts and ends, in percent. The cut leans like a slash, so it is nearest at these two heights."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = side.corners
    return (ax + (dx - ax) * (top - ay) / (dy - ay) + PAD,
            bx + (cx - bx) * (bottom - by) / (cy - by) - PAD)


def _row(names, side, baseline, tallest, units):
    """[(name, x, pitch)] in units, for names that share a line."""
    if not names:
        return []
    left, right = (edge / 100 * units for edge in _between(side, baseline - tallest, baseline))
    pitch = (right - left) / (sum(map(_length, names)) + SPACE * (len(names) - 1))
    pitch = min(pitch, tallest)                              # a short row stays in proportion instead of filling the line
    out = []
    for name in names:
        out.append((name, left, pitch))
        left += (_length(name) + SPACE) * pitch
    return out


def _word(name, x, baseline, pitch, height) -> str:
    """Path data for a name: every letter a bar of the same height."""
    out = []
    for ch in name.upper():
        room = THIN.get(ch, 1) * pitch
        if ch != " ":
            out.append(letter(ch, room - pitch * 0.08, height, x, baseline))
        x += room
    return "".join(out)


def _languages(c, big, used, planned, lay, rise):
    side, bars, high = lay.languages, [], lay.high
    if big[2:]:                                              # one scale for both rows, set so the second never grows into the first
        room = side.rows[1] - side.rows[0] - lay.caption * 0.72 - 9
        high = min(high, lay.low + (room - lay.low) * big[0][1] / big[2][1])
    for names, baseline in ((big[:2], side.rows[0]), (big[2:], side.rows[1])):
        heights = [lay.low + (high - lay.low) * share / big[0][1] for _, share in names]
        placed = _row([name for name, _ in names], side, baseline, max(heights, default=0), lay.units)
        bars += [(*spot, baseline, height, f"{share:.0%}") for spot, height, (_, share) in zip(placed, heights, names)]

    def motion_of(k, height, kind, pose):
        at = rise + k * 0.06
        return motion.animate("transform", [
            (motion.DROP, pose(height), ""), (motion.DROP + 0.25, pose(lay.low), motion.SNAP), (at, pose(lay.low), ""),
            (at + 0.18, pose(height + 5), motion.SNAP), (at + 0.34, pose(height), motion.SETTLE)], kind) if rise else ""

    with c.fluid(lay.units, f'fill="{PAPER}"'):
        for k, (name, x, pitch, baseline, height, _) in enumerate(bars):
            with c.group(f'transform="translate(0 {baseline})"'), c.group(""):
                c.add(motion_of(k, height, "scale", lambda h: f"1 {fmt(h / height)}")
                      + c.shape(_word(name, x, 0, pitch, height)))
    for k, (_, x, _, baseline, height, share) in enumerate(bars):    # the share rides on top of the first letter
        with c.group(""):
            c.add(motion_of(k, height, "translate", lambda h: f"0 {fmt(height - h)}"))
            _caption(c, lay, x, baseline - height, share)

    baseline = side.rows[2]
    for k, (name, x, pitch) in enumerate(_row([*used, *planned], side, baseline, lay.low, lay.units)):
        hollow = k >= len(used)
        with c.fluid(lay.units, f'fill="none" stroke="{CYAN}" stroke-width="1.6"' if hollow else f'fill="{DIM}"'):
            c.add(c.shape(_word(name, x, baseline, pitch, lay.low), ' vector-effect="non-scaling-stroke"' if hollow else ""))
        if k in (0, len(used)):
            _caption(c, lay, x, baseline - lay.low, "next" if hollow else "also used")


def _tools(c, rows, lay):
    (top, bottom), side = lay.tools.rows, lay.tools
    step = (bottom - top) / max(1, len(rows))
    tall = step * 0.79
    with c.fluid(lay.units, f'fill="{COBALT}"'):
        for k, names in enumerate(rows):
            baseline = top + k * step + tall
            for name, x, pitch in _row(names, side, baseline, tall, lay.units):
                c.add(c.shape(_word(name, x, baseline, pitch, tall)))


def _caption(c, lay, x, top, text):
    c.text(f"{x / lay.units * 100:.2f}%", top - 6, text, "strong", lay.caption, CYAN, clear=False)


def _label(c, side, text, lean):
    """A strip stuck over the plane's upper edge by hand."""
    width = fonts.measure(text, "strong", 14)
    with (c.group(f'x="{fmt(_between(side, side.label, 0)[0])}%" y="{side.label}" overflow="visible"', tag="svg"),
          c.group(f'transform="rotate({lean})"')):
        c.add(f'<path fill="{CYAN}" d="M-10 -14L{fmt(width + 11)} -16L{fmt(width + 8)} 7L-8 6Z"/>')
        c.text(0, 0, text, "strong", 14, NIGHT, clear=False)
