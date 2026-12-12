# ── Section banners: README headings drawn in the same type and palette ─────
# A heading in Archivo, a one-line note under it, and a gold rule ending in a
# small run of candles. Transparent background, so it sits on GitHub's page.
# On load the rule draws toward the candles, then they print left to right,
# once, with the hero's easing. Reduced motion shows the finished banner.

import random

from . import fonts
from .canvas import Canvas, fmt

W, H = 860, 74
NARROW_BELOW = 480      # rendered px; on a phone the banner is about 340px wide

# ── Motion timing (ms): the rule draws, and the candles start as it arrives ──
RULE_DELAY, RULE_MS = 150, 700
CANDLE_DELAY, CANDLE_STEP = 650, 70
EASE = "cubic-bezier(.2,.75,.25,1)"   # same curve as the hero's candles


def _heading(c, theme, title, size, baseline, rule_y, candles_x):
    """The heading and the gold rule that runs from its end to the candles."""
    c.text(2, baseline, title, "display", size, theme.ink)
    title_w = fonts.measure(title, "display", size)
    x1 = title_w + 18
    c.add(f'<line class="rule" style="transform-origin:{fmt(x1)}px {rule_y}px" x1="{fmt(x1)}" '
          f'x2="{fmt(candles_x - 12)}" y1="{rule_y}" y2="{rule_y}" stroke="{theme.gold}" stroke-width="1.2"/>')


def build(theme, section) -> str:
    c = Canvas(W, H, title=section["title"], desc=section["note"])
    c.narrow_below(NARROW_BELOW)
    c.style(
        f".rule{{animation:draw {RULE_MS}ms {EASE} {RULE_DELAY}ms backwards}}"
        "@keyframes draw{from{transform:scaleX(0)}}"
        f".k{{animation:print .42s {EASE} backwards}}"
        "@keyframes print{from{transform:scaleY(0);opacity:0}}"
    )
    rng = random.Random(section["slug"])                  # each banner gets its own fixed candles
    candles_x = W - 7 * 13 - 4                             # seven mini candles on the right

    # ── Desktop: heading, rule and the note under them ──
    with c.only("wide"):
        _heading(c, theme, section["title"], 26, 34, 24, candles_x)
        c.text(2, 60, section["note"], "label", 15, theme.muted)

    # ── Phone: a heading big enough to read, no note ──
    with c.only("narrow"):
        _heading(c, theme, section["title"], 46, 56, 38, candles_x)

    # ── Mini candles: a small up-trend, last one gold ──
    price = 50.0
    for i in range(7):
        close = price - rng.uniform(2.5, 6) + rng.uniform(-3, 3)
        x = candles_x + i * 13
        top, bot = min(price, close), max(price, close)
        colour = theme.gold if i == 6 else ((theme.up or theme.ink) if close < price else theme.red)
        c.add(f'<g class="k" style="transform-origin:{fmt(x)}px {fmt(price)}px;'   # grows from its open
              f'animation-delay:{CANDLE_DELAY + i * CANDLE_STEP}ms">'
              f'<line x1="{fmt(x)}" x2="{fmt(x)}" y1="{fmt(top - rng.uniform(2, 4))}" '
              f'y2="{fmt(bot + rng.uniform(2, 4))}" stroke="{colour}" stroke-width="1.2"/>'
              f'<rect x="{fmt(x - 3.8)}" y="{fmt(top)}" width="7.6" height="{fmt(max(bot - top, 3))}" '
              f'fill="{colour}" rx=".8"/></g>')
        price = close
    return c.render()
