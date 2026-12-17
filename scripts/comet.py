"""Comet run: a comet sweeps across the last year of contributions.

Every day with contributions becomes a star when the comet passes it, and the
stars join into a constellation of the year. Writes two animated SVGs
(light and dark) into the folder given as the first argument.

Needs GITHUB_TOKEN and GITHUB_USER in the environment.
"""
import json
import os
import sys
import urllib.request

USER = os.environ.get("GITHUB_USER", "palakjain04")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""

THEMES = {
    "light": dict(bg="#faf8ff", border="#e4dcf7", empty="#e6def7", dim="#cdbdf2", star="#7c5cd6",
                  glow="#b9a3f0", line="#a98be6", text="#6b6383", head="#9a92b0", comet="#5b3fc4"),
    "dark": dict(bg="#15121f", border="#2f2847", empty="#2a2340", dim="#4a3d75", star="#d9c8ff",
                 glow="#8268d2", line="#8f78d8", text="#a59cc0", head="#6f6690", comet="#f1ebff"),
}
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

CELL, GAP = 12, 3
STEP = CELL + GAP
LEFT, TOP = 44, 58
DUR = 11.0          # seconds for one sweep
SWEEP = 0.78        # share of the loop spent sweeping; the rest shows the finished constellation


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [w["contributionDays"] for w in cal["weeks"]]


