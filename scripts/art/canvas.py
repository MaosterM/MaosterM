# ── Canvas: a small SVG builder for images that fill GitHub's column ────────
# The root has a fixed height, a width of 100% and no viewBox, so nothing is
# ever scaled: 15px text is 15px on a phone and on a desktop. Horizontal
# positions are percentages, and a "wide" and a "narrow" layer share the file.

from collections import defaultdict
from contextlib import contextmanager
from xml.sax.saxutils import escape

from . import fonts

# An animated part is drawn twice: class "move", and class "rest" holding the
# finished pose. CSS cannot stop SVG's own <animate>, so this swap is what
# honours "reduce motion". (DevTools' emulation of that setting does not reach
# images; test it with the real system setting.)
STILL = "@media (prefers-reduced-motion:reduce){.move{display:none}.rest{display:inline}*{animation:none!important}}"


def fmt(v) -> str:
    """Trim numbers so the SVG stays small (12.50 -> 12.5, 3.0 -> 3); strings pass through."""
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


class Canvas:
    def __init__(self, height: int, title: str, narrow_below: int = 560):
        """`narrow_below` is the width in px under which the "narrow" layer takes over.

        GitHub's README column is about 310 on phones, 380 to 650 on tablets and 830 on desktops.
        """
        self.h, self.title, self.narrow_below = height, title, narrow_below
        self.parts: list[str] = []
        self.css: list[str] = []
        self.chars: dict[str, set[str]] = defaultdict(set)   # font style -> glyphs used

    def add(self, markup: str) -> None:
        self.parts.append(markup)

    def style(self, css: str) -> None:
        self.css.append(css)

    # ── Groups ──
    @contextmanager
    def group(self, attrs: str, tag: str = "g"):
        start = len(self.parts)
        yield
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
    def text(self, x, y, s, style="body", size=15, fill="", anchor="start", extra="") -> None:
        self.chars[style].update(s)
        self.add(f'<text x="{fmt(x)}" y="{fmt(y)}" class="{fonts.css_class(style)}" font-size="{fmt(size)}"'
                 + (f' fill="{fill}"' if fill else "")
                 + (f' text-anchor="{anchor}"' if anchor != "start" else "")
                 + (f" {extra}" if extra else "") + f">{escape(s)}</text>")

    def render(self) -> str:
        faces = "".join(fonts.font_face(st, frozenset(ch)) for st, ch in sorted(self.chars.items()))
        layers = (".rest,.narrow{display:none}"
                  f"@media (max-width:{self.narrow_below - 1}px){{.wide{{display:none}}.narrow{{display:inline}}}}")
        css = faces + layers + STILL + "".join(self.css)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="{self.h}" role="img">'
                f"<title>{escape(self.title)}</title><style>{css}</style>"
                + "".join(self.parts) + "</svg>\n")
