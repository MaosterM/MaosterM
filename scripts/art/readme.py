# ── README: the image block, and swapping generated text into place ─────────

from html import escape, unescape
from re import search


# ── One themed image ──
# align="top" closes the gap GitHub leaves under an image (align="left" would too,
# but GitHub pads those by 20px and they spill out of the column). The fixed height
# stops the page jumping while images load. Keep each <picture> to one kind of media
# query: for visitors who picked a theme by hand, GitHub rewrites these rules and
# would drop a width condition.
def picture(base, name, svg, height, href=None) -> str:
    alt = escape(unescape(search(r"<title>(.*?)</title>", svg)[1]))
    img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{base}/{name}-dark.svg">'
           f'<img alt="{alt}" src="{base}/{name}-light.svg" width="100%" height="{height}" align="top"></picture>')
    return f'<a href="{href}">{img}</a>' if href else img


def splice(readme: str, name: str, block: str) -> str:
    """Replace whatever sits between <!-- NAME:START ... --> and <!-- NAME:END -->."""
    found = search(rf"(?s)(<!-- {name}:START[^>]*-->\n).*?(<!-- {name}:END -->)", readme)
    if not found:
        raise SystemExit(f"README.md has no {name}:START and {name}:END markers, so there is nowhere to write.")
    return readme[:found.start()] + found[1] + block + "\n" + found[2] + readme[found.end():]
