#!/usr/bin/env python3
"""Draw the last year of GitHub contributions as a model's training-loss curve.

Each week is one training step. Loss falls as contributions pile up
(loss = e^(-3 * cumulative / total)), and busy weeks dip below the trend,
so the raw line wobbles the way a real loss curve does. The smoothed line
is an EMA, like the smoothing slider in an experiment tracker.

Usage: GH_TOKEN=... python3 training_run.py <github login> <output dir>
"""
import json
import math
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

THEMES = {
    "dark": dict(card="#ffffff", card_op=0.028, stroke="#ffffff", stroke_op=0.09,
                 grid="#ffffff", grid_op=0.07, text="#e6edf3", muted="#7d8590",
                 accent="#84c2c0", area_op=0.20),
    "light": dict(card="#f6f8fa", card_op=1, stroke="#d1d9e0", stroke_op=1,
                  grid="#1f2328", grid_op=0.08, text="#1f2328", muted="#59636e",
                  accent="#2b7a75", area_op=0.14),
}
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
W, H = 880, 340
PL, PR, PT, PB = 62, 28, 74, 96        # plot padding inside the card
SMOOTH = 0.8


def fetch(login):
    token = os.environ.get("GH_TOKEN") or os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [w["contributionDays"] for w in cal["weeks"]]


def curves(weeks):
    counts = [sum(d["contributionCount"] for d in w) for w in weeks]
    total = max(sum(counts), 1)
    mean = total / len(counts)
    sd = math.sqrt(sum((c - mean) ** 2 for c in counts) / len(counts)) or 1
    raw, cum = [], 0
    for c in counts:
        cum += c
        trend = math.exp(-3 * cum / total)
        jitter = max(-0.35, min(0.35, -0.22 * (c - mean) / sd))
        raw.append(1.6 * trend * (1 + jitter) + 0.06)
    smooth, s = [], raw[0]
    for v in raw:
        s = SMOOTH * s + (1 - SMOOTH) * v
        smooth.append(s)
    return counts, raw, smooth


def stats(weeks, counts):
    days = [d for w in weeks for d in w]
    streak = 0
    for d in reversed(days):
        if d["contributionCount"]:
            streak += 1
        elif d["date"] != date.today().isoformat():   # today may still be empty
            break
    return [
        ("tokens seen", f"{sum(counts):,}", "contributions"),
        ("peak batch", f"{max(counts):,}", "best week"),
        ("active steps", f"{sum(1 for c in counts if c)}/{len(counts)}", "weeks with commits"),
        ("streak", f"{streak}d", "current, in days"),
    ]


def path(points):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)


