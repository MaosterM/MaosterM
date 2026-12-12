"""Render every SVG in assets/ from profile.toml, plus live GitHub data.

Usage:
  python scripts/build.py                # static art + empty live panels (no token)
  GH_TOKEN=... python scripts/build.py   # static art + live market data and cards
  python scripts/build.py --demo --out preview/   # sample data, for checking layout only
"""

# ── Imports and paths ──
import argparse
import datetime as dt
import os
import random
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from art import activity, cards, hero, market, sections, stack, tape          # noqa: E402
from art.github import fetch_activity, fetch_profile, fetch_repo           # noqa: E402
from art.theme import THEMES                               # noqa: E402


# ── Sample data so layout can be checked without a token (never committed) ──
def demo_data(profile):
    rng = random.Random(3)
    today = dt.date.today()
    days = []
    for i in range(371):
        d = today - dt.timedelta(days=370 - i)
        busy = 1.0 + 1.4 * (i / 371) + (0.8 if d.weekday() >= 5 else 0)   # ramps up over the year
        days.append({"date": d.isoformat(), "count": max(0, int(rng.gauss(busy * 1.6, 2.4)))})
    live = {
        "updated": today.isoformat(), "days": days, "commits": 812, "prs": 37, "repos": 7,
        "stars": 14, "followers": 4,
        "languages": [("Python", 412000), ("JavaScript", 280000), ("TypeScript", 120000),
                      ("Java", 95000), ("CSS", 40000), ("HTML", 22000), ("R", 9000)],
    }
    repos = {p["repo"]: {"stars": rng.randint(0, 9), "weeks": [max(0, int(rng.gauss(4, 3))) for _ in range(26)]}
             for p in profile["projects"] if p.get("repo")}
    day = today.isoformat()
    events = [
        {"kind": "release", "repo": "MaosterM/bursakit", "date": day, "title": "v0.1.2", "url": ""},
        {"kind": "merged", "repo": "MaosterM/financial-datascience-dashboard", "date": day,
         "title": "feat: add structured logging and a central error handler", "url": ""},
        {"kind": "push", "repo": "MaosterM/sisa", "date": day, "count": 3},
        {"kind": "created", "repo": "MaosterM/klypt", "date": day},
        {"kind": "merged", "repo": "MaosterM/klypt", "date": day,
         "title": "feat: scaffold Next.js app with Tailwind", "url": ""},
    ]
    return live, repos, events


# ── Write a file only when its bytes change, so git sees no churn ──
def write(path: Path, content: str) -> None:
    if path.exists() and path.read_text() == content:
        return
    path.write_text(content)
    print(f"  wrote {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="use sample data (layout checks only)")
    ap.add_argument("--out", default=str(ROOT / "assets"))
    args = ap.parse_args()

    profile = tomllib.loads((ROOT / "profile.toml").read_text())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    # ── Live data: fetched first, so a failed fetch leaves yesterday's art untouched ──
    token = os.environ.get("GH_TOKEN")
    login = os.environ.get("GH_LOGIN") or profile["person"]["login"]
    live, repos, events = None, {}, None
    if args.demo:
        live, repos, events = demo_data(profile)
    elif token:
        try:
            live = fetch_profile(token, login)
            repos = {p["repo"]: fetch_repo(token, p["repo"])
                     for p in profile["projects"] if p.get("repo")}
            events = fetch_activity(token, login, limit=30)
        except Exception as err:                         # network/API trouble: keep old files
            print(f"GitHub fetch failed, leaving assets as they are: {err}", file=sys.stderr)
            return 1
    else:
        print("No GH_TOKEN set: live panels render their empty state.")

    # ── Render both colour schemes ──
    for theme in THEMES:
        t = theme.name
        write(out / f"hero-{t}.svg", hero.build(theme, profile["person"]))
        if events is not None or not (out / f"tape-{t}.svg").exists():   # keep live news on offline builds
            headlines = tape.news(events, profile["projects"], profile["headlines"])
            write(out / f"tape-{t}.svg", tape.build(theme, headlines))
        write(out / f"stack-{t}.svg", stack.build(theme, profile["stack"]))
        for sec in profile.get("sections", []):
            write(out / f"section-{sec['slug']}-{t}.svg", sections.build(theme, sec))
        for p in profile["projects"]:
            card = out / f"card-{p['slug']}-{t}.svg"
            if live or not p.get("repo") or not card.exists():   # keep live cards on offline builds
                write(card, cards.build(theme, p, repos.get(p.get("repo"))))
        if live or not (out / f"market-{t}.svg").exists():    # never replace real data with a blank
            write(out / f"market-{t}.svg", market.build(theme, live))

    # ── Recent activity list inside README.md (only with fresh data, never in --demo) ──
    if events is not None and not args.demo:
        readme = ROOT / "README.md"
        write(readme, activity.splice(readme.read_text(), activity.render(events[:6], login)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
