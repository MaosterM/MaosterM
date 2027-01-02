"""Redraw the profile: every SVG in assets/, and the generated parts of README.md.

Usage:
  GH_TOKEN=... python scripts/build.py            # live data; this is what the workflow runs
  python scripts/build.py --demo --out preview    # made-up numbers, to check the layout without a token
"""

import argparse
import datetime as dt
import os
import random
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from art import activity, hero, projects, readme, stack, tape, year         # noqa: E402
from art.github import fetch_activity, fetch_profile, fetch_repo            # noqa: E402
from art.scene import Scene                                                 # noqa: E402


# ── Made-up data in the same shape as the real thing ──
def demo_data(profile):
    rng = random.Random(7)
    today = dt.date.today()
    days = [{"date": (today - dt.timedelta(days=370 - i)).isoformat(),
             "count": max(0, int(rng.gauss(1 + i / 90, 4)))} for i in range(371)]
    live = {"days": days, "languages": [("Python", 90), ("TypeScript", 60), ("Java", 15), ("JavaScript", 12), ("Shell", 4)]}
    repos = {p["repo"]: {"stars": rng.randint(0, 9), "weeks": [max(0, int(rng.gauss(6, 9))) for _ in range(16)]}
             for p in profile["projects"]}
    repo = profile["projects"][0]["repo"]
    events = [{"kind": kind, "repo": repo, "date": today.isoformat(), "title": title, "url": f"https://github.com/{repo}"}
              for kind, title in (("release", "v1.2.0"), ("merged", "feat: cache exchange rates for a day"),
                                  ("merged", "fix: skip months without a rate"), ("merged", "docs: add a quick start"))]
    return live, repos, events


def live_data(profile, token):
    login, names = profile["login"], [p["repo"] for p in profile["projects"]]
    with ThreadPoolExecutor() as pool:                   # separate questions, so ask them all at once
        live = pool.submit(fetch_profile, token, login)
        events = pool.submit(fetch_activity, token, login)
        repos = dict(zip(names, pool.map(lambda name: fetch_repo(token, name), names)))
        return live.result(), repos, events.result()


# ── Write a file only when its text changes, so git sees no churn ──
def write(path: Path, content: str) -> None:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    path.write_text(content, encoding="utf-8", newline="\n")
    print(f"  wrote {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", action="store_true", help="use made-up data and leave README.md alone")
    ap.add_argument("--out", default=str(ROOT / "assets"), help="folder for the SVGs")
    args = ap.parse_args()
    token = os.environ.get("GH_TOKEN")
    if not args.demo and not token:
        ap.error("set GH_TOKEN for live data, or use --demo --out preview to check the layout")

    profile = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
    try:
        live, repos, events = demo_data(profile) if args.demo else live_data(profile, token)
    except Exception as err:                             # network or API trouble: yesterday's art stays up
        print(f"GitHub fetch failed, leaving everything as it is: {err}", file=sys.stderr)
        return 1

    # ── Every graphic on the page, top to bottom: (file name, height, link, how to draw it) ──
    # Each drawing gets its distance from the top of the page, and the sea behind it.
    headlines = activity.news(events, profile["projects"], profile["headlines"])
    busiest = projects.selected(profile["projects"], repos)
    page = [("hero", hero.H, None, lambda y, sea: hero.build(profile["hero"], live["days"], sea)),
            ("tape", tape.H, None, lambda y, sea: tape.build(headlines, y, sea))]
    for k, p in enumerate(profile["projects"]):
        page.append((f"project-{p['slug']}", projects.H, f"https://github.com/{p['repo']}", lambda y, sea, k=k, p=p:
                     projects.build(p, repos[p["repo"]], p["slug"] == busiest, k, y, sea)))
    page.append(("stack", stack.H, None, lambda y, sea: stack.build(live["languages"], profile["stack"], y, sea)))
    page.append(("year", year.H, None, lambda y, sea: year.build(live, y, sea)))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    base = f"https://raw.githubusercontent.com/{profile['login']}/{profile['login']}/main/assets"
    page_height = sum(height for _, height, _, _ in page)
    images, y = [], 0
    for name, height, href, draw in page:
        svg = draw(y, Scene(live["days"], y, page_height))
        write(out / f"{name}.svg", svg)
        images.append(readme.picture(base, name, svg, height, href))
        y += height

    if not args.demo:
        path = ROOT / "README.md"
        text = readme.splice(path.read_text(encoding="utf-8"), "ART", "<p>\n" + "\n".join(images) + "\n</p>")
        write(path, readme.splice(text, "LATEST", activity.latest(events, profile["login"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
