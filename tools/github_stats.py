"""Fetch live GitHub profile data for @oreoviru into tools/github_data.json.

Uses only the Python standard library. Reads PROFILE_TOKEN (optional, lets GitHub
include private contributions if enabled on the profile) or GITHUB_TOKEN.
Run:  GITHUB_TOKEN=... python3 tools/github_stats.py
"""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "github_data.json")
LOGIN = os.environ.get("GITHUB_LOGIN", "oreoviru")

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        description
        url
        isFork
        stargazerCount
        forkCount
        pushedAt
        createdAt
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
        forks(first: 100, orderBy: {field: CREATED_AT, direction: ASC}) {
          nodes { createdAt }
        }
      }
    }
  }
}
"""


def graphql(token, query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{LOGIN}-profile-updater",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        sys.exit(f"GitHub GraphQL HTTP {e.code}: {detail}")
    if payload.get("errors"):
        sys.exit(f"GitHub GraphQL errors: {payload['errors']}")
    return payload["data"]


def main():
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Missing PROFILE_TOKEN or GITHUB_TOKEN environment variable.")

    user = graphql(token, QUERY, {"login": LOGIN})["user"]
    if not user:
        sys.exit(f"User {LOGIN!r} not found.")

    c = user["contributionsCollection"]
    cal = c["contributionCalendar"]
    days = [[d["date"], d["contributionCount"]] for w in cal["weeks"] for d in w["contributionDays"]]

    langs = {}
    repos = []
    for r in user["repositories"]["nodes"]:
        repo_bytes = 0
        if not r["isFork"]:
            for edge in r["languages"]["edges"]:
                name = edge["node"]["name"]
                color = edge["node"]["color"] or "#b99cff"
                langs.setdefault(name, {"bytes": 0, "color": color})
                langs[name]["bytes"] += edge["size"]
                repo_bytes += edge["size"]
        fork_times = [f["createdAt"] for f in (r.get("forks", {}).get("nodes") or []) if f.get("createdAt")]
        repos.append({
            "name": r["name"],
            "description": r["description"] or "",
            "url": r["url"],
            "fork": r["isFork"],
            "stars": r["stargazerCount"],
            "forks": r["forkCount"],
            "language": (r["primaryLanguage"] or {}).get("name") or "",
            "bytes": repo_bytes,
            "pushed": r["pushedAt"],
            "created": r["createdAt"],
            "fork_times": fork_times,
        })

    langs = dict(sorted(langs.items(), key=lambda kv: -kv[1]["bytes"]))
    out = {
        "login": user["login"],
        "name": user["name"] or user["login"],
        "fetched": dt.datetime.now(dt.timezone.utc).date().isoformat(),
        "followers": user["followers"]["totalCount"],
        "contributions": {
            "total": cal["totalContributions"],
            "commits": c["totalCommitContributions"],
            "prs": c["totalPullRequestContributions"],
            "issues": c["totalIssueContributions"],
            "repos": c["totalRepositoryContributions"],
            "days": days,
        },
        "languages": langs,
        "repos": repos,
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")

    print(
        f"Updated {OUT}: @{out['login']}, {out['contributions']['total']} contributions, "
        f"{len(repos)} public repos, {out['followers']} followers"
    )


if __name__ == "__main__":
    main()
