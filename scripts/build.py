#!/usr/bin/env python3
"""Fetch GitHub data, render SVGs into assets/, fill a template into README.md.

usage: python scripts/build.py [--template recruiter|terminal|creative] [--out README.md]
env:   GITHUB_TOKEN (Actions provides it; locally: $(gh auth token))
Stdlib only. No third-party service at render time.
"""
import argparse, html, json, os, re, sys, urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anim import RENDER, THEMES  # noqa: E402

e = html.escape

ROOT = Path(__file__).resolve().parent.parent
USER = "szwenger"
FEATURED = ["rl_project", "knight-s_fury_pygame", "software_engineering_project"]
SITE = "https://galuin.com"
LANG_SKIP = {"Jupyter Notebook"}

QUERY = """
query($u:String!){ user(login:$u){
  name login bio location avatarUrl followers{totalCount}
  contributionsCollection{ contributionCalendar{ totalContributions
    weeks{ contributionDays{ contributionCount date } } } }
  repositories(first:100, ownerAffiliations:OWNER, isFork:false, orderBy:{field:PUSHED_AT,direction:DESC}){
    nodes{ name description url stargazerCount forkCount pushedAt isPrivate
      primaryLanguage{ name color }
      languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } } } } }
"""


def fetch():
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok:
        sys.exit("GITHUB_TOKEN missing (locally: set GITHUB_TOKEN=$(gh auth token))")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {tok}", "User-Agent": "profile-build"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    if "errors" in d:
        sys.exit(str(d["errors"]))
    return d["data"]["user"]


def digest(u):
    repos = [r for r in u["repositories"]["nodes"] if not r["isPrivate"]]
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    langs, colors = Counter(), {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            if n in LANG_SKIP:
                continue
            langs[n] += e["size"]
            colors[n] = e["node"]["color"] or "#8b949e"
    tot = sum(langs.values()) or 1
    return {
        "name": u["name"] or u["login"],
        "repos": len(repos),
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": u["followers"]["totalCount"],
        "contribs": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "active_days": sum(1 for d in days if d["contributionCount"]),
        "days": days,
        "langs": [(n, s / tot * 100, colors[n]) for n, s in langs.most_common(6)],
        "repo_list": repos,
        "featured": [r for n in FEATURED for r in repos if r["name"] == n],
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


# ---------- text blocks ----------
def blocks(D):
    bar = lambda p: "█" * round(p / 5)
    stack = "\n".join(f"{n.lower():<12}{bar(p):<20}  {p:.0f}%" for n, p, _ in D["langs"])
    rows = "\n".join(
        f'<tr><td><a href="{r["url"]}">{r["name"]}</a></td><td>{e(r["description"] or "")}</td><td align="right">{r["stargazerCount"]}</td></tr>'
        for r in D["repo_list"][:5])
    recent = "\n".join(f'{r["pushedAt"][:10]}  {r["name"]}' for r in D["repo_list"][:5])
    return {"repos": D["repos"], "stars": D["stars"], "followers": D["followers"], "contribs": D["contribs"],
            "active_days": D["active_days"], "stack_ascii": stack, "projects_rows": rows, "recent": recent,
            "updated": D["updated"], "site": SITE, "user": USER}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", default="ultimate")
    ap.add_argument("--out", default="README.md")
    a = ap.parse_args()
    D = digest(fetch())
    (ROOT / "assets").mkdir(exist_ok=True)
    C = json.loads((ROOT / "scripts" / "content.json").read_text(encoding="utf-8"))
    for name, fn in RENDER.items():
        for mode, t in THEMES.items():
            (ROOT / "assets" / f"{name}-{mode}.svg").write_text(fn(C, D, t), encoding="utf-8")
    src = (ROOT / "templates" / f"{a.template}.tmpl.md").read_text(encoding="utf-8")
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: str(blocks(D)[m.group(1)]), src)
    (ROOT / a.out).write_text(out, encoding="utf-8")
    print(f"ok: {a.template} -> {a.out}, {D['repos']} repos, {D['contribs']} contributions")


if __name__ == "__main__":
    main()
