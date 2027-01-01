# ── Project rows: a menu where every name is its own chart ──────────────────
# One letter per week, tallest in the busiest. The project with the most
# commits this month is the selected one: it gets the slab, and the slab's
# edge keeps wobbling like a cursor that is waiting for you. Each row is a
# separate image, because in a README that is what makes it a separate link.

from dataclasses import dataclass
from math import sqrt

from . import fonts, hero, motion
from .canvas import Canvas, fmt
from .letters import letter

H = 150
SKEW = 2.2
LEFT = 14                   # room between the slab's edge and the text


@dataclass(frozen=True)
class Layout:
    pitch: float            # px from one letter to the next
    base: float             # baseline of the name
    low: float
    high: float
    text_x: float           # summary column
    text_y: float
    text_size: float
    leading: float
    measure: float          # width the summary wraps to
    slab: float             # upper edge of the slab, clear of the tallest letter


WIDE = Layout(37, 131, 42, 88, 336, 80, 16.5, 22.5, 300, 35)
NARROW = Layout(34, 77, 37, 58, 14, 102, 14.5, 18, 288, 11)


SELECTED_LABEL = "Busiest this month"      # says why one row is highlighted; keep it true to selected()


def selected(projects, repos):
    """The slug of the row that gets the slab (None when there is no data to choose by)."""
    weeks = {p["slug"]: (repos.get(p["repo"]) or {}).get("weeks") or [] for p in projects}
    # TODO(human): optional. The rule below picks the most commits in the last four weeks.
    # Swap in your own if another one makes a better menu cursor, and update SELECTED_LABEL.
    recent = {slug: sum(w[-4:]) for slug, w in weeks.items()}
    return max(recent, key=recent.get) if any(recent.values()) else None


def build(theme, project, live=None, is_selected=False, order=0) -> str:
    name = project["ticker"].upper()
    weeks = (live or {}).get("weeks") or []
    c = Canvas(H, f"{project['ticker']}: {project['summary']}", narrow_below=int(WIDE.text_x + WIDE.measure) + 4)
    for cls, lay in (("wide", WIDE), ("narrow", NARROW)):
        with c.only(cls), c.group(f'transform="skewY(-{fmt(SKEW)})"'):
            if is_selected:
                _slab(c, theme, lay)
            _name(c, theme, name, weeks, lay, is_selected, order)
            _words(c, theme, project, live or {}, len(name), lay, cls, is_selected)
    return c.render()


# ── Slab: three hand-cut poses, held for a few frames each ──
def _slab(c, theme, lay):
    top, floor, u = lay.slab, 149, 831

    def pose(a, b, d, e):
        return f"M0 {fmt(top + a)}L{u} {fmt(top + b)}V{floor + d}L0 {floor + e}Z"

    blue = [pose(0, 0, 0, 0), pose(3, -3, -4, 1), pose(-2, 4, 2, -4)]
    deep = [pose(8, -9, -12, 9), pose(-6, 7, 9, -8), pose(6, -5, 8, 6)]
    with c.fluid(u):
        for fill, poses, beat in ((theme.deep, deep, 0.9), (theme.blue, blue, 1.2)):
            for state in ("move", "rest"):
                keys = [(beat * k / 3, d) for k, d in enumerate(poses)]
                c.add(f'<path class="{state}" fill="{fill}" d="{poses[0]}"'
                      + (f'>{motion.step("d", keys, beat)}</path>' if state == "move" else "/>"))


# ── Name: last week's shape first, then the change to this week, just after the hero's ──
def _name(c, theme, name, weeks, lay, is_selected, order):
    n = len(name)
    shown = ([0] * (n + 1) + weeks)[-(n + 1):] if weeks else [0] * (n + 1)
    peak = max(1, *shown)
    room = (WIDE.text_x - 2 * LEFT) if lay is WIDE else lay.measure
    pitch = min(lay.pitch, room / n)                     # long names get narrower letters, not an overlap

    def d(i, count, digits=1):
        h = lay.low + (lay.high - lay.low) * sqrt(count / peak)
        return letter(name[i], pitch * 0.93, h, LEFT + i * pitch, lay.base, digits)

    with c.group(f'fill="{theme.paper if is_selected else theme.blue}"'):
        for i in range(n):
            now, before, flat = d(i, shown[i + 1]), d(i, shown[i], 0), d(i, 0, 0)
            c.add(f'<path class="rest" d="{now}"/>')
            at = hero.DONE + 0.12 * (order + 1) + (n - 1 - i) * 0.02
            frames = [(0.0, flat, motion.CUT), (hero.START + 0.1 * order, flat, motion.CUT),
                      (hero.START + 0.1 * order + 0.25, before, motion.SNAP), (at, before, motion.CUT),
                      (at + 0.22, now, motion.SNAP), (motion.RESET, now, motion.CUT), (motion.CYCLE, flat, motion.SNAP)]
            c.add(f'<path class="move" d="{now}">{motion.animate("d", frames)}</path>')


# ── Words: what it does, then the figures, quieter ──
def _words(c, theme, project, live, weeks, lay, cls, is_selected):
    ink, dim = (theme.paper, theme.soft) if is_selected else (theme.ink, theme.dim)
    lines = fonts.wrap_even(project["summary"], "body", lay.text_size, lay.measure)
    limit = 3 if cls == "wide" else 2
    if len(lines) > limit:
        print(f"  note: {project['slug']} summary needs {len(lines)} lines on {cls} screens; trim it to {limit}")
    for i, line in enumerate(lines[:limit]):
        c.text(lay.text_x, lay.text_y + i * lay.leading, line, "body", lay.text_size, ink)

    stars = live.get("stars") or 0
    facts = [project["made_with"]]
    if live.get("weeks"):
        total = sum(live["weeks"][-weeks:])
        facts.append(f"{total} commits in {weeks} weeks")
    if cls == "narrow":
        c.text(lay.text_x, lay.text_y + min(len(lines), limit) * lay.leading + 1, ", ".join(facts), "label", 13.5, dim)
        return
    if is_selected:
        facts.insert(0, SELECTED_LABEL)
    elif stars:
        facts.append(f"{stars} stars" if stars > 1 else "1 star")
    # the right-hand column needs a full-width README; below that the letters carry the story alone
    with c.group('class="facts"'):
        for i, fact in enumerate(facts):
            tag = is_selected and i == 0
            c.text("98.5%", lay.text_y + i * lay.leading, fact, "strong" if tag else "label", 15.5,
                   ink if tag else dim, anchor="end")
    c.style("@media (max-width:779px){.facts{display:none}}")
