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


# ---------- SVG ----------
THEMES = {
    "dark": dict(bg="#0d1117", fg="#e6edf3", mut="#8b949e", line="#30363d", acc="#3fb950",
                 heat=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]),
    "light": dict(bg="#ffffff", fg="#1f2328", mut="#656d76", line="#d0d7de", acc="#1a7f37",
                  heat=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]),
}
FONT = "font-family=\"ui-monospace,SFMono-Regular,Menlo,Consolas,monospace\""
e = html.escape


def svg(w, h, t, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT}>'
            f'<rect width="{w}" height="{h}" rx="10" fill="{t["bg"]}" stroke="{t["line"]}"/>{body}</svg>')


def stats_svg(D, t):
    items = [(D["repos"], "repositories"), (D["stars"], "stars"), (D["contribs"], "contributions"), (D["followers"], "followers")]
    b = ""
    for i, (v, l) in enumerate(items):
        x = 30 + i * 210
        b += f'<text x="{x}" y="52" font-size="30" font-weight="700" fill="{t["fg"]}">{v}</text>'
        b += f'<text x="{x}" y="76" font-size="13" fill="{t["mut"]}">{l}</text>'
    return svg(870, 100, t, b)


def stack_svg(D, t):
    b = f'<text x="24" y="32" font-size="13" fill="{t["mut"]}">languages by bytes, public repos</text>'
    for i, (n, p, c) in enumerate(D["langs"]):
        y = 56 + i * 26
        b += f'<text x="24" y="{y + 12}" font-size="13" fill="{t["fg"]}">{e(n)}</text>'
        b += f'<rect x="170" y="{y}" width="520" height="14" rx="7" fill="{t["line"]}"/>'
        b += f'<rect x="170" y="{y}" width="{max(6, 520 * p / 100):.0f}" height="14" rx="7" fill="{c}"/>'
        b += f'<text x="705" y="{y + 12}" font-size="13" fill="{t["mut"]}">{p:.0f}%</text>'
    return svg(780, 56 + len(D["langs"]) * 26 + 14, t, b)


def projects_svg(D, t):
    rs = D["featured"] or D["repo_list"][:3]
    cw = 270
    b = ""
    for i, r in enumerate(rs):
        x = 16 + i * (cw + 12)
        lang = (r["primaryLanguage"] or {}).get("name", "")
        col = (r["primaryLanguage"] or {}).get("color") or t["mut"]
        desc = (r["description"] or "")
        lines = re.findall(r".{1,34}(?:\s|$)", desc)[:3]
        b += f'<rect x="{x}" y="16" width="{cw}" height="150" rx="8" fill="none" stroke="{t["line"]}"/>'
        b += f'<text x="{x + 16}" y="44" font-size="15" font-weight="700" fill="{t["acc"]}">{e(r["name"][:26])}</text>'
        for j, ln in enumerate(lines):
            b += f'<text x="{x + 16}" y="{68 + j * 18}" font-size="12" fill="{t["mut"]}">{e(ln.strip())}</text>'
        b += f'<circle cx="{x + 22}" cy="146" r="5" fill="{col}"/><text x="{x + 34}" y="150" font-size="12" fill="{t["fg"]}">{e(lang)}</text>'
        b += f'<text x="{x + 150}" y="150" font-size="12" fill="{t["mut"]}">★ {r["stargazerCount"]}   ⑂ {r["forkCount"]}</text>'
    return svg(16 + len(rs) * (cw + 12), 182, t, b)


def heatmap_svg(D, t):
    days = D["days"][-371:]
    mx = max((d["contributionCount"] for d in days), default=1) or 1
    b = ""
    for i, d in enumerate(days):
        c = d["contributionCount"]
        lvl = 0 if c == 0 else min(4, 1 + int(3 * (c - 1) / mx)) if mx > 1 else 4
        b += f'<rect x="{20 + (i // 7) * 15}" y="{20 + (i % 7) * 15}" width="12" height="12" rx="2" fill="{t["heat"][lvl]}"/>'
    return svg(20 * 2 + 53 * 15, 20 * 2 + 7 * 15, t, b)


RENDER = {"stats": stats_svg, "stack": stack_svg, "projects": projects_svg, "heatmap": heatmap_svg}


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
    ap.add_argument("--template", default="recruiter")
    ap.add_argument("--out", default="README.md")
    a = ap.parse_args()
    D = digest(fetch())
    (ROOT / "assets").mkdir(exist_ok=True)
    for name, fn in RENDER.items():
        for mode, t in THEMES.items():
            (ROOT / "assets" / f"{name}-{mode}.svg").write_text(fn(D, t), encoding="utf-8")
    src = (ROOT / "templates" / f"{a.template}.tmpl.md").read_text(encoding="utf-8")
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: str(blocks(D)[m.group(1)]), src)
    (ROOT / a.out).write_text(out, encoding="utf-8")
    print(f"ok: {a.template} -> {a.out}, {D['repos']} repos, {D['contribs']} contributions")


if __name__ == "__main__":
    main()
