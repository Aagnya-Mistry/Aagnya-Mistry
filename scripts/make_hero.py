#!/usr/bin/env python3
"""Hero card for the README: pixel laptop + ASCII name over drifting, blurred blobs.

    python scripts/make_hero.py        -> assets/hero.svg

A README can't put a background behind markdown, so the whole element is one SVG.
GitHub serves it as an <img>, where CSS animations still run (no JS, no web fonts).
"""
import html
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 820, 200

NAME = r"""
 .-.                                   .     .
|   |                                  |`. .'| .       .
|---|  .-.    .-.  .--. .  .  .-.      |  `  | . .--. -|- .-- .  .
|   | (   |  (   | |  | |  | (   |     |     | | `--.  |  |   |  |
'   '  `-'`-  `-'| '  ' `--|  `-'`-    '     ' ' `--'  `- '   `--|
              `--'      `--'                                  `--'
""".strip("\n").splitlines()

# (colour, radius) for each blob: one yellow, one orange, two pinks
BLOBS = [("#f5c542", 75), ("#f472b6", 80), ("#ea8a2e", 65), ("#f472b6", 60)]


def blob_css(rng):
    """Each blob wanders through its own random waypoints, on its own clock, so the
    pattern never visibly repeats in step."""
    rules, shapes = [], []
    for i, (col, r) in enumerate(BLOBS):
        x0 = 60 + i * (W - 120) / (len(BLOBS) - 1)            # spread the starts across the card
        y0 = rng.uniform(40, H - 40)
        stops = [(0, 0)] + [(rng.uniform(-170, 170), rng.uniform(-80, 80)) for _ in range(4)] + [(0, 0)]
        frames = " ".join(f"{k * 100 // (len(stops) - 1)}%{{transform:translate({dx:.0f}px,{dy:.0f}px)}}"
                          for k, (dx, dy) in enumerate(stops))
        dur = rng.uniform(16, 26)
        rules.append(f"@keyframes r{i}{{{frames}}}"
                     f".b{i}{{animation:r{i} {dur:.1f}s ease-in-out -{rng.uniform(0, dur):.1f}s infinite}}")
        shapes.append(f'<circle class="b{i}" cx="{x0:.0f}" cy="{y0:.0f}" r="{r}" fill="{col}"/>')
    return "\n    ".join(rules), "\n    ".join(shapes)


def avatar_inner():
    """The laptop's own SVG without its outer tag, so it can sit inside the hero."""
    src = (ROOT / "assets" / "avatar.svg").read_text(encoding="utf-8")
    return src[src.index(">") + 1: src.rindex("</svg>")]


def build():
    rules, shapes = blob_css(random.Random(5))
    lh, fs = 18, 14
    ty = (H - lh * len(NAME)) / 2 + fs - 2
    name = "\n  ".join(
        f'<text x="200" y="{ty + k * lh:.0f}" xml:space="preserve">{html.escape(line, quote=False)}</text>'
        for k, line in enumerate(NAME))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Aagnya Mistry">
  <title>Aagnya Mistry</title>
  <style>
    {rules}
    text{{font-family:ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono','DejaVu Sans Mono',monospace;font-size:{fs}px;font-weight:600;fill:#f0f6fc}}
    @media (prefers-reduced-motion:reduce){{circle{{animation:none!important}}}}
  </style>
  <defs>
    <clipPath id="card"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12"/></clipPath>
    <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="30"/></filter>
  </defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="#151b23"/>
  <g clip-path="url(#card)"><g filter="url(#soft)" opacity=".7">
    {shapes}
  </g></g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="none" stroke="#3d444d"/>
  <g transform="translate(36 {(H - 115) / 2:.0f})" shape-rendering="crispEdges">{avatar_inner()}</g>
  <path d="M178 24V{H - 24}" stroke="#3d444d" stroke-dasharray="3 5"/>
  {name}
</svg>
"""


if __name__ == "__main__":
    out = ROOT / "assets" / "hero.svg"
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}")
