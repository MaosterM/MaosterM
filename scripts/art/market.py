# ── Market data: a year of GitHub activity read like a price chart ──────────
# Weekly contributions are the "price", a 4-week average is the gold line,
# daily contributions are the volume bars, and the quote strip underneath
# carries the headline numbers. All of it comes from real API data.

import datetime as dt

from . import fonts
from .canvas import Canvas, fmt
from .draw import panel, polyline, triangle

W, H = 860, 458
X0, X1 = 26.0, 768.0          # plot area
Y0, Y1 = 108.0, 236.0         # weekly chart
V0, V1 = 250.0, 280.0         # daily volume bars
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
NARROW_BELOW = 480            # rendered px; on a phone the panel is about 340px wide


# ── Derived numbers: weeks, averages, streaks, momentum ──
def _weeks(days):
    counts = [d["count"] for d in days[-364:]]
    return [sum(counts[i:i + 7]) for i in range(0, 364, 7)]


def _avg(values, n=4):
    return [sum(values[max(0, i - n + 1): i + 1]) / len(values[max(0, i - n + 1): i + 1])
            for i in range(len(values))]


def _streaks(days):
    counts = [d["count"] for d in days]
    longest = run = 0
    for v in counts:
        run = run + 1 if v else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if counts and counts[-1] == 0:                        # today may simply not have started
        i -= 1
    current = 0
    while i >= 0 and counts[i]:
        current, i = current + 1, i - 1
    return current, longest


def _nice_max(v):
    for step in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if v <= step * 4:
            return max(step * 4 if v > step * 2 else step * 2, 4)
    return v


