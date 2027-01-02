# ── Canvas: a small SVG builder for images that fill GitHub's column ────────
# The root has a fixed height, a width of 100% and no viewBox, so nothing is
# ever scaled: 15px text is 15px on a phone and on a desktop. Horizontal
# positions are percentages, and a "wide" and a "narrow" layer share the file.

import re
from collections import defaultdict
from contextlib import contextmanager
from xml.sax.saxutils import escape

from . import fonts

# An animated part is drawn twice: class "move", and class "rest" holding the
# finished pose. CSS cannot stop SVG's own <animate>, so this swap is what
# honours "reduce motion". (DevTools' emulation of that setting does not reach
# images; test it with the real system setting.)
STILL = "@media (prefers-reduced-motion:reduce){.move{display:none}.rest{display:inline}*{animation:none!important}}"


def outline(ink, width) -> str:
    """Attributes for a hard outline around type, drawn under its fill so the letters keep their weight."""
    return f'stroke="{ink}" stroke-width="{width}" stroke-linejoin="miter" stroke-miterlimit="3" paint-order="stroke"'


def fmt(v) -> str:
    """Trim numbers so the SVG stays small (12.50 -> 12.5, 3.0 -> 3); strings pass through."""
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


_ATTRIBUTE = re.compile(r'[\w-]+="[^"]*"')
_PLACES = {"class", "transform", "x", "y", "width", "height", "viewBox", "preserveAspectRatio", "overflow"}


class Canvas:
    def __init__(self, height: int, title: str, scene, narrow_below: int = 560, calm: bool = False):
        """`scene` paints the page's background behind everything drawn here, and the passing wave in front.

        `narrow_below` is the width in px under which the "narrow" layer takes over. GitHub's
        README column is about 310 on phones, 380 to 650 on tablets and 830 on desktops.
        A browser repaints the whole image whenever anything in it moves. `calm` keeps the water still between waves,
        for an image with a lot of type and hardly any water in sight.
        """
        self.h, self.title, self.narrow_below, self.calm = height, title, narrow_below, calm
        self.parts: list[str] = []
        self.css: list[str] = []
        self.chars: dict[str, set[str]] = defaultdict(set)   # font style -> glyphs used
        self.open: list[tuple[str, str]] = []                # groups we are currently inside
        self.gaps: list[str] = []                            # holes the foreground leaves in the background
        self.shapes: dict[tuple[str, str], str] = {}         # outlines drawn so far -> their ids
        self.field_ink = "#fff"                              # how strongly the background shows: white is fully
        self.scene = scene
        scene.behind(self)

    def add(self, markup: str) -> None:
        self.parts.append(markup)

    def shape(self, d: str, extra: str = "") -> str:
        """Markup for an outline. Drawn again, it only points at the first one, so a moving copy costs next to nothing."""
        if (d, extra) in self.shapes:
            return f'<use href="#{self.shapes[d, extra]}"/>'
        name = self.shapes[d, extra] = f"s{len(self.shapes)}"
        return f'<path id="{name}" d="{d}"{extra}/>'

    def style(self, css: str) -> None:
        self.css.append(css)

    # ── Groups ──
    @contextmanager
    def group(self, attrs: str, tag: str = "g"):
        start = len(self.parts)
        self.open.append((tag, attrs))
        yield
        self.open.pop()
        inner = "".join(self.parts[start:])
        del self.parts[start:]
        self.parts.append(f"<{tag} {attrs}>{inner}</{tag}>")

    def only(self, cls: str):
        """Everything drawn inside shows in one case: "wide", "narrow", "move" or "rest"."""
        return self.group(f'class="{cls}"')

    def fluid(self, units: float, extra: str = ""):
        """A strip whose x runs 0..units across the full width; y stays in real pixels."""
        return self.group(f'width="100%" height="{self.h}" viewBox="0 0 {fmt(units)} {self.h}" '
                          f'preserveAspectRatio="none" overflow="visible" {extra}', tag="svg")

    # ── Text; registers its glyphs so the embedded font holds only what is used ──
    def text(self, x, y, s, style="body", size=15, fill="", anchor="start", extra="", clear=True) -> None:
        self.chars[style].update(s)
        if clear:
            width = fonts.measure(s, style, size)
            left = {"start": 0.0, "middle": -width / 2, "end": -width}[anchor]
            self.clear(left, -size * 0.72, width, size * 0.8, pad=size * 0.36, x=x, y=y)
        self.add(f'<text x="{fmt(x)}" y="{fmt(y)}" class="{fonts.css_class(style)}" font-size="{fmt(size)}"'
                 + (f' fill="{fill}"' if fill else "")
                 + (f' text-anchor="{anchor}"' if anchor != "start" else "")
                 + (f" {extra}" if extra else "") + f">{escape(s)}</text>")

    # ── A hole in the background, made inside the same groups so it tilts, scales and hides with its owner ──
    def clear(self, left, top, width, height, pad=0.0, x="", y="") -> None:
        """Keep the background out of a box. `x` and `y` may place its origin, in any SVG unit."""
        self.keep_clear(f'<rect x="{fmt(left - pad)}" y="{fmt(top - pad)}" width="{fmt(width + 2 * pad)}" '
                        f'height="{fmt(height + 2 * pad)}" rx="{fmt(pad * 0.7)}"/>', x, y)

    def keep_clear(self, hole, x="", y="") -> None:
        """The same for any shape."""
        if x or y:
            hole = f'<svg x="{fmt(x)}" y="{fmt(y)}" overflow="visible">{hole}</svg>'
        for tag, attrs in reversed(self.open):
            layout = " ".join(a for a in _ATTRIBUTE.findall(attrs) if a.split("=")[0] in _PLACES)
            if layout and layout not in ('class="move"', 'class="rest"'):
                hole = f"<{tag} {layout}>{hole}</{tag}>"
        if hole not in self.gaps:                            # the moving and the resting copy ask for the same hole
            self.gaps.append(hole)

    def render(self) -> str:
        self.scene.in_front(self)
        faces = "".join(fonts.font_face(st, frozenset(ch)) for st, ch in sorted(self.chars.items()))
        layers = (".rest,.narrow{display:none}"
                  f"@media (max-width:{self.narrow_below - 1}px){{.wide{{display:none}}.narrow{{display:inline}}}}")
        css = faces + layers + STILL + "".join(self.css)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="{self.h}" role="img">'
                f"<title>{escape(self.title)}</title><style>{css}</style>"
                f'<mask id="clear"><rect width="100%" height="100%" fill="{self.field_ink}"/>{"".join(self.gaps)}</mask>'
                + "".join(self.parts) + "</svg>\n")
