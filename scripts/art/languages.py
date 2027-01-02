# ── Languages: a card where a taller name is a bigger share of the code ─────
# The biggest languages in the public repos are measured every night and drawn
# as type. The ones known a little come from profile.toml and stay plain text.

from dataclasses import dataclass

from . import fonts, motion
from .canvas import fmt
from .letters import letter
from .theme import CYAN, DIM, NIGHT, PAPER

BIGGEST = 3                 # names drawn as type
SPACE = 1.15                # between two names, counted in letters
TITLE = "Languages in my public repos"

# GitHub counts file types; these belong together, or are not languages at all
SAME = {"Jupyter Notebook": "Python", "HTML": "HTML/CSS", "CSS": "HTML/CSS", "SCSS": "HTML/CSS", "PLpgSQL": "SQL",
        "TSQL": "SQL", "PLSQL": "SQL", "PowerShell": "Shell", "Batchfile": "Shell"}
IGNORE = {"Dockerfile", "Makefile", "Procfile"}


@dataclass(frozen=True)
class Layout:
    left: float             # the card's sides, in percent of the page's width
    right: float
    top: float              # px down the image; every y below is measured from here
    tall: float
    tilt: float
    units: float            # the page width, in px, this layout is drawn for
    rows: tuple             # (first name, one past the last, baseline) for each line of names
    low: float
    high: float
    also: float             # baseline of the plain text
    text: float
    measure: float          # the longest line of it, in px


LAYOUTS = {
    "wide": Layout(31, 98.6, 20, 121, 1.5, 831, ((0, 3, 86),), 21, 56, 107, 15, 345),
    "narrow": Layout(1.2, 98.8, 76, 139, 1.0, 309, ((0, 2, 64), (2, 3, 107)), 17, 36, 125, 13, 284),
}


def ranked(measured, also):
    """([(name, share of the code)] for the biggest, and the names in `also` that are not among them)."""
    sizes = {}
    for name, size in measured:
        if name not in IGNORE:
            name = SAME.get(name, name)
            sizes[name] = sizes.get(name, 0) + size
    total = sum(sizes.values())
    big = sorted(((name, size / total) for name, size in sizes.items()), key=lambda item: -item[1])[:BIGGEST]
    return big, [name for name in also if name not in dict(big)]


def describe(big, rest) -> str:
    """The card in words, for the image's alt text."""
    if not big:
        return ""
    return f"{TITLE}: {', '.join(f'{name} {share:.0%}' for name, share in big)}. {_also(rest)}".strip()


def _also(rest) -> str:
    if len(rest) < 2:
        return f"I also know some {rest[0]}." if rest else ""
    return f"I also know some {', '.join(rest[:-1])} and {rest[-1]}."


def card(c, big, rest, cls, y) -> None:
    """Draw the card on the "wide" or "narrow" layout of an image that starts `y` px down the page."""
    lay = LAYOUTS[cls]
    lines = fonts.wrap(_also(rest), "label", lay.text, lay.measure) if rest else []
    left, right, near = lay.left, lay.right, lay.tall + 16 * max(0, len(lines) - 1)
    far = lay.tall - 8                                       # the far side is shorter: the busiest months rise under it
    with c.group(f'style="transform:translateY({lay.top}px) skewY({lay.tilt}deg);'
                 f'transform-origin:{fmt((left + right) / 2)}% 0"'):
        with c.fluid(100):
            c.add(f'<path fill="{CYAN}" d="M{left + 0.6} 9L{right + 0.5} -5L{right - 0.3} {far + 5}L{left - 0.5} {near - 2}Z"/>'
                  f'<path fill="{NIGHT}" d="M{left} 2L{right} -2L{right - 0.9} {far}L{left + 0.9} {near}Z"/>')
        x0, room = left + 2.2, right - left - 4.8
        letters = max(sum(len(name) + SPACE for name, _ in big[a:b]) - SPACE for a, b, _ in lay.rows)
        pitch = min(lay.low, room / 100 * lay.units / letters)   # capped, or one short name would fill the card
        start = motion.hit(y + lay.top + 60)
        for a, b, baseline in lay.rows:
            x = x0 / 100 * lay.units
            for k, (name, share) in enumerate(big[a:b], a):
                height = lay.low + (lay.high - lay.low) * share / big[0][1]
                _name(c, name, f"{share:.0%}", x, baseline, pitch, height, lay, start + k * 0.07)
                x += (len(name) + SPACE) * pitch
        for i, line in enumerate(lines):
            c.text(f"{fmt(x0)}%", lay.also + i * 16, line, "label", lay.text, DIM, clear=False)
        _title(c, f"{fmt(x0)}%")


def _name(c, name, share, x, baseline, pitch, height, lay, at):
    """One name as a bar, with its share riding on top of the first letter."""
    def rise(kind, pose):
        return motion.animate("transform", [
            (motion.DROP, pose(height), ""), (motion.DROP + 0.25, pose(lay.low), motion.SNAP), (at, pose(lay.low), ""),
            (at + 0.18, pose(height + 5), motion.SNAP), (at + 0.34, pose(height), motion.SETTLE)], kind)

    word = "".join(letter(ch, pitch * 0.92, height, x + i * pitch) for i, ch in enumerate(name.upper()) if ch != " ")
    with c.fluid(lay.units, f'fill="{PAPER}"'), c.group(f'transform="translate(0 {baseline})"'):
        c.add(f'<path class="rest" d="{word}"/>'
              f'<g class="move">{rise("scale", lambda h: f"1 {fmt(h / height)}")}<path d="{word}"/></g>')
    for state in ("move", "rest"):
        with c.only(state):
            if state == "move":
                c.add(rise("translate", lambda h: f"0 {fmt(height - h)}"))
            c.text(f"{x / lay.units * 100:.2f}%", baseline - height - 6, share, "strong", 13.5, CYAN, clear=False)


def _title(c, x):
    """A label stuck over the card's upper edge."""
    width = fonts.measure(TITLE, "strong", 14)
    with c.group(f'x="{x}" y="3" overflow="visible"', tag="svg"), c.group('transform="rotate(-2)"'):
        c.add(f'<path fill="{CYAN}" d="M-10 -14L{fmt(width + 11)} -16L{fmt(width + 8)} 7L-8 6Z"/>')
        c.text(0, 0, TITLE, "strong", 14, NIGHT, clear=False)
