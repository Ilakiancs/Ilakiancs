#!/usr/bin/env python3
"""Render the Stack section as light and dark SVGs.

Edit STACK below, then run:  python3 .github/scripts/stack.py
Icons are Simple Icons paths (CC0) stored in assets/icons.json.
"""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ICONS = json.loads((ROOT / "assets/icons.json").read_text())

# One line under the first (hero) card's chips, if there's room
TAGLINE = "fine-tuning open models, then shipping them to run offline"

# (title, column span, [(label, icon slug or None)])
STACK = [
    [
        ("AI & ML", 2, [
            ("PyTorch", "pytorch"), ("Hugging Face", "huggingface"), ("Unsloth", None),
            ("llama.cpp", None), ("Ollama", "ollama"), ("LangGraph", "langgraph"),
            ("Langfuse", None), ("Promptfoo", None), ("MCP", "modelcontextprotocol"),
        ]),
        ("Languages", 1, [
            ("TypeScript", "typescript"), ("Python", "python"), ("Go", "go"),
            ("Swift", "swift"), ("Java", "openjdk"), ("C++", "cplusplus"), ("PHP", "php"),
        ]),
    ],
    [
        ("Frontend & desktop", 1, [
            ("React", "react"), ("Next.js", "nextdotjs"), ("Tauri v2", "tauri"),
            ("Tailwind", "tailwindcss"), ("Svelte", "svelte"), ("Vite", "vite"),
        ]),
        ("Backend", 1, [
            ("Node.js", "nodedotjs"), ("Bun", "bun"), ("FastAPI", "fastapi"),
            ("Django", "django"), ("Spring Boot", "springboot"), ("Drizzle", "drizzle"),
        ]),
        ("Data", 1, [
            ("PostgreSQL", "postgresql"), ("pgvector", None), ("Redis", "redis"),
            ("Supabase", "supabase"), ("MongoDB", "mongodb"), ("MySQL", "mysql"),
        ]),
    ],
    [
        ("Cloud & SRE", 3, [
            ("Docker", "docker"), ("AWS", None), ("GCP", "googlecloud"),
            ("Cloudflare", "cloudflare"), ("Jenkins", "jenkins"), ("Travis CI", "travisci"),
            ("Prometheus", "prometheus"), ("Grafana", "grafana"), ("Linux", "linux"),
        ]),
    ],
]

THEMES = {
    "dark": dict(card="#ffffff", card_op=0.028, stroke="#ffffff", stroke_op=0.09,
                 chip="#ffffff", chip_op=0.045, chip_stroke="#ffffff", chip_stroke_op=0.08,
                 text="#e6edf3", muted="#7d8590", icon="#c9d1d9", accent="#84c2c0",
                 glow_op=0.16),
    "light": dict(card="#f6f8fa", card_op=1, stroke="#d1d9e0", stroke_op=1,
                  chip="#ffffff", chip_op=1, chip_stroke="#d1d9e0", chip_stroke_op=1,
                  text="#1f2328", muted="#59636e", icon="#424a53", accent="#2b7a75",
                  glow_op=0.10),
}

W, GAP, PAD = 880, 12, 20
CHIP_H, CHIP_GAP, CHIP_PX, ICON, ICON_GAP = 30, 8, 11, 14, 8
FONT_PX, CHAR_W = 12, 7.25          # monospace, ~0.6em per glyph
HEAD_H = 44                         # header block height inside a card
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
COL = (W - 2 * GAP) / 3


def chip_w(label):
    return CHIP_PX * 2 + ICON + ICON_GAP + len(label) * CHAR_W


def layout_chips(items, width):
    """Flow chips into as few lines as fit, then even the lines out so nothing is left
    stranded alone on the last one. Returns [(x, y, w, label, slug)], height."""
    lines = lambda lim: flow(items, lim)[1]
    lo, hi = max(chip_w(l) for l, _ in items), width
    while hi - lo > 1:                          # narrowest width with the same line count
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lines(mid) > lines(width) else (lo, mid)
    return flow(items, hi)


def flow(items, width):
    x = y = 0
    out = []
    for label, slug in items:
        w = chip_w(label)
        if x and x + w > width:
            x, y = 0, y + CHIP_H + CHIP_GAP
        out.append((x, y, w, label, slug))
        x += w + CHIP_GAP
    return out, y + CHIP_H


