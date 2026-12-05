# ── Shared drawing helpers: panels, banknote guilloché, triangles, stars ────

import math

from .canvas import fmt


# ── Panel: the rounded ground every graphic sits on ──
def panel(w, h, theme, radius=8) -> str:
    return (
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{radius}" '
        f'fill="{theme.ground}" stroke="{theme.grid}"/>'
    )


# ── Guilloché: interlaced sine curves, the security-print texture on banknotes ──
def guilloche(x0, x1, cy, amp, count, color, opacity, seed=0.0, step=6) -> str:
    paths = []
    for k in range(count):
        phase = seed + k * (2 * math.pi / count)          # spread curves evenly around the cycle
        pts = []
        x = x0
        while x <= x1 + step:
            y = cy + amp * math.sin(x / 41 + phase) * math.cos(x / 173 - phase * 0.5)
            pts.append(f"{fmt(float(x))},{fmt(y)}")
            x += step
        paths.append("M" + " L".join(pts))
    return (
        f'<path d="{" ".join(paths)}" fill="none" stroke="{color}" '
        f'stroke-width=".7" opacity="{fmt(opacity)}"/>'
    )


# ── Small up/down triangle used for deltas and tape separators ──
def triangle(cx, cy, size, color, up=True) -> str:
    h = size * 0.87
    if up:
        d = f"M{fmt(cx - size / 2)},{fmt(cy + h / 2)} L{fmt(cx + size / 2)},{fmt(cy + h / 2)} L{fmt(cx)},{fmt(cy - h / 2)}Z"
    else:
        d = f"M{fmt(cx - size / 2)},{fmt(cy - h / 2)} L{fmt(cx + size / 2)},{fmt(cy - h / 2)} L{fmt(cx)},{fmt(cy + h / 2)}Z"
    return f'<path d="{d}" fill="{color}"/>'


# ── Five-point star for repo stars ──
def star(cx, cy, r, color) -> str:
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.45                # alternate outer and inner points
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{fmt(cx + rad * math.cos(a))},{fmt(cy + rad * math.sin(a))}")
    return f'<polygon points="{" ".join(pts)}" fill="{color}"/>'


# ── Smooth-ish polyline path through points (straight segments, rounded joins) ──
def polyline(points) -> str:
    return "M" + " L".join(f"{fmt(float(x))},{fmt(float(y))}" for x, y in points)


# ── Rosette: a spirograph curve (hypotrochoid), the seal on banknotes and share certificates ──
def rosette(cx, cy, r, color, opacity, petals=18, steps=720) -> str:
    big, small = r, r / petals * 5                         # ring radii: ratio sets the petal count
    d = r * 0.62                                           # pen offset: how deep the loops cut in
    pts = []
    for i in range(steps + 1):
        t = i / steps * 2 * math.pi * 5                    # five turns close the curve
        x = (big - small) * math.cos(t) + d * math.cos((big - small) / small * t)
        y = (big - small) * math.sin(t) - d * math.sin((big - small) / small * t)
        pts.append(f"{fmt(cx + x * 0.62)},{fmt(cy + y * 0.62)}")
    return (f'<path d="M{" L".join(pts)}Z" fill="none" stroke="{color}" stroke-width=".6" '
            f'opacity="{fmt(opacity)}"/>')
