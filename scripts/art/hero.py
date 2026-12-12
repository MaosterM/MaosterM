# ── Hero: a candlestick chart that rallies out of a range and spells the name ─
# Each letter is drawn on a 9-row grid; every vertical run of a letter becomes
# one candle. Plain candles lead in from the bottom left and trail off to the
# top right, where a gold price tag carries the GitHub login.

import random

from . import fonts
from .canvas import Canvas, fmt
from .draw import panel, polyline

W, H = 860, 330
ROWS = 9            # letter grid height
PITCH = 13.0        # px between candle centres
ROW = 13.0          # px per letter-grid row
BODY = 9.6          # candle body width (wide enough that strokes read as letters)
TOP = 82.0          # y of letter row 0
CHART_X0 = 40.0     # first candle centre
AXIS_X = 740.0      # right price axis
VOL_BASE = 270.0    # volume bars grow up from here
NARROW_BELOW = 480  # rendered px; on a phone the hero is about 340px wide

# ── Letters as column runs: each tuple is (first_row, last_row) of one candle ──
GLYPHS = {
    "M": [[(0, 8)], [(0, 2)], [(2, 4)], [(3, 5)], [(2, 4)], [(0, 2)], [(0, 8)]],
    "I": [[(0, 8)], [(0, 8)]],
    "N": [[(0, 8)], [(0, 2)], [(2, 4)], [(4, 6)], [(6, 8)], [(0, 8)]],
    "G": [[(1, 7)], [(0, 1), (7, 8)], [(0, 0), (8, 8)], [(0, 0), (8, 8)],
          [(0, 0), (4, 4), (8, 8)], [(0, 0), (4, 4), (8, 8)], [(1, 2), (4, 7)]],
}
LETTER_GAP = 2      # empty columns between letters
LEAD_IN = 12        # plain candles before the name
TRAIL = 10          # plain candles after the name


# ── Candle model: y grows downward, so an "up" candle closes above its open ──
def _candle(x, open_y, close_y, rng, wick=(2, 7)):
    hi = min(open_y, close_y) - rng.uniform(*wick)
    lo = max(open_y, close_y) + rng.uniform(*wick)
    return {"x": x, "open": open_y, "close": close_y, "high": hi, "low": lo,
            "up": close_y < open_y}


def _walk(rng, n, x0, start, drift, spread):
    """Random walk of plain candles; drift < 0 trends up the screen."""
    out, price = [], start
    for i in range(n):
        close = price + drift + rng.uniform(-spread, spread)
        if abs(close - price) < 3:                        # avoid flat doji-only bodies
            close = price + (3 if rng.random() < 0.5 else -3)
        out.append(_candle(x0 + i * PITCH, price, close, rng))
        price = close
    return out


def _letters(word, x0, rng):
    out, x = [], x0
    for ch in word:
        for runs in GLYPHS[ch]:
            for r0, r1 in runs:
                top, bottom = TOP + r0 * ROW, TOP + (r1 + 1) * ROW - 2.5
                down = r1 - r0 <= 2 and rng.random() < 0.18  # a few short red candles keep it a real chart
                c = _candle(x, top if down else bottom, bottom if down else top, rng,
                            wick=(1.5, 4) if len(runs) > 1 else (2, 7))
                c["letter"] = True
                out.append(c)
            x += PITCH
        x += LETTER_GAP * PITCH
    return out, x - LETTER_GAP * PITCH


def _sma(candles, n=3):
    pts = []
    for i in range(len(candles)):
        window = candles[max(0, i - n + 1): i + 1]
        pts.append((candles[i]["x"], sum(c["close"] for c in window) / len(window)))
    return pts


