# ── Motion: one clock for the whole page ────────────────────────────────────
# Browsers start every image's animation when the page loads, whether or not it
# is on screen. So graphics that share a cycle stay in step without talking to
# each other: each starts a beat after the one above it, and the movement runs
# down the page. The replay is for everyone who scrolled past the first one.
#
# The grammar is borrowed from game menus: hold a pose, cut hard to the next
# one, land slightly past it, settle. Nothing drifts and nothing fades slowly.

CYCLE = 18.0        # seconds between replays; the hero moves for about 3.5 of them
RESET = CYCLE - 0.35    # every chart drops flat here, ready to play again

SNAP = ".16 .84 .3 1"       # leaves fast, lands soft
HIT = ".5 0 .9 .5"          # winds up, arrives at speed (the overshoot frame follows it)
SETTLE = ".3 0 .3 1"        # from the overshoot back to the pose
CUT = "0 0 1 1"             # used between equal values: a hold


def animate(attribute: str, frames, cycle: float = CYCLE) -> str:
    """One looping <animate>. `frames` is [(seconds, value, easing into this frame), ...]."""
    if frames[0][0] > 0:
        frames = [(0.0, frames[0][1], CUT)] + list(frames)
    if frames[-1][0] < cycle:
        frames = list(frames) + [(cycle, frames[-1][1], CUT)]
    times = ";".join(_t(t / cycle) for t, _, _ in frames)
    values = ";".join(str(v) for _, v, _ in frames)
    splines = ";".join(ease for _, _, ease in frames[1:])
    return (f'<animate attributeName="{attribute}" dur="{cycle:g}s" repeatCount="indefinite" '
            f'calcMode="spline" keyTimes="{times}" keySplines="{splines}" values="{values}"/>')


def step(attribute: str, keys, cycle: float = CYCLE) -> str:
    """One looping <animate> that jumps between poses with nothing in between. `keys` is [(seconds, value), ...]."""
    return (f'<animate attributeName="{attribute}" dur="{cycle:g}s" repeatCount="indefinite" calcMode="discrete" '
            f'keyTimes="{";".join(_t(t / cycle) for t, _ in keys)}" values="{";".join(str(v) for _, v in keys)}"/>')


def _t(v: float) -> str:
    return f"{v:.5f}".rstrip("0").rstrip(".") or "0"
