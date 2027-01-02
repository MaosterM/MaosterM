# ── Scene: one night sea behind the whole page ──────────────────────────────
# The page starts at the moon and sinks as you scroll. Two ideas share it:
# the sea (light at the surface, darker with depth) and hard-cut paper (giant
# planes at steep angles that never move while the page is at rest).
#
# GitHub cannot layer images, so each graphic paints its own window onto this
# one picture. Positions here are page positions: x in percent, y in px from
# the top of the page. A window only draws what it can see.

import datetime as dt
from math import cos, pi

from . import field, motion
from .canvas import fmt
from .theme import COBALT, CYAN, NIGHT, PAPER, SEA

SURFACE = 452               # where the sky ends and the water begins

# ── Waves at the surface, back to front: (x, y) crests and troughs, cut with scissors rather than curved ──
WAVES = [([(0, 404), (7, 384), (15, 410), (27, 372), (38, 404), (49, 380), (60, 402), (73, 362), (86, 396), (100, 370)], "#1A33C4"),
         ([(0, 424), (10, 438), (19, 406), (31, 436), (44, 410), (55, 438), (66, 400), (79, 430), (90, 402), (100, 424)], "#2557FF")]
SWAY = [(0, 0), (1.3, 5), (0.4, -6), (-1.1, 3)]      # the same crests a moment later: across in percent, up and down in px
FRONT_WAVE = [(0, 446), (13, 428), (24, 458), (37, 432), (50, 460), (62, 430), (74, 456), (87, 424), (100, 452)]

# ── Light from above, as long leaning planes: corners, and how strongly they show ──
SHAFTS = [([(54, 470), (69, 470), (30, 1540), (4, 1560)], 0.13), ([(82, 470), (88, 470), (66, 1480), (56, 1490)], 0.10),
          ([(20, 470), (25, 470), (0, 1180), (0, 980)], 0.08)]

# ── The moon: where its centre sits and how big it is, on wide and narrow screens ──
MOON = {"wide": ("84%", 134, 146), "narrow": ("80%", 156, 88)}

# ── The wave that crosses the page when today lands: its jagged front, leaning up to the right ──
FRONT = [(0, -34), (8, 0), (16, -52), (27, -14), (36, -72), (48, -28), (57, -80), (69, -38), (78, -98), (90, -48), (100, -112)]
WAVE_TALL = 430             # px from its front to the last sliver behind it
PAGE_END = {"wide": (5, 64), "narrow": (5, 36)}     # px the page stops short of the last image's edge, left and right


def moon_age(day: dt.date) -> float:
    """How far through its cycle the moon is that evening: 0 is new, 0.5 is full."""
    new_moon = dt.datetime(2000, 1, 6, 18, 14)               # a known one, in UTC
    evening = dt.datetime(day.year, day.month, day.day, 12)  # 8 pm in Kuala Lumpur
    return (evening - new_moon).total_seconds() / 86400 / 29.530588853 % 1


def _points(pairs) -> str:
    return " ".join(f"{fmt(float(x))},{fmt(float(y))}" for x, y in pairs)


