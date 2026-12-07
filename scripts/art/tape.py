# ── Ticker tape: real project headlines crawling right to left ──────────────
# The headline run is drawn twice, side by side, and slid left by exactly one
# run width, so the loop is seamless. With reduced motion it simply sits still.

from . import fonts
from .canvas import Canvas, fmt
from .draw import panel, triangle

W, H = 860, 40
SIZE = 14.5
GAP = 30            # space around each separator triangle
SPEED = 42          # px per second


def _run(c, theme, headlines, x0, y):
    """Draw one pass of every headline starting at x0; return the run width."""
    x = x0
    for h in headlines:
        c.text(x, y, h["ticker"], "label_b", SIZE, theme.gold, tracking=0.4)
        x += fonts.measure(h["ticker"], "label_b", SIZE, 0.4 / SIZE) + 8
        c.text(x, y, h["text"], "label", SIZE, theme.ink)
        x += fonts.measure(h["text"], "label", SIZE) + GAP
        c.add(triangle(x - GAP / 2, y - 5, 7, theme.up or theme.muted, up=True))  # separator
    return x - x0


def build(theme, headlines) -> str:
    c = Canvas(W, H, title="Ticker tape",
               desc=" | ".join(f"{h['ticker']}: {h['text']}" for h in headlines))
    c.add(panel(W, H, theme, radius=6))

    # ── Fade both edges so text slides in and out instead of being cut ──
    c.add(
        '<defs><linearGradient id="fade" x1="0" x2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".06" stop-color="#fff"/><stop offset=".94" stop-color="#fff"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<mask id="edges"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask></defs>'
    )

    # ── Two identical runs inside one sliding group ──
    start = len(c.parts)
    run_w = _run(c, theme, headlines, 24, 25.5)
    _run(c, theme, headlines, 24 + run_w, 25.5)
    inner = "".join(c.parts[start:])
    del c.parts[start:]

    duration = run_w / SPEED
    c.style(
        f".crawl{{animation:crawl {fmt(duration)}s linear infinite}}"
        f"@keyframes crawl{{to{{transform:translateX(-{fmt(run_w)}px)}}}}"
    )
    c.add(f'<g mask="url(#edges)"><g class="crawl">{inner}</g></g>')
    return c.render()