def render(theme, weeks, counts, raw, smooth):
    t = THEMES[theme]
    pw, ph = W - PL - PR, H - PT - PB
    ymax = math.ceil(max(raw) * 5) / 5
    n = len(raw)
    X = lambda i: PL + pw * i / (n - 1)
    Y = lambda v: PT + ph * (1 - v / ymax)
    raw_pts = [(X(i), Y(v)) for i, v in enumerate(raw)]
    sm_pts = [(X(i), Y(v)) for i, v in enumerate(smooth)]
    o = []
    o.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="{t["card"]}" '
             f'fill-opacity="{t["card_op"]}" stroke="{t["stroke"]}" stroke-opacity="{t["stroke_op"]}"/>')
    # header
    o.append(f'<circle cx="27" cy="31" r="2.5" fill="{t["accent"]}"/>')
    o.append(f'<text x="38" y="35" font-size="12" font-weight="600" fill="{t["text"]}">train/loss</text>')
    o.append(f'<text x="128" y="35" font-size="11" fill="{t["muted"]}">run: ilakian-{date.today().year}'
             f' · step {n}/{n} · smoothing {SMOOTH}</text>')
    lx = W - 24
    o.append(f'<text x="{lx}" y="35" font-size="11" text-anchor="end" fill="{t["muted"]}">raw</text>')
    o.append(f'<line x1="{lx - 50}" y1="31" x2="{lx - 30}" y2="31" stroke="{t["accent"]}" '
             f'stroke-opacity=".35" stroke-width="1.5"/>')
    o.append(f'<text x="{lx - 62}" y="35" font-size="11" text-anchor="end" fill="{t["muted"]}">smoothed</text>')
    o.append(f'<line x1="{lx - 142}" y1="31" x2="{lx - 122}" y2="31" stroke="{t["accent"]}" stroke-width="2.2"/>')
    # grid + y labels
    for k in range(5):
        v = ymax * k / 4
        y = Y(v)
        o.append(f'<line x1="{PL}" y1="{y:.1f}" x2="{W - PR}" y2="{y:.1f}" stroke="{t["grid"]}" '
                 f'stroke-opacity="{t["grid_op"]}" stroke-dasharray="{"0" if k == 0 else "3 4"}"/>')
        o.append(f'<text x="{PL - 12}" y="{y + 3.5:.1f}" font-size="10" text-anchor="end" '
                 f'fill="{t["muted"]}">{v:.2f}</text>')
    # x labels: first week of each month, every other month
    seen = set()
    for i, w in enumerate(weeks):
        d = date.fromisoformat(w[0]["date"])
        if d.month in seen or i == 0:
            seen.add(d.month)
            continue
        seen.add(d.month)
        if d.month % 2:
            continue
        o.append(f'<text x="{X(i):.1f}" y="{PT + ph + 20}" font-size="10" text-anchor="middle" '
                 f'fill="{t["muted"]}">{d.strftime("%b")}</text>')
    # curves
    area = path(sm_pts) + f" L{X(n - 1):.1f} {PT + ph} L{PL} {PT + ph} Z"
    o.append(f'<path d="{area}" fill="url(#area)"/>')
    o.append(f'<path d="{path(raw_pts)}" fill="none" stroke="{t["accent"]}" stroke-opacity=".35" '
             f'stroke-width="1.3" stroke-linejoin="round"/>')
    o.append(f'<path d="{path(sm_pts)}" fill="none" stroke="{t["accent"]}" stroke-width="2.2" '
             f'stroke-linejoin="round" stroke-linecap="round"/>')
    ex, ey = sm_pts[-1]
    o.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="7" fill="{t["accent"]}" fill-opacity=".18"/>')
    o.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="3.2" fill="{t["accent"]}"/>')
    o.append(f'<text x="{ex - 12:.1f}" y="{ey - 12:.1f}" font-size="11" font-weight="600" '
             f'text-anchor="end" fill="{t["text"]}">{smooth[-1]:.3f}</text>')
    # stats strip
    sy = H - 52
    o.append(f'<line x1="20" y1="{sy - 14}" x2="{W - 20}" y2="{sy - 14}" stroke="{t["grid"]}" '
             f'stroke-opacity="{t["grid_op"]}"/>')
    cw = (W - 40) / 4
    for i, (label, value, hint) in enumerate(stats(weeks, counts)):
        x = 24 + cw * i
        o.append(f'<text x="{x:.1f}" y="{sy + 4}" font-size="10" letter-spacing="1" '
                 f'fill="{t["muted"]}">{label.upper()}</text>')
        o.append(f'<text x="{x:.1f}" y="{sy + 26}" font-size="15" font-weight="600" '
                 f'fill="{t["text"]}">{value}</text>')
        o.append(f'<text x="{x + len(value) * 9.3 + 8:.1f}" y="{sy + 26}" font-size="10" '
                 f'fill="{t["muted"]}">{hint}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="{MONO}" role="img" aria-label="Training-loss style chart of the last year '
            f'of GitHub contributions: {sum(counts)} contributions over {n} weeks">'
            f'<title>Training run</title><defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="{t["area_op"]}"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient></defs>'
            + "".join(o) + "</svg>\n")


if __name__ == "__main__":
    login, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    weeks = fetch(login)
    counts, raw, smooth = curves(weeks)
    for theme in THEMES:
        (out / f"training-run-{theme}.svg").write_text(render(theme, weeks, counts, raw, smooth))
        print(f"wrote {out}/training-run-{theme}.svg")