def build(theme, person) -> str:
    rng = random.Random(20270401)                         # fixed seed: same chart every build
    c = Canvas(W, H, title=f"{person['name']} ({person['login']})",
               desc=f"A candlestick chart whose candles spell {person['ticker_word']}. "
                    f"{person['tagline']} {person['status']}.")

    # ── Motion: candles print left to right, then the average line and tag ──
    c.style(
        ".k,.v{animation:print .42s cubic-bezier(.2,.75,.25,1) backwards}"
        "@keyframes print{from{transform:scaleY(0);opacity:0}}"
        ".ma{stroke-dasharray:1;animation:draw 1.2s ease-out backwards}"
        "@keyframes draw{from{stroke-dashoffset:1}}"
        ".tag{animation:slide .5s ease-out 2.9s backwards}"
        "@keyframes slide{from{opacity:0;transform:translateX(-8px)}}"
        # crosshair: sweeps the chart once after the print, then fades out
        ".cross{opacity:0;animation:sweep 1.9s cubic-bezier(.45,0,.2,1) 3.2s both}"
        "@keyframes sweep{0%{opacity:0;transform:translateX(0)}12%{opacity:1}"
        "85%{opacity:1}100%{opacity:0;transform:translateX(var(--dx))}}"
    )
    c.narrow_below(NARROW_BELOW)

    # ── Ground, banknote texture, gridlines ──
    c.add(panel(W, H, theme))
    # terminal scanlines: one hairline every 3px across the panel, clipped to its corners
    c.add(f'<defs><pattern id="scan" width="6" height="3" patternUnits="userSpaceOnUse">'
          f'<rect width="6" height="1" fill="{theme.ink}" opacity="{fmt(theme.scanlines)}"/></pattern>'
          f'<clipPath id="panel"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="8"/></clipPath></defs>'
          f'<rect width="{W}" height="{H}" fill="url(#scan)" clip-path="url(#panel)"/>')
    for gy in (TOP - 4, TOP + 40, TOP + 84, TOP + 128, TOP + 172):
        c.add(f'<line x1="24" x2="{fmt(AXIS_X)}" y1="{fmt(gy)}" y2="{fmt(gy)}" '
              f'stroke="{theme.grid}" stroke-width="1"/>')
    c.add(f'<line x1="{fmt(AXIS_X)}" x2="{fmt(AXIS_X)}" y1="{fmt(TOP - 14)}" y2="{fmt(VOL_BASE)}" '
          f'stroke="{theme.muted}" stroke-width="1" opacity=".55"/>')

    # ── Candle series: lead-in, the name, trail ──
    lead = _walk(rng, LEAD_IN, CHART_X0, start=236, drift=-2.6, spread=7)
    name, x_end = _letters(person["ticker_word"], CHART_X0 + (LEAD_IN + 1) * PITCH, rng)
    trail = _walk(rng, TRAIL, x_end + 2 * PITCH, start=TOP + 52, drift=-2.2, spread=7)
    series = lead + name + trail

    # ── Volume bars under every candle ──
    vol = []
    for i, k in enumerate(series):
        hgt = rng.uniform(4, 15) * (1.5 if k.get("letter") else 1)   # volume spikes on the breakout
        delay = 120 + i * 44
        vol.append(
            f'<rect class="v" style="transform-origin:{fmt(k["x"])}px {fmt(VOL_BASE)}px;'
            f'animation-delay:{delay}ms" x="{fmt(k["x"] - BODY / 2)}" y="{fmt(VOL_BASE - hgt)}" '
            f'width="{fmt(BODY)}" height="{fmt(hgt)}" fill="{theme.grid}"/>')
    c.add("".join(vol))

    # ── Candles: wick line + body, grouped so they print together ──
    for i, k in enumerate(series):
        up_colour = (theme.up or theme.ink) if (theme.letters_up or not k.get("letter")) else theme.ink
        colour = up_colour if k["up"] else theme.red
        alpha = 1 if k.get("letter") else 0.5            # context candles stay quiet
        top, bot = min(k["open"], k["close"]), max(k["open"], k["close"])
        delay = 120 + i * 44
        c.add(
            f'<g class="k" opacity="{fmt(alpha)}" style="transform-origin:{fmt(k["x"])}px '
            f'{fmt(k["open"])}px;animation-delay:{delay}ms">'
            f'<line x1="{fmt(k["x"])}" x2="{fmt(k["x"])}" y1="{fmt(k["high"])}" y2="{fmt(k["low"])}" '
            f'stroke="{colour}" stroke-width="1.3"/>'
            f'<rect x="{fmt(k["x"] - BODY / 2)}" y="{fmt(top)}" width="{fmt(BODY)}" '
            f'height="{fmt(max(bot - top, 1.5))}" fill="{colour}" rx="1"/></g>')

    # ── Gold moving averages over the plain stretches ──
    line_delay = 120 + len(series) * 44
    for seg in (lead, trail):
        c.add(f'<path class="ma" pathLength="1" style="animation-delay:{line_delay}ms" '
              f'd="{polyline(_sma(seg))}" fill="none" stroke="{theme.gold}" '
              f'stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/>')

    # ── Last price: dashed level line and the gold tag on the axis ──
    last = trail[-1]
    tag_text = person["login"].upper()
    tag_w = fonts.measure(tag_text, "label_b", 12.5, 0.04) + 18
    ty = last["close"]
    c.add(f'<g class="tag"><line x1="{fmt(last["x"] + 6)}" x2="{fmt(AXIS_X)}" y1="{fmt(ty)}" '
          f'y2="{fmt(ty)}" stroke="{theme.gold}" stroke-dasharray="3 3"/>'
          f'<path d="M{fmt(AXIS_X + 2)},{fmt(ty)} L{fmt(AXIS_X + 10)},{fmt(ty - 11)} '
          f'L{fmt(AXIS_X + 10 + tag_w)},{fmt(ty - 11)} L{fmt(AXIS_X + 10 + tag_w)},{fmt(ty + 11)} '
          f'L{fmt(AXIS_X + 10)},{fmt(ty + 11)}Z" fill="{theme.gold}"/>'
          + c.text(AXIS_X + 18, ty + 4.5, tag_text, "label_b", 12.5, theme.on_gold,
                   tracking=0.5, wrap=False)
          + "</g>")

    # ── Crosshair: dashed gold lines riding along the candle highs ──
    first, dx = series[0], last["x"] - series[0]["x"]
    c.add(f'<g class="cross" style="--dx:{fmt(dx)}px">'
          f'<line x1="{fmt(first["x"])}" x2="{fmt(first["x"])}" y1="{fmt(TOP - 14)}" y2="{fmt(VOL_BASE)}" '
          f'stroke="{theme.gold}" stroke-width="1" stroke-dasharray="2 3"/>'
          f'<rect x="{fmt(first["x"] - 3)}" y="{fmt(TOP - 17)}" width="6" height="6" '
          f'transform="rotate(45 {fmt(first["x"])} {fmt(TOP - 14)})" fill="{theme.gold}"/></g>')

    with c.only("wide"):
        _wide_text(c, theme, person)
    with c.only("narrow"):
        _narrow_text(c, theme, person)
    return c.render()


