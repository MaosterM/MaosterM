# ── Activity: turns GitHub events into words ────────────────────────────────
# news() writes the headlines on the ticker tape; latest() writes the list
# that build.py puts into README.md.

import datetime as dt
import re

NEWS_MAX = 6        # most recent shipped events on the tape
NEWS_MIN = 4        # fewer than this and the profile.toml headlines fill the rest
TITLE_MAX = 64      # characters; longer PR titles are cut at a word


def _clean(title):
    """'feat(api): add X' -> 'add X', cut at a word if long."""
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", title).strip()
    if len(title) > TITLE_MAX:
        title = title[:TITLE_MAX].rsplit(" ", 1)[0] + "…"
    return title


def _is_release_pr(event):
    """A release's own pull request repeats what the release event already says."""
    return event["kind"] == "merged" and event["title"].lower().startswith("release")


# ── Tape: only things that shipped (releases, merges, new repos) ──
def news(events, projects, fallback):
    """Headlines labelled with each project's ticker, padded from profile.toml in quiet weeks."""
    tickers = {p["repo"].lower(): p["ticker"] for p in projects}
    out = []
    for e in events:
        ticker = tickers.get(e["repo"].lower(), e["repo"].split("/", 1)[-1].capitalize())
        if e["kind"] == "release":
            text = f"{e['title']} released"
        elif e["kind"] == "merged" and not _is_release_pr(e):
            text = _clean(e["title"])
        elif e["kind"] == "created":
            text = "new repository"
        else:
            continue
        if text and {"ticker": ticker, "text": text} not in out:
            out.append({"ticker": ticker, "text": text})
        if len(out) == NEWS_MAX:
            break
    if len(out) < NEWS_MIN:
        out += [h for h in fallback if h["ticker"] not in {n["ticker"] for n in out}][:NEWS_MAX - len(out)]
    return out


# ── README list: the same events as links ──
def latest(events, login, limit=5) -> str:
    """Markdown list, newest first."""
    lines = [_line(e, login) for e in events if not _is_release_pr(e)][:limit]
    return "\n".join(lines) or "- No public activity in the last 90 days."


def _line(e, login):
    owner, _, name = e["repo"].partition("/")
    repo = f"[{name if owner.lower() == login.lower() else e['repo']}](https://github.com/{e['repo']})"
    d = dt.date.fromisoformat(e["date"])
    day = f"<samp>{d.day} {d:%b}</samp>"
    if e["kind"] == "push":
        return f"- {day} Pushed to {repo}" + (f", {e['count']} times" if e["count"] > 1 else "")
    if e["kind"] == "created":
        return f"- {day} Started {repo}"
    verb = {"merged": "Merged", "opened": "Opened", "release": "Released"}[e["kind"]]
    title = re.sub(r"([\[\]])", r"\\\1", _clean(e["title"]))      # brackets would end the link early
    return f"- {day} {verb} [{title}]({e['url']}) in {repo}"
