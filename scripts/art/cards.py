# ── Holdings cards: one per project, with live stars and a commit sparkline ──
# Live data is optional. Without it (private repo, first run) the sparkline
# slot shows a dashed baseline and a short note instead of fake numbers.

from . import fonts
from .canvas import Canvas, fmt
from .draw import panel, polyline, rosette, star

W, H = 420, 180
PAD = 22
NARROW_BELOW = 240      # rendered px; two cards side by side on a phone are about 160px each


def _fit(text, style, sizes, width):
    """Largest size from `sizes` at which `text` fits in `width`, or None."""
    return next((s for s in sizes if fonts.measure(text, style, s) <= width), None)


def _sparkline(c, theme, weeks, x0, y0, w, h):
    """Weekly commit counts as a gold line over a faint area."""
    top = max(max(weeks), 1)
    step = w / (len(weeks) - 1)
    pts = [(x0 + i * step, y0 + h - (v / top) * h) for i, v in enumerate(weeks)]
    area = polyline(pts) + f" L{fmt(x0 + w)},{fmt(y0 + h)} L{fmt(x0)},{fmt(y0 + h)}Z"
    c.add(f'<path d="{area}" fill="{theme.gold}" opacity=".14"/>')
    c.add(f'<path d="{polyline(pts)}" fill="none" stroke="{theme.gold}" stroke-width="1.6" '
          f'stroke-linejoin="round" stroke-linecap="round"/>')
    lx, ly = pts[-1]
    c.add(f'<circle cx="{fmt(lx)}" cy="{fmt(ly)}" r="2.6" fill="{theme.gold}"/>')  # this week


def build(theme, project, live=None) -> str:
    c = Canvas(W, H, title=f"{project['ticker']}: {project['name']}",
               desc=f"{project['summary']} Status: {project['status']}.")
    c.narrow_below(NARROW_BELOW)
    c.add(panel(W, H, theme))

    # ── Certificate details: corner rosette and a gold edge, clipped to the card ──
    c.add(f'<defs><clipPath id="card"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="8"/>'
          f'</clipPath></defs>')
    c.add(f'<g clip-path="url(#card)">'
          + rosette(W - 18, 18, 92, theme.muted, theme.guilloche * 2.2)
          + f'<rect x="0" y="0" width="4" height="{H}" fill="{theme.gold}"/></g>')

    with c.only("wide"):
        _wide(c, theme, project, live)
    with c.only("narrow"):
        _narrow(c, theme, project, live)
    return c.render()


# ── Phone: ticker, stars and name at readable sizes, the commit line full width ──
def _narrow(c, theme, project, live):
    c.text(PAD, 64, project["ticker"], "display", _fit(project["ticker"], "display", (38, 34, 30), 300) or 28,
           theme.ink)
    if live and live.get("stars") is not None:
        n = str(live["stars"])
        c.text(W - PAD, 62, n, "label_b", 34, theme.ink, anchor="end", tnum=True)
        c.add(star(W - PAD - fonts.measure(n, "label_b", 34) - 20, 50, 13, theme.gold))
    size = _fit(project["name"], "label", (28, 26, 24), W - 2 * PAD)
    if size:
        c.text(PAD, 106, project["name"], "label", size, theme.muted)
    if live and live.get("weeks"):
        _sparkline(c, theme, live["weeks"], PAD, 126, W - 2 * PAD, 34)
    else:
        c.text(PAD, 158, project["foot"], "label", _fit(project["foot"], "label", (26, 22), W - 2 * PAD) or 20,
               theme.muted)


# ── Desktop: the full certificate ──
def _wide(c, theme, project, live):
    # ── Row 1: ticker on the left, stars (if public) on the right ──
    c.text(PAD, 42, project["ticker"], "display", 20, theme.ink)
    if live and live.get("stars") is not None:
        n = str(live["stars"])
        c.text(W - PAD, 41, n, "label_b", 15, theme.ink, anchor="end", tnum=True)
        c.add(star(W - PAD - fonts.measure(n, "label_b", 15) - 11, 36, 6.5, theme.gold))

    # ── Row 2: plain-language name and status ──
    c.text(PAD, 63, project["name"], "label", 14, theme.muted)
    c.text(W - PAD, 63, project["status"], "label", 14, theme.muted, anchor="end")

    # ── Summary, wrapped to the card (two lines fit above the footer rule) ──
    lines = fonts.wrap(project["summary"], "body", 13.5, W - 2 * PAD)
    if len(lines) > 2:
        print(f"  note: {project['slug']} summary wraps to {len(lines)} lines; trim it to two")
    for i, line in enumerate(lines[:2]):
        c.text(PAD, 94 + i * 20, line, "body", 13.5, theme.ink)

    # ── Footer: stack or role on the left, 26-week commits on the right ──
    c.add(f'<line x1="{PAD}" x2="{W - PAD}" y1="138" y2="138" stroke="{theme.grid}"/>')
    c.text(PAD, 163, project["foot"], "label", 13.5, theme.muted)
    if live and live.get("weeks"):
        total = sum(live["weeks"])
        label = f"{total} commits, 26 wk"
        label_w = fonts.measure(label, "label", 13, 0)
        spark_w = 76
        _sparkline(c, theme, live["weeks"], W - PAD - label_w - 12 - spark_w, 146, spark_w, 20)
        c.text(W - PAD, 163, label, "label", 13, theme.ink, anchor="end", tnum=True)
    elif project.get("repo"):
        note = "Private repo" if live and live.get("private") else "Awaiting first refresh"
        c.text(W - PAD, 163, note, "label", 13, theme.muted, anchor="end")
