# ── Canvas: a small SVG builder that tracks which glyphs each font needs ────

from collections import defaultdict
from xml.sax.saxutils import escape

from . import fonts

# Motion is opt-out: anyone with "reduce motion" set sees the finished frame.
REDUCED_MOTION = (
    "@media (prefers-reduced-motion: reduce){*{animation:none!important;}}"
)


def fmt(v: float) -> str:
    """Trim floats so the SVG stays small (12.50 -> 12.5, 3.0 -> 3)."""
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


class Canvas:
    def __init__(self, width: int, height: int, title: str, desc: str = ""):
        self.w, self.h = width, height
        self.title, self.desc = title, desc
        self.parts: list[str] = []
        self.css: list[str] = []
        self.chars: dict[str, set[str]] = defaultdict(set)  # style -> glyphs used

    # ── raw markup ──
    def add(self, markup: str) -> None:
        self.parts.append(markup)

    def style(self, css: str) -> None:
        self.css.append(css)

    # ── text element; registers glyphs so the font subset includes them ──
    def text(self, x, y, s, style="body", size=13, fill="#000", anchor="start",
             tracking=None, tnum=False, opacity=None, cls=None, wrap=True) -> str:
        self.chars[style].update(s)
        attrs = [
            f'x="{fmt(x)}"', f'y="{fmt(y)}"',
            f'font-family="{fonts.family(style)}, {fonts.FALLBACK}"',
            f'font-size="{fmt(size)}"', f'fill="{fill}"',
        ]
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if tracking:
            attrs.append(f'letter-spacing="{fmt(tracking)}"')
        if tnum:
            attrs.append('style="font-feature-settings:\'tnum\' 1"')  # tabular figures for numbers
        if opacity is not None:
            attrs.append(f'opacity="{fmt(opacity)}"')
        if cls:
            attrs.append(f'class="{cls}"')
        el = f"<text {' '.join(attrs)}>{escape(s)}</text>"
        if wrap:
            self.add(el)
        return el

    # ── final document: title/desc for screen readers, fonts, CSS, content ──
    def render(self) -> str:
        faces = "".join(fonts.font_face(st, ch) for st, ch in sorted(self.chars.items()))
        css = faces + "".join(self.css) + REDUCED_MOTION
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>'
            f"<style>{css}</style>"
        )
        return head + "".join(self.parts) + "</svg>\n"
