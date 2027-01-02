# ── Project rows: a menu where every name is its own chart ──────────────────
# One letter per week, tallest in the busiest. Every row is its own slightly
# crooked slab. The project with the most commits this month is the selected
# one: its slab is white, and the edge keeps wobbling like a cursor that is
# waiting for you. Each row is a separate image, because in a README that is
# what makes it a separate link.

from dataclasses import dataclass
from math import sqrt

from . import fonts, motion
from .canvas import Canvas, fmt
from .letters import letter
from .theme import COBALT, CYAN, DIM, NIGHT, PAPER, SHADE

H = 150
SELECTED_LABEL = "Busiest this month"      # says why one row is highlighted; keep it true to selected()

# ── How each row in turn is cut: its tilt in degrees, and how far each corner strays (percent, px) ──
# TODO(human): optional. This is how crooked the menu feels. Corners run clockwise from the top left.
CUTS = [(-2.1, ((0.4, 3), (99.4, -3), (98.2, 3), (1.3, -2))),
        (1.3, ((1.5, -3), (98.6, 4), (99.8, -3), (0.2, 4))),
        (-1.7, ((0.2, -2), (99.0, 2), (99.9, 5), (1.0, -4)))]


@dataclass(frozen=True)
class Layout:
    slab: float             # height of the slab
    left: float             # room between the slab's edge and the text
    pitch: float            # px from one letter to the next
    base: float             # everything below is measured from the slab's upper edge
    low: float
    high: float
    text_x: float
    text_y: float
    text_size: float
    leading: float
    measure: float          # width the summary wraps to


WIDE = Layout(108, 22, 36.5, 95, 42, 84, 340, 44, 16.5, 22, 290)
NARROW = Layout(130, 14, 34, 61, 35, 52, 14, 83, 14.5, 18, 288)


def selected(projects, repos):
    """The slug of the row that gets the white slab (None when there is no data to choose by)."""
    weeks = {p["slug"]: (repos.get(p["repo"]) or {}).get("weeks") or [] for p in projects}
    # The most commits in the last four weeks. Change the rule and SELECTED_LABEL together.
    recent = {slug: sum(w[-4:]) for slug, w in weeks.items()}
    return max(recent, key=recent.get) if any(recent.values()) else None


def build(project, live, is_selected, order, y, scene) -> str:
    name = project["ticker"].upper()
    weeks = (live or {}).get("weeks") or []
    tilt, corners = CUTS[order % len(CUTS)]
    c = Canvas(H, f"{project['ticker']}: {project['summary']}", scene, narrow_below=int(WIDE.text_x + WIDE.measure) + 10)
    for cls, lay in (("wide", WIDE), ("narrow", NARROW)):
        # the slab tilts around the middle of the image, however wide GitHub makes it
        pose = f"transform:translateY({fmt((H - lay.slab) / 2)}px) skewY({tilt}deg);transform-origin:50% 0"
        with c.only(cls), c.group(f'style="{pose}"'):
            _slab(c, lay, corners, is_selected)
            _name(c, name, weeks, lay, is_selected, y)
            _words(c, project, live or {}, len(name), lay, cls, is_selected)
    return c.render()


# ── Slab: a sheet with four corners that are all slightly wrong ──
def _slab(c, lay, corners, is_selected):
    edges = ((0, 0), (0, 0), (0, lay.slab), (0, lay.slab))

    def cut(*nudges):
        points = [(x + dx, edge[1] + dy + ny) for (x, dy), edge, (dx, ny) in zip(corners, edges, nudges)]
        return "M" + "L".join(f"{fmt(float(x))} {fmt(float(py))}" for x, py in points) + "Z"

    still = ((0, 0),) * 4
    with c.fluid(100):
        if not is_selected:
            c.add(f'<path fill="{COBALT}" d="{cut((0.5, 6), (0.5, -5), (0.9, 7), (-1.0, -6))}"/>'
                  f'<path fill="{NIGHT}" d="{cut(*still)}"/>')
            return
        # three hand-cut poses, held for a few frames each; the sheet underneath keeps different time
        under = [cut((0.7, 9), (0.6, -7), (-0.4, 9), (-0.2, -3)), cut((-0.1, -5), (0.9, 6), (0.3, -4), (-0.9, 7)),
                 cut((0.3, 6), (-0.5, -6), (0.1, 8), (-0.7, 5))]
        over = [cut(*still), cut((0.2, 2), (-0.3, -3), (0.1, -3), (-0.2, 2)), cut((-0.2, -2), (0.1, 3), (-0.3, 2), (0.2, -3))]
        for fill, shapes, seconds in ((CYAN, under, motion.BEAT), (PAPER, over, motion.BEAT * 2)):
            c.add(f'<path class="rest" fill="{fill}" d="{shapes[0]}"/>'
                  f'<path class="move" fill="{fill}" d="{shapes[0]}">{motion.flipbook("d", shapes, seconds)}</path>')


