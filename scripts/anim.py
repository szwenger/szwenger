"""Animated, self-contained SVG generators (CSS/SMIL only, no JS, no fonts, no external requests).
Every fn: (content, data, theme) -> svg string. GitHub renders these via <img>, which allows CSS+SMIL animation.
"""
import html, math, re, textwrap

e = html.escape
THEMES = {
    "dark": dict(bg="#0d1117", panel="#161b22", fg="#e6edf3", mut="#8b949e", line="#30363d",
                 acc="#3fb950", acc2="#58a6ff", acc3="#bc8cff", glow=0.20,
                 heat=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]),
    "light": dict(bg="#ffffff", panel="#f6f8fa", fg="#1f2328", mut="#656d76", line="#d0d7de",
                  acc="#1a7f37", acc2="#0969da", acc3="#8250df", glow=0.12,
                  heat=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]),
}
FONT = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'Liberation Mono\',monospace"'
NOMOTION = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(w, h, t, body, css="", defs="", frame=True):
    fr = f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="{t["bg"]}" stroke="{t["line"]}"/>' if frame else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT}>'
            f'<style>{css}{NOMOTION}</style><defs>{defs}</defs>{fr}{body}</svg>')


def grad(t, gid="g", dur=7):
    return (f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="0" spreadMethod="reflect">'
            f'<stop offset="0" stop-color="{t["acc"]}"/><stop offset=".5" stop-color="{t["acc2"]}"/>'
            f'<stop offset="1" stop-color="{t["acc3"]}"/>'
            f'<animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="{dur}s" repeatCount="indefinite"/>'
            f'</linearGradient>')


# ------------------------------------------------------------------ hero
def hero(c, D, t):
    W, H = 900, 290
    roles = c["roles"]
    step = 3.0
    cyc = step * len(roles)
    css = (f".r{{opacity:0;animation:role {cyc}s infinite}}"
           f"@keyframes role{{0%{{opacity:0;transform:translateY(10px)}}4%,{100/len(roles)-4:.1f}%{{opacity:1;transform:translateY(0)}}"
           f"{100/len(roles):.1f}%,100%{{opacity:0;transform:translateY(-10px)}}}}"
           ".cur{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
           ".name{animation:rise 1s cubic-bezier(.2,.8,.2,1) both}@keyframes rise{from{opacity:0;transform:translateY(18px)}}")
    defs = (grad(t) + f'<clipPath id="cp"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
            '<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="38"/></filter>'
            f'<pattern id="gr" width="36" height="36" patternUnits="userSpaceOnUse"><path d="M36 0H0V36" fill="none" stroke="{t["line"]}" stroke-width="1" opacity=".55"/></pattern>')
    blobs = ""
    for col, x, y, dx, dy, d in ((t["acc"], 170, 90, 90, 40, 11), (t["acc2"], 450, 220, -120, -50, 14), (t["acc3"], 740, 90, -80, 60, 12)):
        blobs += (f'<circle cx="{x}" cy="{y}" r="110" fill="{col}" opacity="{t["glow"]*2.2:.2f}" filter="url(#bl)">'
                  f'<animate attributeName="cx" values="{x};{x+dx};{x}" dur="{d}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="cy" values="{y};{y+dy};{y}" dur="{d*1.3:.0f}s" repeatCount="indefinite"/></circle>')
    body = f'<g clip-path="url(#cp)"><rect width="{W}" height="{H}" fill="url(#gr)"/>{blobs}</g>'
    body += f'<text x="450" y="62" text-anchor="middle" font-size="13" letter-spacing="3" fill="{t["mut"]}">@{e(c["handle"].upper())}</text>'
    body += f'<text class="name" x="450" y="128" text-anchor="middle" font-size="62" font-weight="800" fill="url(#g)">{e(c["name"])}</text>'
    for i, r in enumerate(roles):
        body += (f'<text class="r" style="animation-delay:{i*step}s" x="450" y="182" text-anchor="middle" font-size="25" fill="{t["fg"]}">'
                 f'<tspan fill="{t["acc"]}">&gt; </tspan>{e(r)}<tspan class="cur" fill="{t["acc"]}">_</tspan></text>')
    body += f'<text x="450" y="236" text-anchor="middle" font-size="14" fill="{t["mut"]}">{e(c["tagline"])}</text>'
    body += f'<text x="450" y="260" text-anchor="middle" font-size="13" fill="{t["mut"]}" opacity=".8">{e(c["location"])}</text>'
    return svg(W, H, t, body, css, defs)