class Scene:
    def __init__(self, days, y, page_height):
        self.days, self.y, self.page_height = days, y, page_height

    # ── Everything behind a graphic ──
    def behind(self, c) -> None:
        self._sky(c)
        self._moon(c)
        self._water(c)
        field.draw(c, self.days, self.y, self.page_height)

    def _sees(self, top, bottom, c) -> bool:
        return bottom > self.y and top < self.y + c.h

    def _plane(self, c, points, attrs) -> None:
        c.add(f'<polygon points="{_points((x, y - self.y) for x, y in points)}" {attrs}/>')

    def _sky(self, c) -> None:
        deepest = SEA[-1][0]
        stops = "".join(f'<stop offset="{y / deepest:.3f}" stop-color="{colour}"/>' for y, colour in SEA)
        c.add(f'<linearGradient id="sea" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{-self.y}" '
              f'y2="{deepest - self.y}">{stops}</linearGradient>')
        if self._sees(0, SURFACE, c):
            c.add(f'<rect width="100%" height="{min(c.h, SURFACE + 20 - self.y)}" fill="url(#sea)"/>')

    def _moon(self, c) -> None:
        if not self._sees(0, 330, c):
            return
        age = moon_age(dt.date.fromisoformat(self.days[-1]["date"]))
        for cls, (x, y, r) in MOON.items():
            with c.only(cls), c.group(f'x="{x}" y="{y - self.y}" overflow="visible"', tag="svg"):
                for ring, strength in ((1.24, 0.5), (1.56, 0.3), (1.98, 0.16)):
                    c.add(f'<circle r="{fmt(r * ring)}" fill="none" stroke="{CYAN}" stroke-width="1.5" opacity="{strength}"/>')
                c.add(f'<circle r="{r}" fill="#16269C"/>{_halftone(age, r)}<path d="{_lit(age, r)}" fill="{PAPER}"/>')
                c.keep_clear(f'<circle r="{r + 8}"/>')

    def _water(self, c) -> None:
        bottom = self.page_height
        with c.fluid(100):
            if self._sees(360, SURFACE + 60, c):
                for k, (crests, colour) in enumerate(WAVES):
                    still, *sway = (_points([(x + dx * (x not in (0, 100)), y + dy * (-1) ** i - self.y) for i, (x, y) in
                                             enumerate(crests)] + [(100, 520 - self.y), (0, 520 - self.y)]) for dx, dy in SWAY)
                    c.add(f'<polygon class="rest" points="{still}" fill="{colour}"/>'
                          f'<polygon class="move" points="{still}" fill="{colour}">'
                          + motion.flipbook("points", [still, *sway], motion.BEAT * (2 + k)) + "</polygon>")
                self._plane(c, [(x, y - 7) for x, y in FRONT_WAVE] + [(100, 520), (0, 520)], f'fill="{CYAN}"')
            if self._sees(420, bottom, c):
                # the last graphic ends the page on a slant, so the sea stops short of its lower right corner
                self._plane(c, FRONT_WAVE + [(100, bottom - 90), (0, bottom - 30)], 'fill="url(#sea)"')
            for corners, strength in SHAFTS:
                if self._sees(440, max(y for _, y in corners), c):
                    self._plane(c, corners, f'fill="{CYAN}" opacity="{strength}"')

    # ── In front of everything: the wave, for the moment it takes to pass ──
    def in_front(self, c) -> None:
        enters = motion.WAVE_AT + self.y / motion.WAVE_SPEED
        leaves = enters + (c.h + WAVE_TALL) / motion.WAVE_SPEED
        last = self.y + c.h >= self.page_height
        if last:                                             # the page ends on a slant, and so must the wave
            ends = "".join(f'<polygon class="{cls}" points="{_points([(0, 0), (100, 0), (100, c.h - right), (0, c.h - left)])}"/>'
                           for cls, (left, right) in PAGE_END.items())
            c.add(f'<clipPath id="end">{ends}</clipPath>')
        with c.only("move"), c.fluid(100), c.group('clip-path="url(#end)"' if last else ""):
            with c.group(f'transform="translate(0 {-WAVE_TALL})"'):
                c.add(motion.animate("transform", [(enters, "0 0", motion.LINEAR),
                                                   (leaves, f"0 {c.h + WAVE_TALL}", motion.LINEAR)], kind="translate"))
                self._wave(c)

    @staticmethod
    def _wave(c) -> None:
        """Measured from its front, upward: shadow, foam, bright water, deep water, and two slivers trailing."""
        def front(lead):
            return [(x, y + lead) for x, y in FRONT]

        def sheet(points, colour):
            c.add(f'<polygon points="{_points(points)}" fill="{colour}"/>')

        sheet(front(24) + [(100, -150), (0, -60)], NIGHT)
        sheet(front(0) + [(100, -190), (0, -90)], PAPER)
        sheet([(x, y - 30 - 10 * (k % 2)) for k, (x, y) in enumerate(FRONT)] + [(100, -240), (0, -140)], CYAN)
        sheet([(x, y - 66 + 12 * (k % 2)) for k, (x, y) in enumerate(FRONT)] + [(100, -338), (0, -240)], COBALT)
        for top, thick, colour in ((-286, 22, CYAN), (-320, 7, PAPER)):
            sheet([(0, top + thick), (100, top + thick - 98), (100, top - 98), (0, top)], colour)


def _halftone(age, r, grid=9.5) -> str:
    """Moonlight spilling past the shadow's edge as print dots: large at the edge, gone well before the far limb."""
    waxing, bulge = age < 0.5, cos(2 * pi * age)
    sizes = {}
    steps = int(r / grid) + 1
    for i in range(-steps, steps + 1):
        for j in range(-steps, steps + 1):
            u, v = (i + (j % 2) / 2) * grid, j * grid * 0.87         # a brick grid, turned so it never lines up with the page
            x, y = u * 0.87 - v * 0.5, u * 0.5 + v * 0.87
            if x * x + y * y > (r - 4) ** 2:
                continue
            edge = bulge * (r * r - y * y) ** 0.5                    # where the shadow's edge is on this line
            past = (edge - x) if waxing else (x + edge)              # px into the dark
            size = 7.4 * (1 - past / (r * 0.95))
            if past > -6 and size > 1.3:
                sizes.setdefault(round(size), []).append(f"M{fmt(x)} {fmt(y)}h0")
    return "".join(f'<path d="{"".join(dots)}" stroke="{PAPER}" stroke-width="{size}" stroke-linecap="round"/>'
                   for size, dots in sorted(sizes.items()))


def _lit(age, r) -> str:
    """The sunlit part of a moon of radius `r`, as seen from the northern hemisphere."""
    waxing, bulge = age < 0.5, cos(2 * pi * age)              # bulge: 1 at new moon, -1 at full
    limb = 1 if waxing else 0
    shadow_edge = (0 if bulge > 0 else 1) if waxing else (1 if bulge > 0 else 0)
    return (f"M0 {-r}A{r} {r} 0 0 {limb} 0 {r}A{fmt(abs(bulge) * r)} {r} 0 0 {shadow_edge} 0 {-r}Z")
