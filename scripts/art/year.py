# ── Year: the total, and a word with one letter per month ───────────────────
# GitHub's yearly calendar touches 13 months: the same month last year through
# this one. CONTRIBUTIONS has 13 letters.

import datetime as dt
from dataclasses import dataclass
from math import sqrt

from . import hero, motion
from .canvas import Canvas, fmt
from .letters import letter

H = 372
WORD = "CONTRIBUTIONS"
START = hero.DONE + 0.6     # the last thing on the page to land


@dataclass(frozen=True)
class Layout:
    units: float
    skew: float
    base: float
    low: float
    high: float
    total_y: float
    total_size: float
    month: float            # size of the month labels
    figure: float


WIDE = Layout(831, 4.0, 328, 66, 190, 100, 92, 15, 16)
NARROW = Layout(309, 5.5, 320, 42, 200, 86, 64, 11.5, 12)


def months(days, n=len(WORD)):
    """[(first letter-ready label, contributions)] for the last n calendar months, this one included."""
    totals = {}
    for d in days:
        totals[d["date"][:7]] = totals.get(d["date"][:7], 0) + d["count"]
    last = dt.date.fromisoformat(days[-1]["date"]).replace(day=1)
    keys = []
    for _ in range(n):
        keys.append(last)
        last = (last - dt.timedelta(days=1)).replace(day=1)
    return [(f"{k:%b}", totals.get(f"{k:%Y-%m}", 0)) for k in reversed(keys)]


def build(theme, live) -> str:
    data = months(live["days"])
    total = sum(d["count"] for d in live["days"])
    langs = [name for name, _ in live["languages"][:3]]
    c = Canvas(H, f"{total:,} contributions in the last twelve months" + (f", mostly {_list(langs)}." if langs else "."))
    for cls, lay in (("wide", WIDE), ("narrow", NARROW)):
        with c.only(cls), c.group(f'transform="skewY(-{fmt(lay.skew)})"'):
            c.text(4, lay.total_y, f"{total:,}", "head", lay.total_size, theme.ink)
            _word(c, theme, data, lay)
            _axis(c, theme, data, lay, cls)
            if langs and cls == "wide":
                c.text("99.5%", lay.base + 54, f"Mostly {_list(langs)}.", "label", 15, theme.dim, anchor="end")
    return c.render()


def _list(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


# ── Letters rise month by month, oldest first, so the year is drawn in the order it happened ──
def _word(c, theme, data, lay):
    n = len(WORD)
    col = lay.units / n
    peak = max(1, *(v for _, v in data))

    def d(i, count, over=0, digits=1):
        h = lay.low + (lay.high - lay.low) * sqrt(count / peak)
        return letter(WORD[i], col * 0.92, h + over, (i + 0.04) * col, lay.base, digits)

    with c.fluid(lay.units, f'fill="{theme.blue}"'):
        for i in range(n):
            count = data[i][1]
            pose, flat = d(i, count), d(i, 0)
            c.add(f'<path class="rest" d="{pose}"/>')
            at = START + i * 0.05
            frames = [(0.0, flat, motion.CUT), (at, flat, motion.CUT), (at + 0.2, d(i, count, 8, 0), motion.SNAP),
                      (at + 0.36, pose, motion.SETTLE), (motion.RESET, pose, motion.CUT),
                      (motion.CYCLE, flat, motion.SNAP)]
            c.add(f'<path class="move" d="{pose}">{motion.animate("d", frames) if count else ""}</path>')


def _axis(c, theme, data, lay, cls):
    n = len(WORD)
    peak = max(1, *(v for _, v in data))
    c.add(f'<rect y="{fmt(lay.base + 7)}" width="100%" height="2" fill="{theme.blue}"/>')
    shown = START + n * 0.05 + 0.3
    crowded = cls == "narrow" and peak >= 1000               # four figures don't fit side by side on a phone
    for i, (label, count) in enumerate(data):
        x = f"{(i + 0.5) / n * 100:.2f}%"
        now = i == n - 1
        text = label[0] if cls == "narrow" else label        # J F M on a phone, Jan Feb Mar on a desktop
        c.text(x, lay.base + 28, text, "strong" if now else "label", lay.month, theme.ink if now else theme.dim,
               anchor="middle")
        if count and (not crowded or now or count == peak):
            y = lay.base - lay.low - (lay.high - lay.low) * sqrt(count / peak) - 8
            for state in ("move", "rest"):
                with c.group(f'class="{state}"' + (' opacity="0"' if state == "move" else "")):
                    if state == "move":
                        c.add(motion.animate("opacity", [(0.0, 0, motion.CUT), (shown, 0, motion.CUT),
                                                         (shown + 0.15, 1, motion.SNAP),
                                                         (motion.RESET - 0.2, 1, motion.CUT), (motion.RESET, 0, motion.CUT)]))
                    c.text(x, y, f"{count:,}", "strong", lay.figure, theme.ink, anchor="middle")
