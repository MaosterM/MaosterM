# ── Ticker tape: latest releases and merges crawling right to left ─────────
# Headlines come from public activity (see news()); profile.toml's headlines
# fill in during quiet weeks or before the first live build.
# The headline run is drawn twice, side by side, and slid left by exactly one
# run width, so the loop is seamless. With reduced motion it simply sits still.

import re

from . import fonts
from .canvas import Canvas, fmt
from .draw import panel, triangle

NEWS_MAX = 6        # most recent shipped events on the tape
NEWS_MIN = 4        # fewer than this and the profile.toml headlines fill the rest
TITLE_MAX = 64      # characters; longer PR titles are cut at a word


# ── News: turn shipped activity (releases, merges, new repos) into headlines ──
def _clean(title):
    """'feat(api): add X' -> 'add X', cut at a word if long."""
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", title).strip()
    if len(title) > TITLE_MAX:
        title = title[:TITLE_MAX].rsplit(" ", 1)[0] + "…"
    return title


def news(events, projects, fallback):
    """Headlines from live events, labelled with each project's ticker; padded from profile.toml."""
    tickers = {p["repo"].lower(): p["ticker"] for p in projects if p.get("repo")}
    out = []
    for e in events or []:
        name = e["repo"].split("/", 1)[-1]
        ticker = tickers.get(e["repo"].lower(), name.upper())
        if e["kind"] == "release":
            text = f"{e['title']} released"
        elif e["kind"] == "merged":
            text = _clean(e["title"])
        elif e["kind"] == "created":
            text = "new repository"
        else:                                             # pushes and open PRs are not news yet
            continue
        if text and {"ticker": ticker, "text": text} not in out:
            out.append({"ticker": ticker, "text": text})
        if len(out) == NEWS_MAX:
            break
    if len(out) < NEWS_MIN:                              # quiet weeks: standing headlines fill in
        out += [h for h in fallback if h["ticker"] not in {n["ticker"] for n in out}][:NEWS_MAX - len(out)]
    return out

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
