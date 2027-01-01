# ── Ticker tape: latest releases and merges on a strip of paper ─────────────
# The strip tilts against the hero above it, and its slashes lean like the blade.

from math import ceil

from . import fonts
from .canvas import Canvas, fmt
from .theme import contrast

H = 70
TILT = 1.8          # degrees the strip falls to the right
TOP, BAND = 5, 36   # the strip's upper edge at the left, and its height
SIZE = 15.5
GAP = 46            # space between headlines, with a slash in the middle
SPEED = 46          # px per second
WIDEST = 1000       # the strip must stay covered with text up to this width


def _run(c, headlines, x0, ticker_fill, text_fill) -> float:
    """One pass of every headline from x0; returns its width."""
    x, y = x0, TOP + BAND / 2 + SIZE * 0.35
    for h in headlines:
        c.text(x, y, h["ticker"], "strong", SIZE, ticker_fill)
        x += fonts.measure(h["ticker"], "strong", SIZE) + 9
        c.text(x, y, h["text"], "label", SIZE, text_fill)
        x += fonts.measure(h["text"], "label", SIZE) + GAP
        mid = x - GAP / 2
        c.add(f'<path fill="{ticker_fill}" d="M{fmt(mid + 2)} {TOP + 9}h5L{fmt(mid - 2)} {TOP + BAND - 9}h-5Z"/>')
    return x - x0


def build(theme, headlines) -> str:
    c = Canvas(H, "Latest: " + "; ".join(f"{h['ticker']} {h['text']}" for h in headlines) + ".")
    ticker = theme.blue if contrast(theme.blue, theme.ink) >= 4.5 else theme.deep      # whichever reads on the strip
    with c.group(f'transform="skewY({TILT})"'):
        c.add(f'<rect y="{TOP}" width="100%" height="{BAND}" fill="{theme.ink}"/>')
        with c.group('class="crawl"'):
            width = _run(c, headlines, 14, ticker, theme.page)
            for k in range(1, ceil(WIDEST / width) + 1):           # enough copies that the loop has no seam
                _run(c, headlines, 14 + width * k, ticker, theme.page)
    c.style(f".crawl{{animation:crawl {fmt(width / SPEED)}s linear infinite}}"
            f"@keyframes crawl{{to{{transform:translateX(-{fmt(width)}px)}}}}")
    return c.render()
