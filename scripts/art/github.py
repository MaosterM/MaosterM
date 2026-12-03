# ── GitHub data: one GraphQL client, standard library only ──────────────────
# This is the only place that talks to the network. Everything downstream
# receives plain dicts, so the drawing code never deals with API shapes.

import datetime as dt
import json
import urllib.request

API = "https://api.github.com/graphql"

PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

REPO_QUERY = """
query($owner: String!, $name: String!, $since: GitTimestamp!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    stargazerCount
    isPrivate
    defaultBranchRef {
      target {
        ... on Commit {
          history(since: $since, first: 100, after: $cursor) {
            pageInfo { hasNextPage endCursor }
            nodes { committedDate }
          }
        }
      }
    }
  }
}
"""


# ── Low-level POST; raises on HTTP or GraphQL errors so the build can stop cleanly ──
def _query(token, query, variables):
    req = urllib.request.Request(
        API,
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-art",
                 "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise RuntimeError(body["errors"][0].get("message", "GraphQL error"))
    return body["data"]


# ── Profile-wide numbers for the market panel ──
def fetch_profile(token, login, today=None):
    user = _query(token, PROFILE_QUERY, {"login": login})["user"]
    cc = user["contributionsCollection"]
    today = today or dt.date.today()
    days = [
        {"date": d["date"], "count": d["contributionCount"]}
        for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]
        if d["date"] <= today.isoformat()                 # calendar can include future days
    ]
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]
    return {
        "updated": today.isoformat(),
        "days": days,
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": cc["totalPullRequestContributions"],
        "repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"]),
        "followers": user["followers"]["totalCount"],
        "languages": sorted(langs.items(), key=lambda kv: -kv[1]),
    }


# ── Per-project stars and 26 weekly commit counts (None if the repo is hidden) ──
def fetch_repo(token, full_name, today=None, weeks=26, max_pages=5):
    owner, name = full_name.split("/", 1)
    today = today or dt.date.today()
    start = today - dt.timedelta(days=weeks * 7 - 1)
    since = dt.datetime.combine(start, dt.time()).isoformat() + "Z"
    counts, cursor, stars = [0] * weeks, None, None
    for _ in range(max_pages):
        try:
            repo = _query(token, REPO_QUERY, {"owner": owner, "name": name, "since": since,
                                              "cursor": cursor})["repository"]
        except RuntimeError as err:
            if "could not resolve" in str(err).lower():   # private or missing for this token
                return {"private": True}
            raise
        if repo is None:
            return {"private": True}
        stars = repo["stargazerCount"]
        ref = repo["defaultBranchRef"]
        if not ref:                                       # empty repository
            break
        history = ref["target"]["history"]
        for node in history["nodes"]:
            day = dt.date.fromisoformat(node["committedDate"][:10])
            idx = (day - start).days // 7
            if 0 <= idx < weeks:
                counts[idx] += 1
        if not history["pageInfo"]["hasNextPage"]:
            break
        cursor = history["pageInfo"]["endCursor"]
    return {"stars": stars, "weeks": counts}
