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
    up: str = ""      # rising candles; empty means "use ink"
    letters_up: bool = True   # draw the name's candles in the up colour too
    scanlines: float = 0.0    # opacity of the terminal scanline texture in the header


DARK = Theme(
    name="dark",
    ground="#071A17",   # black-jade terminal ground
    grid="#16413A",     # grid jade
    ink="#F1FAF5",      # near-white text
    muted="#93C7B5",    # sage
    gold="#F5B83D",     # saturated gold accent
    red="#FF5C4A",      # falling candles, negative deltas
    on_gold="#071A17",
    guilloche=0.07,
    series=("#F5B83D", "#2BE3A0", "#F1FAF5", "#93C7B5", "#2F7D6B", "#16413A"),
    up="#2BE3A0",       # trading green: rising candles, chart line
    scanlines=0.05,
)

LIGHT = Theme(
    name="light",
    ground="#F3F8F4",   # paper
    grid="#C3D6CC",
    ink="#06231F",      # deep jade ink
    muted="#3D6358",
    gold="#8A5F00",
    red="#C23A26",
    on_gold="#FFFFFF",
    guilloche=0.09,
    series=("#8A5F00", "#0B8A5C", "#06231F", "#3D6358", "#7FAF9F", "#C3D6CC"),
    up="#0B8A5C",       # darker green that holds contrast on paper
    scanlines=0.035,
)

THEMES = (DARK, LIGHT)
