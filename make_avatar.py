"""Pixel-art avatar for the README hero. Run:  python make_avatar.py

Each character in the grid is one pixel. Edit the grid, re-run, done.
Palette is ~90% white/silver with a teal accent, on a transparent background.
"""
from pathlib import Path

PALETTE = {
    "W": "#f0f6fc",   # white
    "S": "#8b949e",   # silver
    "D": "#161b22",   # screen
    "T": "#2dd4bf",   # teal
    "t": "#0f766e",   # deep teal
    "*": "#ffffff",   # sparkle core   (twinkles)
    "+": "#c9d1d9",   # sparkle arms   (twinkles)
    "C": "#2dd4bf",   # cursor         (blinks)
}

FRAME_TOP = [
    "..+.....................",
    ".+*+.................*..",
    "..+.....................",
    "...SSSSSSSSSSSSSSSSSS...",
]

# the laptop screen, 10 rows x 16 columns (D = off, T/t = teal, S = dim, C = cursor)
SCREEN = [
    "DDDDDDDDDDDDDDDD",
    "DDDDDDDDDTDDDDDD",
    "DDDDTDDDDTDTDDDD",
    "DDDTDDDDTDDDTDDD",
    "DDTDDDDDTDDDDTDD",
    "DDDTDDDTDDDDTDDD",
    "DDDDTDDTDDDTDDDD",
    "DDDDDDTDDDDDDDDD",
    "DDSSSSDttttCDDDD",
    "DDDDDDDDDDDDDDDD",
]

FRAME_BOTTOM = [
    "...SSSSSSSSSSSSSSSSSS...",
    "..WWWWWWWWWWWWWWWWWWWW..",
    ".WWSWSWSWSWSWSWSWSWSWWW.",
    ".WWWWWWWSSSSSSSSWWWWWWW.",
    "..SSSSSSSSSSSSSSSSSSSS..",
    "........................",
    ".*....................+.",
    "....................+*+.",
    ".....................+..",
]

PX = 5  # size of one pixel in SVG units


def build():
    assert len(SCREEN) == 10 and all(len(r) == 16 for r in SCREEN), "screen must be 10 rows x 16 cols"
    grid = FRAME_TOP + [f"...S{row}S..." for row in SCREEN] + FRAME_BOTTOM
    w, h = len(grid[0]) * PX, len(grid) * PX
    rects = []
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            cls = {"*": ' class="tw"', "+": ' class="tw"', "C": ' class="blink"'}.get(ch, "")
            rects.append(f'<rect x="{x*PX}" y="{y*PX}" width="{PX}" height="{PX}" fill="{PALETTE[ch]}"{cls}/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges" role="img" aria-label="pixel-art laptop">
  <style>
    .tw{{animation:tw 2.4s steps(2) infinite}}
    @keyframes tw{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}
    .blink{{animation:blink 1s steps(1) infinite}}
    @keyframes blink{{50%{{opacity:0}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
  </style>
  {chr(10).join('  ' + r for r in rects).strip()}
</svg>
"""


if __name__ == "__main__":
    out = Path(__file__).parent / "assets" / "avatar.svg"
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print("wrote", out)