# ------------------------------------------------------------------ typing terminal
def typing(c, D, t):
    W, cw, lh, fs = 900, 9.0, 26, 15
    rows = []
    for cmd, out in c["terminal"]:
        rows.append(("cmd", cmd))
        rows.append(("out", out.format(**{"contribs": D["contribs"], "repos": D["repos"]})))
    rows.append(("cmd", ""))  # idle prompt + cursor
    spd = 0.045
    times, tcur = [], 0.6
    for kind, s in rows:
        d = max(0.2, len(s) * spd)
        times.append((tcur, tcur + d))
        tcur += d + (0.35 if kind == "cmd" else 0.7)
    P = tcur + 4.5
    H = 62 + len(rows) * lh
    css = ".cv{transform-box:fill-box;transform-origin:right}.bk{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
    body = f'<rect x="0" y="0" width="{W}" height="40" rx="12" fill="{t["panel"]}"/><rect x="0" y="26" width="{W}" height="14" fill="{t["panel"]}"/>'
    body += f'<line x1="0" x2="{W}" y1="40.5" y2="40.5" stroke="{t["line"]}"/>'
    for i, col in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        body += f'<circle cx="{24+i*20}" cy="20" r="6" fill="{col}"/>'
    body += f'<text x="450" y="25" text-anchor="middle" font-size="12" fill="{t["mut"]}">{e(c["handle"])}@github: ~</text>'
    for i, ((kind, s), (a, b)) in enumerate(zip(rows, times)):
        y = 74 + i * lh
        n = max(1, len(s))
        pa, pb = a / P * 100, b / P * 100
        css += (f"@keyframes t{i}{{0%,{pa:.2f}%{{transform:scaleX(1)}}{pb:.2f}%{{transform:scaleX(0)}}94%{{transform:scaleX(0);animation-timing-function:steps(1,end)}}100%{{transform:scaleX(1)}}}}"
                f".t{i}{{animation:t{i} {P:.1f}s steps({n},end) infinite}}")
        if kind == "cmd":
            body += f'<text x="28" y="{y}" font-size="{fs}" fill="{t["acc"]}">$</text>'
            body += f'<text x="46" y="{y}" font-size="{fs}" fill="{t["fg"]}" xml:space="preserve">{e(s)}</text>'
            wd, x0 = len(s) * cw + 8, 46
        else:
            body += f'<text x="46" y="{y}" font-size="{fs}" fill="{t["acc2"]}" xml:space="preserve">{e(s)}</text>'
            wd, x0 = len(s) * cw + 8, 46
        if s == "":
            body += f'<rect class="bk" x="46" y="{y-14}" width="9" height="18" fill="{t["acc"]}"/>'
            wd = 14
        body += f'<rect class="cv t{i}" x="{x0}" y="{y-18}" width="{wd:.0f}" height="26" fill="{t["bg"]}"/>'
    return svg(W, H, t, body, css)


# ------------------------------------------------------------------ scrolling stack chips
def marquee(c, D, t):
    W, rowh, gap = 900, 62, 12
    cols = [t["acc"], t["acc2"], t["acc3"]]
    css = ""
    body = ""
    labels = ""
    defs = (f'<linearGradient id="fd" x1="0" x2="1"><stop offset="0" stop-color="#000"/><stop offset=".08" stop-color="#fff"/>'
            f'<stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="mk"><rect width="{W}" height="{rowh*len(c["stack"])}" fill="url(#fd)"/></mask>')
    for i, (label, items) in enumerate(c["stack"]):
        y = i * rowh
        col = cols[i % 3]
        chips, x = "", 0
        for it in items:
            w = len(it) * 8.2 + 32
            chips += (f'<rect x="{x:.0f}" y="24" width="{w:.0f}" height="30" rx="15" fill="{col}" fill-opacity=".10" stroke="{col}" stroke-opacity=".6"/>'
                      f'<circle cx="{x+15:.0f}" cy="39" r="3.5" fill="{col}"/>'
                      f'<text x="{x+26:.0f}" y="44" font-size="13" fill="{t["fg"]}">{e(it)}</text>')
            x += w + gap
        Wg = x
        n = math.ceil((W + Wg) / Wg) + 1
        dur = Wg / 38
        rev = "reverse" if i % 2 else "normal"
        css += f"@keyframes m{i}{{to{{transform:translateX(-{Wg:.0f}px)}}}}.m{i}{{animation:m{i} {dur:.1f}s linear infinite {rev}}}"
        copies = "".join(f'<g transform="translate({k*Wg:.0f} 0)">{chips}</g>' for k in range(n))
        body += f'<g transform="translate(0 {y})"><g class="m{i}">{copies}</g></g>'
        labels += f'<text x="20" y="{y+14}" font-size="12" letter-spacing="2" fill="{t["mut"]}">{e(label.upper())}</text>'
    H = rowh * len(c["stack"]) + 4
    return svg(W, H, t, f'<g mask="url(#mk)">{body}</g>{labels}', css, defs, frame=False)