def _date_label(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def build(theme, data=None) -> str:
    c = Canvas(W, H, title="Market data: GitHub contributions, last 52 weeks",
               desc="Weekly contributions charted like a stock price, with daily volume, "
                    "streaks and languages.")
    c.narrow_below(NARROW_BELOW)
    c.add(panel(W, H, theme))
    with c.only("wide"):
        c.text(26, 42, "Contributions", "heading", 18, theme.ink)
    with c.only("narrow"):
        c.text(26, 54, "Contributions", "heading", 36, theme.ink)

    # ── Empty state: shown until the workflow has fetched real data once ──
    if not data:
        c.text(26, 64, "Last 52 weeks", "label", 14, theme.muted, cls="wide")
        c.text(W / 2, H / 2 + 4, "This panel fills in after the Market data workflow runs.",
               "body", 15, theme.muted, anchor="middle")
        return c.render()

    days = data["days"][-364:]
    weeks = _weeks(days)
    avg = _avg(weeks)
    total = sum(d["count"] for d in days)
    current, longest = _streaks(days)
    last4, prev4 = sum(weeks[-4:]), sum(weeks[-8:-4])

    # ── Header: title, freshness, big total, momentum ──
    total_s = f"{total:,}"
    pct = round((last4 - prev4) / prev4 * 100) if prev4 else None
    with c.only("wide"):
        c.text(26, 64, f"Last 52 weeks, updated {_date_label(data['updated'])}", "label", 14, theme.muted)
        _quote(c, theme, total_s, pct, total_size=30, total_y=46, msg_size=14, msg_y=68)
    with c.only("narrow"):
        _quote(c, theme, total_s, pct, total_size=58, total_y=60, msg_size=26, msg_y=94)

    # ── Legend: says what each mark means ──
    c.add('<g class="wide">')
    lx = 26
    for kind, label in (("line", "Weekly total"), ("avg", "4-week average"), ("bar", "Daily")):
        if kind == "bar":
            c.add(f'<rect x="{lx}" y="84" width="3" height="10" fill="{theme.muted}"/>'
                  f'<rect x="{lx + 5}" y="88" width="3" height="6" fill="{theme.muted}"/>')
            sw = 10
        else:
            colour = (theme.up or theme.ink) if kind == "line" else theme.gold
            c.add(f'<line x1="{lx}" x2="{lx + 18}" y1="89" y2="89" stroke="{colour}" stroke-width="2"/>')
            sw = 18
        c.text(lx + sw + 7, 93.5, label, "label", 13, theme.muted)
        lx += sw + 7 + fonts.measure(label, "label", 13) + 22
    c.add("</g>")

    # ── Scales and gridlines ──
    top = _nice_max(max(weeks + [1]))
    xs = [X0 + i * (X1 - X0) / (len(weeks) - 1) for i in range(len(weeks))]
    def wy(v):
        return Y1 - v / top * (Y1 - Y0)
    for frac in (0, 0.5, 1):
        gy = Y1 - frac * (Y1 - Y0)
        c.add(f'<line x1="{X0}" x2="{X1}" y1="{fmt(gy)}" y2="{fmt(gy)}" stroke="{theme.grid}"/>')
        c.text(X1 + 10, gy + 4.5, f"{round(top * frac):,}", "label", 12.5, theme.muted, tnum=True,
               cls="wide")

    # ── Weekly "price" line with a faint area, then the gold average ──
    line = theme.up or theme.ink                          # the "price" line uses the rising colour
    pts = list(zip(xs, (wy(v) for v in weeks)))
    c.add(f'<path d="{polyline(pts)} L{fmt(X1)},{fmt(Y1)} L{fmt(X0)},{fmt(Y1)}Z" '
          f'fill="{line}" opacity=".10"/>')
    c.add(f'<path d="{polyline(pts)}" fill="none" stroke="{line}" stroke-width="1.8" '
          f'stroke-linejoin="round"/>')
    c.add(f'<path d="{polyline(zip(xs, (wy(v) for v in avg)))}" fill="none" stroke="{theme.gold}" '
          f'stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>')
    c.add(f'<circle cx="{fmt(pts[-1][0])}" cy="{fmt(pts[-1][1])}" r="3.2" fill="{theme.gold}"/>')
    c.style(".pulse{opacity:0;animation:pulse 2.6s ease-out 1s infinite both}"
            "@keyframes pulse{0%{opacity:.75;transform:scale(1)}100%{opacity:0;transform:scale(3)}}")
    c.add(f'<circle class="pulse" style="transform-origin:{fmt(pts[-1][0])}px {fmt(pts[-1][1])}px" '
          f'cx="{fmt(pts[-1][0])}" cy="{fmt(pts[-1][1])}" r="3.2" fill="none" stroke="{theme.gold}" '
          f'stroke-width="1.4"/>')                          # "this week" breathes

    # ── 52-week high marker ──
    hi = max(range(len(weeks)), key=lambda i: weeks[i])
    if weeks[hi]:
        hx, hy = pts[hi]
        label = f"52-week high, {weeks[hi]:,}"
        lw = fonts.measure(label, "label", 12.5)
        tx = min(max(hx, X0 + lw / 2), X1 - lw / 2)        # keep the label inside the plot
        c.add(f'<circle cx="{fmt(hx)}" cy="{fmt(hy)}" r="4.5" fill="none" stroke="{theme.gold}" '
              f'stroke-width="1.5"/>')
        label_y = hy - 10 if hy - 10 > Y0 + 2 else hy + 20   # drop below the peak if the legend is in the way
        c.text(tx, label_y, label, "label", 12.5, theme.ink, anchor="middle", cls="wide")

    # ── Daily volume bars and month ticks ──
    dmax = max([d["count"] for d in days] + [1])
    dw = (X1 - X0) / len(days)
    bars = []
    for i, d in enumerate(days):
        x = X0 + i * dw
        if d["count"]:
            bh = max(d["count"] / dmax * (V1 - V0), 1.5)
            bars.append(f'<rect x="{fmt(x)}" y="{fmt(V1 - bh)}" width="{fmt(max(dw - .7, .8))}" '
                        f'height="{fmt(bh)}"/>')
        if d["date"].endswith("-01"):
            month = MONTHS[int(d["date"][5:7]) - 1]
            c.add(f'<line x1="{fmt(x)}" x2="{fmt(x)}" y1="{fmt(V1 + 2)}" y2="{fmt(V1 + 6)}" '
                  f'stroke="{theme.muted}"/>')
            c.text(x + 3, V1 + 18, month, "label", 12, theme.muted, cls="wide")
    c.add(f'<g fill="{theme.muted}" opacity=".8">{"".join(bars)}</g>')

    # ── Quote strip: the headline numbers ──
    cells = [
        ("Public repos", f"{data['repos']:,}", ""),
        ("Stars earned", f"{data['stars']:,}", ""),
        ("Commits", f"{data['commits']:,}", "this year"),
        ("Pull requests", f"{data['prs']:,}", "this year"),
        ("Current streak", f"{current}", "days" if current != 1 else "day"),
        ("Longest streak", f"{longest}", "days" if longest != 1 else "day"),
    ]
    qy = 316
    c.add(f'<line x1="18" x2="{W - 18}" y1="{qy}" y2="{qy}" stroke="{theme.grid}"/>')
    with c.only("wide"):
        _strip(c, theme, cells, qy, label=(13, 26), value=(20, 52))
    with c.only("narrow"):
        _strip(c, theme, [cells[2], cells[3], cells[4]], qy, label=(22, 30), value=(34, 62))

    # ── Language allocation: stacked bar plus legend ──
    langs = data.get("languages") or []
    ly = 398
    c.add(f'<line x1="18" x2="{W - 18}" y1="{ly - 16}" y2="{ly - 16}" stroke="{theme.grid}"/>')
    if langs:
        top5 = langs[:5]
        rest = sum(b for _, b in langs[5:])
        if rest:
            top5 = top5 + [("Other", rest)]
        whole = sum(b for _, b in top5)
        x = 26.0
        slices = []
        for i, (name, size) in enumerate(top5):
            w = size / whole * (W - 52)
            colour = theme.series[i] if name != "Other" else theme.series[-1]
            c.add(f'<rect x="{fmt(x)}" y="{ly}" width="{fmt(max(w - 2, 1))}" height="10" '
                  f'fill="{colour}" rx="1.5"/>')
            x += w
            slices.append((f"{name} {size / whole * 100:.0f}%", colour))
        with c.only("wide"):
            _legend(c, slices, ly + 35, 13.5, theme.ink)
            c.text(W - 26, ly + 35, "Languages by code size, public repos", "label", 13, theme.muted,
                   anchor="end")
        with c.only("narrow"):
            _legend(c, slices[:3], ly + 44, 24, theme.ink)
    return c.render()


# ── Big total with its change against the 4 weeks before ──
def _quote(c, theme, total_s, pct, total_size, total_y, msg_size, msg_y):
    c.text(W - 26, total_y, total_s, "display", total_size, theme.ink, anchor="end", tnum=True)
    if pct is None:
        return
    up = pct >= 0
    colour = (theme.up or theme.gold) if up else theme.red
    msg = f"{abs(pct)}% vs the 4 weeks before"
    c.text(W - 26, msg_y, msg, "label", msg_size, colour, anchor="end")
    c.add(triangle(W - 26 - fonts.measure(msg, "label", msg_size) - msg_size * 0.64,
                   msg_y - msg_size * 0.32, msg_size * 0.57, colour, up=up))


# ── Quote strip: equal cells, each a label over a figure and its unit ──
def _strip(c, theme, cells, qy, label, value):
    (l_size, l_dy), (v_size, v_dy) = label, value
    cw = (W - 52) / len(cells)
    for i, (name, figure, unit) in enumerate(cells):
        x = 26 + i * cw
        if i:
            c.add(f'<line x1="{fmt(x - 12)}" x2="{fmt(x - 12)}" y1="{qy + 12}" y2="{qy + v_dy + 4}" '
                  f'stroke="{theme.grid}"/>')
        c.text(x, qy + l_dy, name, "label", l_size, theme.muted)
        c.text(x, qy + v_dy, figure, "display", v_size, theme.ink, tnum=True)
        if unit:
            c.text(x + fonts.measure(figure, "display", v_size) + v_size * 0.25, qy + v_dy, unit,
                   "label", l_size, theme.muted)


# ── Language legend: a swatch and a label per slice, left to right ──
def _legend(c, slices, baseline, size, ink):
    x, box = 26.0, size * 0.66
    for label, colour in slices:
        c.add(f'<rect x="{fmt(x)}" y="{fmt(baseline - box)}" width="{fmt(box)}" height="{fmt(box)}" '
              f'rx="1.5" fill="{colour}"/>')
        c.text(x + box + size * 0.44, baseline, label, "label", size, ink)
        x += box + size * 0.44 + fonts.measure(label, "label", size) + size * 1.8
