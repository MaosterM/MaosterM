# ── Ticker tape: latest releases and merges on a strip of paper ─────────────
# The strip tilts against the hero above it, and its slashes lean like the
# blade. It holds each headline still and snaps to the next, because a headline
# is easier to read when it is not moving.

from math import ceil

from . import fonts, motion
from .canvas import Canvas, fmt
from .theme import contrast

H = 70
TILT = 1.8          # degrees the strip falls to the right
TOP, BAND = 5, 36   # the strip's upper edge at the left, and its height
SIZE = 15.5
INSET = 14          # where the current headline starts
GAP = 46            # space between headlines, with a slash in the middle
SLIDE = 0.5         # seconds to move on to the next headline
WIDEST = 1000       # the strip must stay covered with text up to this width


def _run(c, headlines, x0, ticker_fill, text_fill) -> list[float]:
    """One pass of every headline from x0; returns where each one starts, and where the next pass would."""
    x, y, starts = x0, TOP + BAND / 2 + SIZE * 0.35, []
    for h in headlines:
        starts.append(x)
        c.text(x, y, h["ticker"], "strong", SIZE, ticker_fill, clear=False)
        x += fonts.measure(h["ticker"], "strong", SIZE) + 9
        c.text(x, y, h["text"], "label", SIZE, text_fill, clear=False)
        x += fonts.measure(h["text"], "label", SIZE) + GAP
        mid = x - GAP / 2
        c.add(f'<path fill="{ticker_fill}" d="M{fmt(mid + 2)} {TOP + 9}h5L{fmt(mid - 2)} {TOP + BAND - 9}h-5Z"/>')
    return starts + [x]


def build(theme, headlines, y=0, back=None) -> str:
    c = Canvas(H, "Latest: " + "; ".join(f"{h['ticker']} {h['text']}" for h in headlines) + ".", back)
    ticker = theme.blue if contrast(theme.blue, theme.ink) >= 4.5 else theme.deep      # whichever reads on the strip
    with c.group(f'transform="skewY({TILT})"'):
        c.add(f'<rect y="{TOP}" width="100%" height="{BAND}" fill="{theme.ink}"/>')
        for state in ("move", "rest"):
            with c.only(state), c.group("" if state == "rest" else 'transform="translate(0 0)"'):
                starts = _run(c, headlines, INSET, ticker, theme.page)
                width = starts[-1] - INSET
                if state == "rest":
                    copies = ceil(WIDEST / width) - 1
                else:
                    copies = ceil(WIDEST / width)            # one extra pass, so the last snap lands on the first headline
                    c.add(motion.animate("transform", _snaps(starts, motion.hit(y + H / 2)), kind="translate"))
                for k in range(1, copies + 1):
                    _run(c, headlines, INSET + width * k, ticker, theme.page)
    return c.render()


def _snaps(starts, first):
    """Move on by one headline at a time, the first when the shock arrives, evenly through the cycle."""
    dwell = motion.CYCLE / (len(starts) - 1)
    frames = []
    for k, (here, there) in enumerate(zip(starts, starts[1:])):
        at = first + k * dwell
        frames += [(at, f"{fmt(INSET - here)} 0", ""), (at + SLIDE, f"{fmt(INSET - there)} 0", motion.SNAP)]
    return frames