def build(total, weeks, t):
    ncol = len(weeks)
    width = LEFT * 2 + ncol * STEP - GAP
    height = TOP + 7 * STEP + 48
    # serpentine order: down the first week, up the next, and so on
    order = []
    for c, days in enumerate(weeks):
        rows = range(len(days)) if c % 2 == 0 else range(len(days) - 1, -1, -1)
        for r in rows:
            d = days[r]
            # weeks always start on Sunday, so the row is the weekday index
            row = (7 - len(days) + r) if c == 0 else r
            order.append((c, row, d))
    n = len(order)
    cx = lambda c: LEFT + c * STEP + CELL / 2
    cy = lambda r: TOP + r * STEP + CELL / 2
    k = lambda i: round(SWEEP * i / max(1, n - 1), 4)

    path = "M" + " L".join(f"{cx(c):.1f},{cy(r):.1f}" for c, r, _ in order)
    keypts = ";".join(f"{i / (n - 1):.4f}" for i in range(n))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           f'role="img" aria-label="A comet sweeps across {USER}\'s contributions and turns each active day into a star">',
           f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="14" fill="{t["bg"]}" stroke="{t["border"]}"/>',
           f'<text x="{LEFT}" y="34" fill="{t["head"]}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
           f'font-size="11" letter-spacing="1">COMET RUN · A YEAR OF COMMITS, MAPPED AS STARS</text>',
           f'<defs><radialGradient id="g"><stop offset="0" stop-color="{t["comet"]}"/><stop offset="1" stop-color="{t["comet"]}" stop-opacity="0"/></radialGradient></defs>']
    import random
    rnd = random.Random(7)
    span = n - 1
    for c, days in enumerate(weeks):
        first = sum(len(w) for w in weeks[:c])
        a = round(SWEEP * first / span, 4)
        b = round(min(SWEEP * (first + len(days)) / span, SWEEP + 0.005), 4)
        out.append(f'<rect x="{LEFT + c*STEP - 1.5}" y="{TOP-4}" width="{CELL+3}" height="{7*STEP+5}" rx="4" fill="{t["glow"]}" opacity="0">'
                   f'<animate attributeName="opacity" values="0;0;.22;0;0" keyTimes="0;{a};{b};{min(b+0.03,0.99):.4f};1" dur="{DUR}s" repeatCount="indefinite"/></rect>')
    stars, lines, prev, catches = [], [], None, []
    for i, (c, r, d) in enumerate(order):
        x, y = cx(c), cy(r)
        lvl = LEVEL.get(d["contributionLevel"], 0)
        if lvl == 0:
            tw = ""
            if rnd.random() < 0.22:
                tw = (f'<animate attributeName="opacity" values="1;.25;1" dur="{rnd.uniform(2.2, 5.5):.1f}s" '
                      f'begin="{rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/>')
            out.append(f'<rect x="{x-2:.1f}" y="{y-2:.1f}" width="4" height="4" rx="1" fill="{t["empty"]}">{tw}</rect>')
            continue
        f = k(i)
        rad = 2.2 + lvl * 0.9
        f2 = min(f + 0.02, SWEEP + 0.02)
        kt = f"0;{f};{f2};0.97;1"
        stars.append(
            f'<rect x="{x-CELL/2+1:.1f}" y="{y-CELL/2+1:.1f}" width="{CELL-2}" height="{CELL-2}" rx="2" fill="{t["dim"]}" opacity="{0.35+lvl*0.12:.2f}">'
            f'<animate attributeName="opacity" values="{0.35+lvl*0.12:.2f};{0.35+lvl*0.12:.2f};0;0;{0.35+lvl*0.12:.2f}" keyTimes="{kt}" dur="{DUR}s" repeatCount="indefinite"/></rect>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="0" fill="{t["star"]}">'
            f'<animate attributeName="r" values="0;0;{rad+3:.1f};{rad:.1f};0" keyTimes="0;{f};{f2};0.97;1" dur="{DUR}s" repeatCount="indefinite"/></circle>')
        if prev:
            px, py, pf = prev
            lines.append(
                f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="{t["line"]}" stroke-width="1" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;.55;.55;0" keyTimes="0;{f};{f2};0.97;1" dur="{DUR}s" repeatCount="indefinite"/></line>')
        prev = (x, y, f)
        catches.append(f)
    out += lines + stars
    for lag, (rr, op) in enumerate([(5.5, .35), (4, .22), (3, .12)], start=1):
        out.append(
            f'<circle r="{rr}" fill="{t["comet"]}" opacity="{op}">'
            f'<animateMotion dur="{DUR}s" begin="{-DUR + lag*0.07:.2f}s" repeatCount="indefinite" path="{path}" keyPoints="0;1;1" keyTimes="0;{SWEEP};1" calcMode="linear"/>'
            f'<animate attributeName="opacity" values="{op};{op};0;0" keyTimes="0;{SWEEP};{SWEEP+0.01};1" dur="{DUR}s" begin="{-DUR + lag*0.07:.2f}s" repeatCount="indefinite"/></circle>')
    out.append(
        f'<g><circle r="9" fill="url(#g)"/><circle r="3.2" fill="{t["comet"]}"/>'
        f'<animateMotion dur="{DUR}s" repeatCount="indefinite" path="{path}" keyPoints="0;1;1" keyTimes="0;{SWEEP};1" calcMode="linear"/>'
        f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;{SWEEP};{SWEEP+0.01};1" dur="{DUR}s" repeatCount="indefinite"/></g>')
    mono = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
    out.append(f'<text x="{LEFT}" y="{height-20}" fill="{t["text"]}" {mono} font-size="12">{total} contributions in the last year</text>')
    # live score: one text per value, each shown only while it is the current count
    times = [0.0] + catches + [0.999]
    rx = width - LEFT
    out.append(f'<text x="{rx - 34}" y="34" text-anchor="end" fill="{t["head"]}" {mono} font-size="11" letter-spacing="1">STARS CAUGHT</text>')
    for v in range(len(catches) + 1):
        start = times[v]
        end = times[v + 1] if v < len(catches) else 0.975
        if v == 0:
            vals, kts = "1;0;1", f"0;{end:.4f};0.975"
        else:
            vals, kts = "0;1;0", f"0;{start:.4f};{end:.4f}"
        out.append(f'<text x="{rx}" y="35" text-anchor="end" fill="{t["star"]}" {mono} font-size="15" font-weight="700" opacity="{1 if v == 0 else 0}">{v}'
                   f'<animate attributeName="opacity" values="{vals}" keyTimes="{kts}" calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"/></text>')
    out.append("</svg>")
    return "".join(out)


def main():
    total, weeks = fetch()
    os.makedirs(OUT, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(OUT, f"comet-{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(build(total, weeks, theme))
    print(f"{total} contributions across {len(weeks)} weeks")


if __name__ == "__main__":
    main()
