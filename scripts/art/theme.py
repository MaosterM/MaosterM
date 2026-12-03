# ── Theme tokens: one palette per GitHub colour scheme ──────────────────────
# Banknote-ink palette: jade ground, mint paper, songket gold as the single
# accent, ringgit red reserved for "down" moves. Every graphic reads from here.

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str      # "dark" or "light", used in file names
    ground: str    # panel background
    grid: str      # hairlines, gridlines, volume bars
    ink: str       # primary text and "up" candles
    muted: str     # secondary text, axes
    gold: str      # the one accent: moving average, price tag, highlights
    red: str       # "down" candles and negative deltas only
    on_gold: str   # text sitting on a gold fill
    guilloche: float  # opacity of the banknote line texture
    series: tuple     # categorical colours for the language allocation bar


DARK = Theme(
    name="dark",
    ground="#0F3430",   # jade ink
    grid="#24564E",     # grid jade
    ink="#E4EFE8",      # mint paper
    muted="#8FB7A9",    # sage
    gold="#D6A94A",     # songket gold
    red="#E2694F",      # ringgit red
    on_gold="#0F3430",
    guilloche=0.10,
    series=("#D6A94A", "#E4EFE8", "#8FB7A9", "#4E9C8A", "#2F6F63", "#24564E"),
)

LIGHT = Theme(
    name="light",
    ground="#EEF4EF",   # mint paper
    grid="#C9DBD0",
    ink="#0F3430",      # jade ink
    muted="#4F7468",
    gold="#9A6E14",
    red="#BF432D",
    on_gold="#FFFFFF",
    guilloche=0.10,
    series=("#9A6E14", "#0F3430", "#4F7468", "#7FAF9F", "#A9C9BC", "#C9DBD0"),
)

THEMES = (DARK, LIGHT)
