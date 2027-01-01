# ── Theme tokens: one blue ink, one paper, one page per GitHub colour scheme ──
# A single hue carries the whole profile. There is no second accent on purpose:
# size, position and the cut between slab and page do the work instead.

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str      # "dark" or "light", used in file names
    page: str      # GitHub's own background; never drawn, only used to check contrast
    ink: str       # text on the page
    dim: str       # secondary text on the page
    blue: str      # the ink: slabs, and letters that stand on the page
    deep: str      # the same blue, sunk into the page: the sliver behind a slab
    haze: str      # the ASCII field; brighter than deep because its strokes are thin
    flare: str     # the field where the shock passes
    paper: str     # letters and text on a slab
    soft: str      # secondary text on a slab


DARK = Theme(
    name="dark",
    page="#0D1117",
    ink="#F2F5FF",
    dim="#93A1D6",
    blue="#2B4CFF",
    deep="#17257A",
    haze="#2035AC",
    flare="#8FA3FF",
    paper="#FFFFFF",
    soft="#DEE5FF",
)

LIGHT = Theme(
    name="light",
    page="#FFFFFF",
    ink="#0B1440",
    dim="#4C5A94",
    blue="#1F3FF0",
    deep="#C5D0FF",
    haze="#AEBDFF",
    flare="#1F3FF0",
    paper="#FFFFFF",
    soft="#DCE3FF",
)

THEMES = (DARK, LIGHT)


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two #RRGGBB colours."""
    def lum(c):
        ch = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b_ = (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
