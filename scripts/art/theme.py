# ── Palette: night, water, moonlight ────────────────────────────────────────
# One hue from nearly black to nearly white, and a single red that means "now".
# The page paints its own sea, so the same colours serve GitHub's light and dark
# schemes.

NIGHT = "#070C34"       # the darkest slabs, and text on white
COBALT = "#1B3BFF"      # letters on white; the colour people should remember
CYAN = "#45D4FF"        # light on water
RED = "#E3001B"         # now: today's tag and the busiest project, and nothing else, or it stops meaning anything
PAPER = "#FFFFFF"       # the brightest slabs, and text on everything dark
DIM = "#C3D8FF"         # secondary text on water and night
SHADE = "#3A4A9C"       # secondary text on white

# ── The sea, by depth: px down the page -> colour ──
# A night sky, brightest just under the surface, then darker all the way down.
SEA = [(0, "#0A1154"), (260, "#1228BE"), (455, "#1C55FF"), (505, "#2B83FF"), (640, "#1B46F2"),
       (900, "#122BBB"), (1180, "#0B1B80"), (1385, "#080F4A")]


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two #RRGGBB colours."""
    def lum(c):
        ch = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b_ = (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
