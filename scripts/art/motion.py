# ── Motion: one clock for the whole page ────────────────────────────────────
# Browsers start every image's animation when the page loads, whether or not it
# is on screen. So graphics that share a cycle stay in step without talking to
# each other, and a change in the hero can run down the page.
#
# The grammar is borrowed from game menus: hold a pose, cut hard to the next
# one, land slightly past it, settle. Nothing drifts and nothing fades slowly.
#
# Cost matters here. A browser redraws an image on every frame while any
# <animate> in it is active, even one that is only holding still. So animate()
# writes one short <animate> per movement and nothing at all for the holds.

CYCLE = 18.0        # seconds between replays; the page moves for about 5 of them
REPLAYS = 10        # after three minutes everything rests, so a forgotten tab costs nothing

# While the page rests, everything that still moves turns on this beat, or on a
# multiple of it. Movements that share a moment share one redraw.
BEAT = 0.3

SNAP = ".16 .84 .3 1"       # leaves fast, lands soft
SETTLE = ".3 0 .3 1"        # from the overshoot back to the pose
LINEAR = "0 0 1 1"

DROP = 0.6          # every chart falls flat here, from the finished pose the page loads with


def animate(attribute: str, frames, kind: str = "") -> str:
    """Move `attribute` through [(seconds, value, easing into this frame), ...] in every cycle.

    The first value must be the one the element rests on. `kind` makes it an
    <animateTransform> of that type ("translate").
    """
    tag = f'animateTransform type="{kind}"' if kind else "animate"
    out = []
    for run in _movements(frames):
        start, length = run[0][0], run[-1][0] - run[0][0]
        out.append(f'<{tag} attributeName="{attribute}" begin="{_begins(start)}" dur="{_n(length)}s" fill="freeze" '
                   f'calcMode="spline" keyTimes="{";".join(_n((t - start) / length) for t, _, _ in run)}" '
                   f'keySplines="{";".join(ease for _, _, ease in run[1:])}" '
                   f'values="{";".join(str(v) for _, v, _ in run)}"/>')
    return "".join(out)


def _movements(frames):
    """Split frames wherever the value holds, and keep only the parts that move."""
    run = [frames[0]]
    for before, now in zip(frames, frames[1:]):
        if now[1] == before[1]:
            if len(run) > 1:
                yield run
            run = [now]
        else:
            run.append(now)
    if len(run) > 1:
        yield run


def poses(attribute: str, keys) -> str:
    """Hard cuts: hold each (start, end, value) in every cycle, and the resting value otherwise."""
    return "".join(f'<set attributeName="{attribute}" to="{value}" begin="{_begins(start)}" dur="{_n(end - start)}s"/>'
                   for start, end, value in keys)


def flipbook(attribute: str, values, seconds: float) -> str:
    """Turn through `values` like pages, resting on the first, until the page goes still.

    A <set> wakes the browser only when a page turns; a looping <animate> would keep it busy on every frame.
    """
    book = len(values) * seconds
    return "".join(_turns(attribute, value, k * seconds, seconds, book) for k, value in enumerate(values) if k)


def page_of(k: int, pages: int, seconds: float) -> str:
    """The same book, when every page is an element of its own: shows page `k` in its turn."""
    if k == 0:                                             # the page it opens on, and ends on, steps aside for the rest
        return _turns("visibility", "hidden", seconds, (pages - 1) * seconds, pages * seconds)
    return _turns("visibility", "visible", k * seconds, seconds, pages * seconds)


def _turns(attribute, value, start, length, every):
    times = ";".join(f"{_n(start + k * every)}s" for k in range(int(CYCLE * REPLAYS / every)))
    return f'<set attributeName="{attribute}" to="{value}" begin="{times}" dur="{_n(length)}s"/>'


def _begins(start) -> str:
    return ";".join(f"{_n(start + k * CYCLE)}s" for k in range(REPLAYS))


def _n(v) -> str:
    return f"{round(v, 4) + 0.0:g}"


# ── Wave: when today lands, it crosses the whole page from top to bottom ──
WAVE_AT = 3.0               # seconds; its front enters the top of the page
WAVE_SPEED = 1400           # px per second, so about one second for the page
WAVE_COVER = 150            # px behind the front where the wave hides everything


def hit(y) -> float:
    """When the wave covers a point `y` px down the page. Change things then, and nobody sees the seam."""
    return WAVE_AT + (y + WAVE_COVER) / WAVE_SPEED
