# ── Recent activity: turns event dicts into the README's markdown list ──────
# build.py swaps this text in between the ACTIVITY markers in README.md.

import datetime as dt

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
START, END = "<!-- ACTIVITY:START -->", "<!-- ACTIVITY:END -->"


def _day(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]}"


def _line(e, login):
    e = {k: v.replace("|", "\\|") if isinstance(v, str) else v for k, v in e.items()}  # keep table cells intact
    owner, _, name = e["repo"].partition("/")
    label = name if owner.lower() == login.lower() else e["repo"]   # own repos need no owner prefix
    repo = f"[{label}](https://github.com/{e['repo']})"
    if e["kind"] == "push":
        n = e["count"]
        return f"Pushed to {repo}" + (f" ({n} pushes)" if n > 1 else "")
    if e["kind"] == "merged":
        return f"Merged [{e['title']}]({e['url']}) in {repo}"
    if e["kind"] == "opened":
        return f"Opened [{e['title']}]({e['url']}) in {repo}"
    if e["kind"] == "created":
        return f"Created {repo}"
    return f"Released [{e['title']}]({e['url']}) of {repo}"


def render(items, login: str) -> str:
    """Markdown table: date on the left, what happened on the right."""
    if not items:
        return "_No public activity in the last 90 days._"
    rows = "\n".join(f"| {_day(e['date'])} | {_line(e, login)} |" for e in items)
    return "| Date | Activity |\n| :-- | :-- |\n" + rows


def splice(readme: str, block: str) -> str:
    """Replace whatever sits between the markers; leave the README alone if they're missing."""
    if START not in readme or END not in readme:
        return readme
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{START}\n{block}\n{END}{tail}"
