# ── Ticker tape: real project headlines crawling right to left ──────────────
# The headline run is drawn twice, side by side, and slid left by exactly one
# run width, so the loop is seamless. With reduced motion it simply sits still.

from . import fonts
from .canvas import Canvas, fmt
from .draw import panel, triangle

W, H = 860, 40
NARROW_BELOW = 480  # rendered px; on a phone the tape is about 340px wide
GAP = 30            # space around each separator triangle

# ── Per layout: (font size, baseline, crawl speed in px per second) ──
# Speeds are in the SVG's own units; a phone draws them at about 0.4x, so the
# narrow tape moves more units per second to crawl at a similar on-screen pace.
LAYOUTS = {"wide": (14.5, 25.5, 42), "narrow": (27, 30, 95)}


def _run(c, theme, headlines, x0, y, size):
    """Draw one pass of every headline starting at x0; return the run width."""
    x = x0
    for h in headlines:
        c.text(x, y, h["ticker"], "label_b", size, theme.gold, tracking=0.4)
        x += fonts.measure(h["ticker"], "label_b", size, 0.4 / size) + size * 0.55
        c.text(x, y, h["text"], "label", size, theme.ink)
        x += fonts.measure(h["text"], "label", size) + GAP * size / 14.5
        c.add(triangle(x - GAP * size / 29, y - size * 0.34, size * 0.48, theme.up or theme.muted, up=True))
    return x - x0


def _crawl(c, theme, headlines, layout):
    """Two identical runs inside one sliding group, so the loop is seamless."""
    size, y, speed = LAYOUTS[layout]
    start = len(c.parts)
    run_w = _run(c, theme, headlines, 24, y, size)
    _run(c, theme, headlines, 24 + run_w, y, size)
    inner = "".join(c.parts[start:])
    del c.parts[start:]
    c.style(
        f".crawl-{layout}{{animation:crawl-{layout} {fmt(run_w / speed)}s linear infinite}}"
        f"@keyframes crawl-{layout}{{to{{transform:translateX(-{fmt(run_w)}px)}}}}"
    )
    c.add(f'<g class="{layout}"><g class="crawl-{layout}">{inner}</g></g>')


def build(theme, headlines) -> str:
    c = Canvas(W, H, title="Ticker tape",
               desc=" | ".join(f"{h['ticker']}: {h['text']}" for h in headlines))
    c.narrow_below(NARROW_BELOW)
    c.add(panel(W, H, theme, radius=6))

    # ── Fade both edges so text slides in and out instead of being cut ──
    c.add(
        '<defs><linearGradient id="fade" x1="0" x2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".06" stop-color="#fff"/><stop offset=".94" stop-color="#fff"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<mask id="edges"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask></defs>'
    )
    start = len(c.parts)
    for layout in LAYOUTS:
        _crawl(c, theme, headlines, layout)
    inner = "".join(c.parts[start:])
    del c.parts[start:]
    c.add(f'<g mask="url(#edges)">{inner}</g>')
    return c.render()