# ------------------------------------------------------------------ stats
def stats(c, D, t):
    items = [(D["repos"], "repositories", t["acc"]), (D["stars"], "stars", t["acc2"]),
             (D["contribs"], "contributions", t["acc3"]), (D["followers"], "followers", t["acc"])]
    W, cw, g = 900, 210, 20
    css = (".cd{animation:up .8s cubic-bezier(.2,.8,.2,1) both}@keyframes up{from{opacity:0;transform:translateY(14px)}}"
           ".sw{animation:sw 3.2s ease-in-out infinite}@keyframes sw{0%{transform:translateX(-120px)}100%{transform:translateX(220px)}}")
    defs = '<clipPath id="cc"><rect width="210" height="104" rx="12"/></clipPath>'
    body = ""
    for i, (v, l, col) in enumerate(items):
        x = i * (cw + g)
        body += (f'<g class="cd" style="animation-delay:{i*.12}s" transform="translate({x} 0)">'
                 f'<rect x=".5" y=".5" width="209" height="103" rx="12" fill="{t["panel"]}" stroke="{t["line"]}"/>'
                 f'<g clip-path="url(#cc)"><rect class="sw" style="animation-delay:{i*.5}s" x="0" y="98" width="120" height="6" fill="{col}" opacity=".85"/></g>'
                 f'<text x="22" y="56" font-size="38" font-weight="800" fill="{col}">{v}</text>'
                 f'<text x="22" y="82" font-size="13" fill="{t["mut"]}">{l}</text></g>')
    return svg(W, 108, t, body, css, defs, frame=False)


# ------------------------------------------------------------------ language bars
def stack_bars(c, D, t):
    css = ".b{transform-box:fill-box;transform-origin:left;animation:grow 1.2s cubic-bezier(.2,.8,.2,1) both}@keyframes grow{from{transform:scaleX(0)}}"
    b = f'<text x="24" y="34" font-size="12" letter-spacing="2" fill="{t["mut"]}">LANGUAGES · PUBLIC REPOS BY BYTES</text>'
    for i, (n, p, col) in enumerate(D["langs"]):
        y = 58 + i * 28
        b += f'<text x="24" y="{y+12}" font-size="14" fill="{t["fg"]}">{e(n)}</text>'
        b += f'<rect x="170" y="{y}" width="520" height="14" rx="7" fill="{t["line"]}" opacity=".6"/>'
        b += f'<rect class="b" style="animation-delay:{i*.12}s" x="170" y="{y}" width="{max(8, 520*p/100):.0f}" height="14" rx="7" fill="{col}"/>'
        b += f'<text x="708" y="{y+12}" font-size="13" fill="{t["mut"]}">{p:.0f}%</text>'
    return svg(780, 58 + len(D["langs"]) * 28 + 14, t, b, css)


# ------------------------------------------------------------------ projects
def projects(c, D, t):
    rs = D["featured"] or D["repo_list"][:3]
    cw, ch, g = 280, 170, 20
    css = ("@keyframes orbit{to{stroke-dashoffset:-100}}.o{animation:orbit 5s linear infinite}"
           ".cd{animation:up .8s cubic-bezier(.2,.8,.2,1) both}@keyframes up{from{opacity:0;transform:translateY(14px)}}")
    defs = grad(t, "pg", 5)
    b = ""
    for i, r in enumerate(rs):
        x = i * (cw + g)
        lang = (r["primaryLanguage"] or {}).get("name", "")
        col = (r["primaryLanguage"] or {}).get("color") or t["mut"]
        lines = textwrap.wrap(r["description"] or "No description yet.", 34)[:3]
        b += (f'<g class="cd" style="animation-delay:{i*.15}s" transform="translate({x} 0)">'
              f'<rect x="1" y="1" width="{cw-2}" height="{ch-2}" rx="12" fill="{t["panel"]}" stroke="{t["line"]}"/>'
              f'<rect class="o" x="1" y="1" width="{cw-2}" height="{ch-2}" rx="12" fill="none" stroke="url(#pg)" stroke-width="2.2" '
              f'pathLength="100" stroke-dasharray="14 86" stroke-linecap="round"/>'
              f'<text x="20" y="42" font-size="{16 if len(r["name"]) <= 22 else 13.5}" font-weight="700" fill="{t["fg"]}">{e(r["name"])}</text>')
        for j, ln in enumerate(lines):
            b += f'<text x="20" y="{68+j*19}" font-size="12.5" fill="{t["mut"]}">{e(ln)}</text>'
        b += (f'<circle cx="26" cy="{ch-26}" r="5" fill="{col}"/><text x="38" y="{ch-22}" font-size="12.5" fill="{t["fg"]}">{e(lang)}</text>'
              f'<text x="{cw-20}" y="{ch-22}" text-anchor="end" font-size="12.5" fill="{t["mut"]}">★ {r["stargazerCount"]}   ⑂ {r["forkCount"]}</text></g>')
    W = len(rs) * cw + (len(rs) - 1) * g
    return svg(W, ch, t, b, css, defs, frame=False)