def icon_svg(slug, label, x, y, t):
    if slug:
        s = ICON / 24
        return (f'<path transform="translate({x:.2f} {y:.2f}) scale({s:.4f})" '
                f'fill="{t["icon"]}" d="{ICONS[slug]}"/>')
    # monogram fallback for logos Simple Icons doesn't carry
    return (f'<rect x="{x + .5:.2f}" y="{y + .5:.2f}" width="{ICON - 1}" height="{ICON - 1}" rx="3.5" '
            f'fill="none" stroke="{t["icon"]}" stroke-width="1.2"/>'
            f'<text x="{x + ICON / 2:.2f}" y="{y + ICON / 2 + 3.2:.2f}" text-anchor="middle" '
            f'font-size="8.5" font-weight="700" fill="{t["icon"]}">{escape(label[0].upper())}</text>')


def render(theme):
    t = THEMES[theme]
    parts, y, n = [], 0, 0
    for row in STACK:
        cards, x = [], 0
        for title, span, items in row:
            w = COL * span + GAP * (span - 1)
            chips, ch = layout_chips(items, w - 2 * PAD)
            cards.append((x, w, title, items, chips, ch))
            x += w + GAP
        row_h = max(c[5] for c in cards) + HEAD_H + 2 * PAD - 4
        for cx, w, title, items, chips, _ in cards:
            n += 1
            hero = n == 1
            g = [f'<g transform="translate({cx:.2f} {y})">']
            g.append(f'<rect x=".5" y=".5" width="{w - 1:.2f}" height="{row_h - 1}" rx="14" '
                     f'fill="{t["card"]}" fill-opacity="{t["card_op"]}" '
                     f'stroke="{t["accent"] if hero else t["stroke"]}" '
                     f'stroke-opacity="{0.45 if hero else t["stroke_op"]}"/>')
            if hero:
                g.append(f'<rect x=".5" y=".5" width="{w - 1:.2f}" height="{row_h - 1}" rx="14" '
                         f'fill="url(#glow)"/>')
            # header: index, title, count
            g.append(f'<text x="{PAD}" y="{PAD + 11}" font-size="11" fill="{t["muted"]}">'
                     f'{n:02d}</text>')
            g.append(f'<circle cx="{PAD + 27}" cy="{PAD + 7}" r="2.5" fill="{t["accent"]}"/>')
            g.append(f'<text x="{PAD + 38}" y="{PAD + 11}" font-size="11" font-weight="600" '
                     f'letter-spacing="1.3" fill="{t["text"]}">{escape(title.upper())}</text>')
            g.append(f'<text x="{w - PAD:.2f}" y="{PAD + 11}" font-size="11" text-anchor="end" '
                     f'fill="{t["muted"]}">{len(items)} tools</text>')
            oy = PAD + HEAD_H - 4
            for kx, ky, kw, label, slug in chips:
                px, py = PAD + kx, oy + ky
                g.append(f'<rect x="{px:.2f}" y="{py}" width="{kw:.2f}" height="{CHIP_H}" rx="8" '
                         f'fill="{t["chip"]}" fill-opacity="{t["chip_op"]}" '
                         f'stroke="{t["chip_stroke"]}" stroke-opacity="{t["chip_stroke_op"]}"/>')
                g.append(icon_svg(slug, label, px + CHIP_PX, py + (CHIP_H - ICON) / 2, t))
                g.append(f'<text x="{px + CHIP_PX + ICON + ICON_GAP:.2f}" y="{py + CHIP_H / 2 + 4.2:.2f}" '
                         f'font-size="{FONT_PX}" fill="{t["text"]}">{escape(label)}</text>')
            if hero and row_h - (oy + chips[-1][1] + CHIP_H) - PAD >= 22:
                g.append(f'<text x="{PAD}" y="{row_h - PAD - 1}" font-size="11" fill="{t["muted"]}">'
                         f'<tspan fill="{t["accent"]}">&#8594;</tspan> {escape(TAGLINE)}</text>')
            g.append("</g>")
            parts.append("".join(g))
        y += row_h + GAP
    h = y - GAP
    names = ", ".join(l for row in STACK for _, _, items in row for l, _ in items)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'font-family="{MONO}" role="img" aria-label="Tech stack: {escape(names)}">'
            f'<title>Tech stack</title>'
            f'<defs><radialGradient id="glow" cx="100%" cy="0%" r="75%">'
            f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="{t["glow_op"]}"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient></defs>'
            + "".join(parts) + "</svg>\n")


if __name__ == "__main__":
    for theme in THEMES:
        (ROOT / f"assets/stack-{theme}.svg").write_text(render(theme))
        print(f"wrote assets/stack-{theme}.svg")
