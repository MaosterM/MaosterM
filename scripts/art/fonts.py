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
    "display": (800, 125),  # expanded heavy: tickers, names, big numbers
    "heading": (700, 112),  # semi-expanded bold: panel titles
    "label": (560, 74),     # condensed: tape, labels, axis text
    "label_b": (720, 74),   # condensed bold: tickers inside the tape
    "body": (430, 100),     # running text
}

FALLBACK = "'Arial Narrow', Arial, sans-serif"
FIXED_TIME = 3_850_000_000  # font "modified" stamp (seconds since 1904), constant on purpose


# ── Static instances, cached as bytes so each subset starts from a fresh copy ──
@lru_cache(maxsize=None)
def _instance_bytes(style: str) -> bytes:
    wght, wdth = STYLES[style]
    font = TTFont(FONT_PATH)
    static = instancer.instantiateVariableFont(font, {"wght": wght, "wdth": wdth})
    static.recalcTimestamp = False          # fixed timestamp keeps rebuilt SVGs byte-identical
    static["head"].modified = FIXED_TIME
    buf = io.BytesIO()
    static.flavor = None  # plain TTF in memory; WOFF2 only for the embedded subset
    static.save(buf)
    return buf.getvalue()


@lru_cache(maxsize=None)
def _metrics(style: str):
    font = TTFont(io.BytesIO(_instance_bytes(style)))
    return font.getBestCmap(), font["hmtx"].metrics, font["head"].unitsPerEm


def family(style: str) -> str:
    return f"AR-{style}"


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


# ── Build an @font-face rule holding only the glyphs this graphic needs ──
def font_face(style: str, chars: set[str]) -> str:
    font = TTFont(io.BytesIO(_instance_bytes(style)), recalcTimestamp=False)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "tnum", "ccmp", "locl"]  # keep tabular figures
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars | {" "})))
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode("ascii")
    return (
        f"@font-face{{font-family:'{family(style)}';"
        f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
    )