# ── Desktop: name and place on the left, what I'm building on the right, tagline below ──
def _wide_text(c, theme, person):
    c.text(32, 44, person["name"], "display", 22, theme.ink)
    name_w = fonts.measure(person["name"], "display", 22)
    c.text(32 + name_w + 14, 43, person["place"], "label", 14, theme.muted)
    c.text(W - 32, 43, person["status"], "label", 14, theme.ink, anchor="end")
    status_w = fonts.measure(person["status"], "label", 14)
    c.add(f'<circle cx="{fmt(W - 32 - status_w - 11)}" cy="38.5" r="4" fill="{theme.gold}"/>')
    c.text(32, 307, person["tagline"], "body", 15.5, theme.ink)


# ── Phone: the hero renders at about 0.4x, so 14px text here would show at 5-6px ──
# Free space: the band above the chart (y 0 to 64) and below the volume bars
# (y 276 to 324). Anything 860 units wide is the full width of the phone.
def _narrow_text(c, theme, person):
    c.text(32, 58, person["name"], "display", 46, theme.ink)
    room = W - 64 - 24                                    # margins, then the dot and its gap
    size = next((s for s in (34, 30, 26) if fonts.measure(person["status"], "label", s) <= room), 26)
    c.add(f'<circle cx="{fmt(32 + size * 0.3)}" cy="{fmt(310 - size * 0.34)}" r="{fmt(size * 0.28)}" '
          f'fill="{theme.gold}"/>')
    c.text(32 + size * 0.9, 310, person["status"], "label", size, theme.ink)