# ------------------------------------------------------------------ heatmap with travelling wave
def heatmap(c, D, t):
    days = D["days"][-371:]
    mx = max((d["contributionCount"] for d in days), default=1) or 1
    css = "@keyframes w{0%,100%{opacity:.5}50%{opacity:1}}.w{animation:w 4.5s ease-in-out infinite}"
    b = ""
    for i, d in enumerate(days):
        n = d["contributionCount"]
        lvl = 0 if n == 0 else (4 if mx <= 1 else min(4, 1 + int(3 * (n - 1) / mx)))
        cls = ' class="w"' if lvl else ""
        dl = f' style="animation-delay:{(i//7)*0.09:.2f}s"' if lvl else ""
        b += f'<rect{cls}{dl} x="{22+(i//7)*16}" y="{22+(i%7)*16}" width="13" height="13" rx="3" fill="{t["heat"][lvl]}"/>'
    W = 44 + 53 * 16
    b += f'<text x="{W-22}" y="{22+7*16+14}" text-anchor="end" font-size="12" fill="{t["mut"]}">{D["contribs"]} contributions · {D["active_days"]} active days</text>'
    return svg(W, 22 + 7 * 16 + 30, t, b, css)


# ------------------------------------------------------------------ interests
def interests(c, D, t):
    cw, ch, g = 430, 118, 20
    css = ".cd{animation:up .8s cubic-bezier(.2,.8,.2,1) both}@keyframes up{from{opacity:0;transform:translateY(14px)}}" \
          "@keyframes pl{50%{opacity:.25}}.pl{animation:pl 2.4s ease-in-out infinite}"
    cols = [t["acc"], t["acc2"], t["acc3"], t["acc"]]
    b = ""
    for i, (title, txt) in enumerate(c["interests"]):
        x, y = (i % 2) * (cw + g), (i // 2) * (ch + g)
        b += (f'<g class="cd" style="animation-delay:{i*.12}s" transform="translate({x} {y})">'
              f'<rect x=".5" y=".5" width="{cw-1}" height="{ch-1}" rx="12" fill="{t["panel"]}" stroke="{t["line"]}"/>'
              f'<rect x="0" y="22" width="3" height="26" rx="1.5" fill="{cols[i]}"/>'
              f'<circle class="pl" style="animation-delay:{i*.4}s" cx="{cw-24}" cy="26" r="4" fill="{cols[i]}"/>'
              f'<text x="22" y="40" font-size="16" font-weight="700" fill="{t["fg"]}">{e(title)}</text>')
        for j, ln in enumerate(textwrap.wrap(txt, 54)[:3]):
            b += f'<text x="22" y="{66+j*19}" font-size="13" fill="{t["mut"]}">{e(ln)}</text>'
        b += "</g>"
    rows = math.ceil(len(c["interests"]) / 2)
    return svg(cw * 2 + g, rows * ch + (rows - 1) * g, t, b, css, frame=False)


# ------------------------------------------------------------------ footer waves
def footer(c, D, t):
    W, H = 900, 150
    def wave(amp, per, ph, y):
        pts = " ".join(f"{x},{y+amp*math.sin(2*math.pi*(x/per)+ph):.1f}" for x in range(0, W * 3 + 1, 15))
        return f"M0,{H} L{pts} L{W*3},{H} Z"
    css = ""
    body = ""
    for i, (col, amp, per, y, dur, op) in enumerate(((t["acc"], 8, 450, 92, 16, .28), (t["acc2"], 10, 450, 104, 11, .30), (t["acc3"], 7, 450, 116, 8, .38))):
        css += f"@keyframes f{i}{{to{{transform:translateX(-{per*2}px)}}}}.f{i}{{animation:f{i} {dur}s linear infinite}}"
        body += f'<path class="f{i}" d="{wave(amp, per, i, y)}" fill="{col}" opacity="{op}"/>'
    body += f'<text x="450" y="40" text-anchor="middle" font-size="14" fill="{t["fg"]}">{e(c["location"])}</text>'
    body += f'<text x="450" y="62" text-anchor="middle" font-size="12.5" fill="{t["mut"]}">{e(c["spoken"])}</text>'
    return svg(W, H, t, f'<g clip-path="url(#fc)">{body}</g>', css,
               f'<clipPath id="fc"><rect width="{W}" height="{H}" rx="12"/></clipPath>', frame=False)


RENDER = {"hero": hero, "typing": typing, "marquee": marquee, "stats": stats, "stack": stack_bars,
          "projects": projects, "heatmap": heatmap, "interests": interests, "footer": footer}