# ── Name: last week's shape first, then this week's, set while the wave covers it ──
def _name(c, name, weeks, lay, is_selected, y):
    n = len(name)
    shown = ([0] * (n + 1) + weeks)[-(n + 1):] if weeks else [0] * (n + 1)
    peak = max(1, *shown)
    room = (WIDE.text_x - 1.6 * lay.left) if lay is WIDE else lay.measure
    pitch = min(lay.pitch, room / n)                     # long names get narrower letters, not an overlap

    def d(i, count, digits=1):
        h = lay.low + (lay.high - lay.low) * sqrt(count / peak)
        return letter(name[i], pitch * 0.93, h, lay.left + i * pitch, lay.base, digits)

    with c.group(f'fill="{COBALT if is_selected else PAPER}"'):
        for i in range(n):
            now, before = d(i, shown[i + 1]), d(i, shown[i])
            at = motion.hit(y + H / 2) + i * 0.02
            frames = [(motion.DROP, now, ""), (motion.DROP + 0.25, before, motion.SNAP), (at, before, ""),
                      (at + 0.22, now, motion.SNAP)]
            c.add(f'<path class="rest" d="{now}"/><path class="move" d="{now}">{motion.animate("d", frames)}</path>')


# ── Words: what it does, then the figures, quieter ──
def _words(c, project, live, weeks, lay, cls, is_selected):
    ink, quiet = (NIGHT, SHADE) if is_selected else (PAPER, DIM)
    lines = fonts.wrap_even(project["summary"], "body", lay.text_size, lay.measure)
    limit = 3 if cls == "wide" else 2
    if len(lines) > limit:
        print(f"  note: {project['slug']} summary needs {len(lines)} lines on {cls} screens; trim it to {limit}")
    top = lay.text_y + (3 - min(len(lines), 3)) * lay.leading / 2 if cls == "wide" else lay.text_y
    for i, line in enumerate(lines[:limit]):
        c.text(lay.text_x, top + i * lay.leading, line, "body", lay.text_size, ink, clear=False)

    stars = live.get("stars") or 0
    facts = [project["made_with"]]
    if live.get("weeks"):
        facts.append(f"{sum(live['weeks'][-weeks:])} commits in {weeks} weeks")
    if cls == "narrow":
        c.text(lay.text_x, lay.text_y + min(len(lines), limit) * lay.leading + 2, ", ".join(facts), "label", 13.5, quiet,
               clear=False)
        return
    if stars and not is_selected:
        facts.append(f"{stars} stars" if stars > 1 else "1 star")
    # the right-hand column needs a full-width README; below that the letters carry the story alone
    with c.group('class="facts"'):
        if is_selected:
            _tag(c, SELECTED_LABEL, lay.text_y - 4)
        for i, fact in enumerate(facts, start=1 if is_selected else 0):
            c.text("96.5%", lay.text_y + i * lay.leading, fact, "label", 15.5, quiet, anchor="end", clear=False)
    c.style("@media (max-width:779px){.facts{display:none}}")


def _tag(c, label, y):
    """A small label stuck on by hand."""
    width = fonts.measure(label, "strong", 15)
    with c.group(f'x="96.5%" y="{fmt(y)}" overflow="visible"', tag="svg"), c.group('transform="rotate(-2.5)"'):
        c.add(f'<path fill="{NIGHT}" d="M{fmt(-width - 12)} -15L10 -17L8 9L{fmt(-width - 10)} 7Z"/>')
        c.text(0, 0, label, "strong", 15, CYAN, anchor="end", clear=False)
