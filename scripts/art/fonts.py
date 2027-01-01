# ── Fonts: freeze Archivo's variable axes, measure text, embed subsets ──────
# SVGs shown through <img> on GitHub cannot load web fonts, so each graphic
# carries its own tiny base64 WOFF2 subset containing only the glyphs it uses.

import base64
import io
from functools import lru_cache
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT_PATH = Path(__file__).resolve().parent.parent / "fonts" / "Archivo-Variable.woff2"

# ── Named styles: (weight, width) on Archivo's wght/wdth axes ──
STYLES = {
    "head": (790, 96),      # the sentence above the big word
    "label": (600, 82),     # axis labels, captions, tape text
    "strong": (780, 82),    # figures, tickers on the tape
    "body": (470, 96),      # running text
}

FALLBACK = "'Arial Narrow', Arial, sans-serif"
FIXED_TIME = 3_850_000_000  # font "modified" stamp (seconds since 1904), constant on purpose


# ── Every glyph this project can embed: Latin letters, figures and common punctuation ──
# Trimming the font to these before freezing its axes is most of the build's speed.
GLYPHS = "".join(map(chr, [*range(0x20, 0x7F), *range(0xC0, 0x100)])) + "–—‘’“”…"


@lru_cache(maxsize=None)
def trimmed_bytes() -> bytes:
    font = TTFont(FONT_PATH, recalcTimestamp=False)
    return _subset(font, GLYPHS, flavor=None)


def _subset(font, text, flavor) -> bytes:
    opts = subset.Options()
    opts.layout_features = ["kern", "tnum"]               # kerning, and figures of equal width
    opts.hinting = False
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    font.flavor = flavor
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


# ── Static instances, cached as bytes so each subset starts from a fresh copy ──
@lru_cache(maxsize=None)
def _instance_bytes(style: str) -> bytes:
    wght, wdth = STYLES[style]
    font = TTFont(io.BytesIO(trimmed_bytes()), recalcTimestamp=False)
    static = instancer.instantiateVariableFont(font, {"wght": wght, "wdth": wdth}, inplace=True)   # already a copy
    static.recalcTimestamp = False          # fixed timestamp keeps rebuilt SVGs byte-identical
    static["head"].modified = FIXED_TIME
    buf = io.BytesIO()
    static.save(buf)
    return buf.getvalue()


@lru_cache(maxsize=None)
def _metrics(style: str):
    font = TTFont(io.BytesIO(_instance_bytes(style)))
    return font.getBestCmap(), font["hmtx"].metrics, font["head"].unitsPerEm


def css_class(style: str) -> str:
    return f"t-{style}"


# ── Measure a string's advance width in px (kerning ignored: within ~1-2%) ──
def measure(text: str, style: str, size: float, tracking: float = 0.0) -> float:
    cmap, hmtx, upm = _metrics(style)
    fallback = cmap.get(ord("n"))
    units = sum(hmtx[cmap.get(ord(ch), fallback)][0] for ch in text)
    return units * size / upm + tracking * size * max(len(text) - 1, 0)


# ── Wrap text into lines that fit a width ──
def wrap(text: str, style: str, size: float, width: float) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and measure(trial, style, size) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def wrap_even(text: str, style: str, size: float, width: float) -> list[str]:
    """Wrap to the same number of lines, but as evenly as possible, so no word is left alone."""
    lines = wrap(text, style, size, width)
    lo, hi = width / 2, width
    while hi - lo > 2:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if len(wrap(text, style, size, mid)) == len(lines) else (mid, hi)
    return wrap(text, style, size, hi)


# ── Build an @font-face rule holding only the glyphs this graphic needs ──
@lru_cache(maxsize=None)
def font_face(style: str, chars: frozenset) -> str:
    font = TTFont(io.BytesIO(_instance_bytes(style)), recalcTimestamp=False)
    data = base64.b64encode(_subset(font, "".join(sorted(chars | {" "})), flavor="woff2")).decode("ascii")
    name = f"AR-{style}"
    return (
        f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{data}) format('woff2')}}"
        f".{css_class(style)}{{font-family:'{name}',{FALLBACK};font-feature-settings:'tnum'}}"
    )
