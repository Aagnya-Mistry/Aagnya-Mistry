#!/usr/bin/env python3
"""Pixel garden for the GitHub profile README.

  assets/pixel-garden.svg - one strip, left to right:
      a folding fan that opens wider the longer the current streak,
      the streak + this month's contribution numbers,
      a lily that grows with this month's contributions

Live (what the GitHub Action runs; needs GH_TOKEN and GITHUB_USER):
    python scripts/garden.py
Offline preview with made-up numbers:
    python scripts/garden.py --demo STREAK MONTH_CONTRIBUTIONS [--stage 0-5] [--out DIR]

Standard library only, so the Action needs no pip install.
"""
import argparse
import calendar
import datetime as dt
import json
import math
import os
import random
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

# ── palette: mostly white, pink + gold for the art, teal as the small accent ──
WHITE, SILVER, DIM = "#f0f6fc", "#8b949e", "#30363d"
TEAL = "#2dd4bf"
PINK_D, PINK, PINK_M, PINK_L, PINK_XL = "#7a2350", "#c2477a", "#f472b6", "#f9a8d4", "#fce7f3"
BLOSSOM = "#db2777"
MAGENTA, MAGENTA_L = "#9d174d", "#be185d"
GOLD_D, GOLD, GOLD_L, GOLD_XL, ORANGE = "#b7791f", "#f5c542", "#ffe08a", "#fff6c2", "#ea8a2e"
WOOD_D, WOOD = "#3b0d1e", "#5c1a33"
LEAF_D, LEAF, LEAF_L, STEM = "#064e3b", "#0f766e", "#2dd4bf", "#065f46"
SOIL_D, SOIL = "#3f2a1e", "#6b4430"

STAGE_NAMES = ["seed", "sprout", "leafing", "budding", "opening", "in full bloom"]
FAN_FULL_AT = 30          # streak (days) at which the fan is fully open
FAN_MIN, FAN_MAX = 10, 170  # fan spread in degrees, closed → open


# ═══════════════════════════════ growth rule ═══════════════════════════════

def lily_stage(month_count: int, day_of_month: int, days_in_month: int) -> int:
    """Map this month's contributions to a growth stage: 0 = seed … 5 = full bloom."""
    if month_count == 0:
        return 0
    # judge by pace, so the lily doesn't wilt back to a seed on the 1st of every month:
    # what would this month's total be if the rest of it went like the days so far?
    projected = month_count / day_of_month * days_in_month
    stage = 1 + sum(projected >= t for t in (10, 25, 45, 70))
    stage = min(stage, 1 + month_count)   # each stage needs at least one real contribution
    if day_of_month < 7:
        stage = min(stage, 4)     # a busy first few days can open the flower, not fully bloom it
    return stage


# ═══════════════════════════════ data ═══════════════════════════════

def fetch_calendar(user, token):
    query = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "pixel-garden"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in weeks for d in w["contributionDays"]]
    return sorted(days)


def demo_calendar(streak, month_total, seed=11):
    rng = random.Random(seed)
    today = dt.date.today()
    days = {today - dt.timedelta(i): 0 for i in range(365)}
    gap = today - dt.timedelta(streak)            # the day that breaks the streak
    for d in days:                                # background noise for the year
        if d < gap and d.month != today.month and rng.random() < .45:
            days[d] = rng.randint(1, 6)
    for i in range(streak):
        days[today - dt.timedelta(i)] = 1
    keep_empty = {gap} | ({today - dt.timedelta(1)} if streak == 0 else set())
    month = [d for d in days if (d.year, d.month) == (today.year, today.month)
             and d not in keep_empty and (d > gap or rng.random() < .5)]
    left = month_total - sum(days[d] for d in month)
    for _ in range(max(0, left)):
        days[rng.choice(month)] += 1
    return sorted(days.items())


def streaks(days):
    counts = [c for _, c in days]
    i = len(days) - 1
    if counts[i] == 0:        # today isn't over yet: a streak through yesterday still counts
        i -= 1
    end_i, cur = i, 0
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    start = days[i + 1][0] if cur else None
    end = days[end_i][0] if cur else None
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    return cur, start, end, longest


# ═══════════════════════════════ pixel canvas ═══════════════════════════════

class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.p = [[None] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = math.floor(x), math.floor(y)
        if c and 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def get(self, x, y):
        x, y = math.floor(x), math.floor(y)
        return self.p[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def line(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def blob(self, cx, cy, rx, ry, ang, color):
        """Filled ellipse rotated by `ang` (radians). `color` may be f(u, v) with u, v in [-1, 1]:
        u runs along the long axis, v across it; that is how petals and leaves get shading."""
        R = int(max(rx, ry)) + 2
        ca, sa = math.cos(ang), math.sin(ang)
        for y in range(int(cy) - R, int(cy) + R + 1):
            for x in range(int(cx) - R, int(cx) + R + 1):
                dx, dy = x + .5 - cx, y + .5 - cy
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1:
                    self.set(x, y, color(u, v) if callable(color) else color)

    def svg(self, ox, oy, px):
        """Run-length merge each row, then one <path> per colour: keeps files small."""
        by_color = {}
        for y, row in enumerate(self.p):
            x = 0
            while x < self.w:
                c = row[x]
                if c is None:
                    x += 1
                    continue
                x2 = x
                while x2 + 1 < self.w and row[x2 + 1] == c:
                    x2 += 1
                w = (x2 - x + 1) * px
                by_color.setdefault(c, []).append(f"M{ox + x * px} {oy + y * px}h{w}v{px}h-{w}z")
                x = x2 + 1
        return "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in by_color.items())


def qbez(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])


def curve(c, p0, p1, p2, col, steps=40):
    pts = [qbez(p0, p1, p2, i / steps) for i in range(steps + 1)]
    for a, b in zip(pts, pts[1:]):
        c.line(*a, *b, col)


def frames_svg(canvases, ox, oy, px, step, extra_last=""):
    """Flip-book: each earlier frame flashes for `step` seconds, the last one stays.
    Without animation support, only the last frame shows, so nothing ever looks broken."""
    n, out = len(canvases), []
    for k, cv in enumerate(canvases):
        if k < n - 1:
            out.append(f'<g class="f" style="animation-delay:{k * step:.2f}s;animation-duration:{step}s">'
                       f'{cv.svg(ox, oy, px)}</g>')
        else:
            dur = f' style="animation-duration:{(n - 1) * step:.2f}s"' if n > 1 else ""
            cls = ' class="last"' if n > 1 else ""
            out.append(f"<g{cls}{dur}>{extra_last}{cv.svg(ox, oy, px)}</g>")
    return "\n".join(out)


def css():
    return f"""<style>
    .f{{opacity:0;animation:show 1s steps(1)}}
    @keyframes show{{from,to{{opacity:1}}}}
    .last{{animation:hide 1s steps(1)}}
    @keyframes hide{{from,to{{opacity:0}}}}
    .tw{{animation:tw 2.4s steps(2) infinite}}
    @keyframes tw{{0%,100%{{opacity:1}}50%{{opacity:.2}}}}
    .glow{{animation:glow 4s ease-in-out infinite}}
    @keyframes glow{{0%,100%{{opacity:.55}}50%{{opacity:.9}}}}
    @media (prefers-reduced-motion:reduce){{.f,.last,.tw,.glow{{animation:none!important}}}}
  </style>"""


def sparkle_svg(points, ox, oy, px, color=GOLD_XL):
    out = []
    for i, (x, y) in enumerate(points):
        d = "".join(f"M{ox + (x + a) * px} {oy + (y + b) * px}h{px}v{px}h-{px}z"
                    for a, b in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)))
        out.append(f'<path class="tw" style="animation-delay:-{i * .7:.1f}s" fill="{color}" d="{d}"/>')
    return "".join(out)


# ═══════════════════════════════ the fan ═══════════════════════════════

FAN_W, FAN_H, PIV_X, PIV_Y, R_OUT, R_IN, PLEATS = 60, 58, 30, 31, 28.5, 12.5, 16


def fan_canvas(spread):
    c = Canvas(FAN_W, FAN_H)
    a = math.radians(spread / 2)
    rib_step = 2 * a / PLEATS
    paper = set()
    for y in range(FAN_H):
        for x in range(FAN_W):
            dx, dy = x + .5 - PIV_X, PIV_Y - (y + .5)
            r, ang = math.hypot(dx, dy), math.atan2(dx, dy)
            if r > R_OUT or abs(ang) > a:
                continue
            if r >= R_IN:                                    # pleated paper
                u, v = (ang + a) / (2 * a), (r - R_IN) / (R_OUT - R_IN)
                pleat = min(int(u * PLEATS), PLEATS - 1)
                shades = (PINK, PINK_M, PINK_L) if pleat % 2 else (PINK_M, PINK_L, PINK_XL)
                col = shades[0] if v < .3 else shades[1] if v < .72 else shades[2]
                if r > R_OUT - 1.1:
                    col = GOLD
                elif r < R_IN + 1:
                    col = PINK_D
                c.set(x, y, col)
                paper.add((x, y))
            elif r > 2.5:                                    # bare wooden ribs
                k = round((ang + a) / rib_step)
                if abs(ang - (-a + k * rib_step)) * r < .8:
                    c.set(x, y, WOOD if k % 2 else WOOD_D)
            else:
                c.set(x, y, WOOD_D)

    def at(u, v):
        ang, r = -a + u * 2 * a, R_IN + v * (R_OUT - R_IN)
        return PIV_X + r * math.sin(ang), PIV_Y - r * math.cos(ang)

    def paint(x, y, col):
        if (math.floor(x), math.floor(y)) in paper:
            c.set(x, y, col)

    # blossom branch lives in paper coordinates, so it spreads out as the fan opens
    branch = [(.02, .5), (.2, .6), (.38, .7), (.55, .64), (.72, .78), (.92, .86)]
    twigs = [((.38, .7), (.45, .92)), ((.55, .64), (.62, .42)), ((.2, .6), (.24, .85))]
    for p, q in list(zip(branch, branch[1:])) + twigs:
        (x0, y0), (x1, y1) = at(*p), at(*q)
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(steps + 1):
            paint(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps, WOOD)
    rng = random.Random(7)
    for _ in range(16):
        bx, by = at(rng.uniform(.06, .94), rng.uniform(.4, .95))
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            paint(bx + ox, by + oy, BLOSSOM)
        paint(bx, by, GOLD_L)

    for k in (0, PLEATS):                                    # guard sticks over the paper
        ang = -a + k * rib_step
        for i in range(int(R_OUT * 2)):
            r = i / 2
            c.set(PIV_X + r * math.sin(ang), PIV_Y - r * math.cos(ang), WOOD_D)

    # pivot rivet + tassel
    for ox, oy in ((-1, -1), (0, -1), (-1, 0), (0, 0)):
        c.set(PIV_X + ox, PIV_Y + oy, GOLD)
    c.line(PIV_X, PIV_Y + 1, PIV_X, PIV_Y + 8, GOLD_D)
    c.blob(PIV_X + .5, PIV_Y + 11, 2.3, 2.3, 0, lambda u, v: PINK_XL if u < -.3 and v < -.3 else PINK_M)
    for x in range(PIV_X - 1, PIV_X + 2):
        c.set(x, PIV_Y + 14, GOLD)
    for x in range(PIV_X - 2, PIV_X + 3):
        c.set(x, PIV_Y + 15, GOLD_L)
    for i in range(10):
        half = 2 + i * .32
        for x in range(math.floor(PIV_X + .5 - half), math.ceil(PIV_X + .5 + half)):
            if i == 9 and x % 2:
                continue                                     # ragged ends
            c.set(x, PIV_Y + 16 + i, PINK_M if x % 2 else PINK)
    return c


# ═══════════════════════════════ the lily ═══════════════════════════════

LILY_W, LILY_H, BASE = 40, 56, (20, 49)


def leaf(c, ax, ay, deg, length, width):
    r = math.radians(deg)
    dx, dy = math.cos(r), -math.sin(r)
    flip = dx < 0

    def shade(u, v):
        v = -v if flip else v
        if abs(v) < .2 and u < .8:
            return LEAF_L
        return LEAF if v < 0 else LEAF_D
    c.blob(ax + dx * length / 2, ay + dy * length / 2, length / 2, width, math.atan2(dy, dx), shade)


def petal(c, fx, fy, deg, L, W, back, squash=.85):
    r = math.radians(deg)
    dx, dy = math.sin(r), -math.cos(r) * squash
    n = math.hypot(dx, dy)
    dx, dy, L = dx / n, dy / n, L * n
    g = (GOLD_D, GOLD, GOLD_L) if back else (GOLD, GOLD_L, GOLD_XL)

    def shade(u, v):
        if u < -.15 and abs(v) < .55 - (u + 1) * .3:
            return MAGENTA if back else MAGENTA_L           # the dark heart of the lily
        if u > .78:
            return ORANGE                                     # sun-kissed tips
        if abs(v) > .7:
            return g[0]
        return g[2] if abs(v) < .25 else g[1]
    c.blob(fx + dx * L / 2, fy + dy * L / 2, L / 2, W, math.atan2(dy, dx), shade)
    return fx + dx * L, fy + dy * L


def stamen(c, f, ctrl, tip):
    curve(c, f, ctrl, tip, GOLD)
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        c.set(tip[0] + ox, tip[1] + oy, GOLD_L)
    c.set(*tip, GOLD_XL)


def lily_canvas(stage):
    c = Canvas(LILY_W, LILY_H)
    c.blob(20, 51.5, 13, 3.2, 0, lambda u, v: SOIL if v < .1 else SOIL_D)
    for x, y in ((11, 51), (27, 52), (16, 53)):
        c.set(x, y, SILVER)
    for (x0, y0, x1, y1, col) in ((7, 51, 6, 47, LEAF), (8, 51, 9, 46, LEAF_L), (32, 51, 33, 47, LEAF),
                                  (33, 51, 31, 48, LEAF_L)):
        c.line(x0, y0, x1, y1, col)
    if stage == 0:
        c.blob(20, 48.6, 2.2, 1.5, 0, lambda u, v: GOLD_L if u < -.2 and v < 0 else GOLD_D)
        c.set(20, 46, LEAF_L)                                 # the first hint of green
        return c, []

    height = {1: 5, 2: 14, 3: 28, 4: 32, 5: 34}[stage]
    top = (BASE[0] + (3 if stage >= 3 else 0), BASE[1] - height)
    ctrl = (BASE[0] - (7 if stage >= 3 else 1), BASE[1] - height * .5)
    on_stem = lambda t: qbez(BASE, ctrl, top, t)

    leaves = {
        1: [(1, 150, 3, 1.1), (1, 30, 3, 1.1)],
        2: [(.05, 165, 8, 2.4), (.05, 15, 8, 2.4), (.5, 140, 5, 1.6), (1, 120, 3, 1), (1, 60, 3, 1)],
        3: [(0, 170, 11, 3), (0, 10, 11, 3), (.03, 135, 9, 2.6), (.03, 45, 9, 2.6), (.35, 25, 7, 2)],
    }
    leaves[4] = leaves[3] + [(.02, 95, 7, 2.2), (.45, 160, 7, 2)]
    leaves[5] = leaves[4] + [(0, 185, 12, 2.6)]
    for t, deg, length, width in sorted(leaves[stage], key=lambda l: -l[2]):
        if t > .9:
            continue
        leaf(c, *on_stem(t), deg, length, width)

    for i in range(height * 3 + 1):                           # stem, 2px for older plants
        x, y = on_stem(i / (height * 3))
        c.set(x, y, STEM)
        if stage >= 2:
            c.set(x + 1, y, LEAF)
    for t, deg, length, width in leaves[stage]:
        if t > .9:
            leaf(c, *on_stem(t), deg, length, width)

    fx, fy = top
    sparkles = []
    if stage == 3:                                            # closed bud
        c.blob(fx, fy - 5, 3, 6.5, 0, lambda u, v: PINK_M if v < -.45 else
               (GOLD_L if u < -.2 else GOLD) if v < .3 else LEAF)
        c.line(fx - 2, fy, fx - 4, fy - 4, LEAF)
        c.line(fx + 2, fy, fx + 4, fy - 4, LEAF)
    elif stage == 4:                                          # opening
        for d in (-62, 62):
            petal(c, fx, fy, d, 10, 2.8, True)
        c.blob(fx, fy - 1, 1.8, 1.4, 0, MAGENTA)
        stamen(c, (fx, fy - 1), (fx - 1, fy - 5), (fx + 1, fy - 8))
        for d in (-24, 24):
            petal(c, fx, fy, d, 9, 2.6, False)
        sparkles = [(fx - 9, fy - 6), (fx + 9, fy - 9)]
    elif stage == 5:                                          # full bloom
        for d in (-38, 38):
            petal(c, fx, fy, d, 13, 3.6, True)
        for d in (-98, 98):
            tx, ty = petal(c, fx, fy, d, 14, 3.4, False)
            c.set(tx, ty + 1, ORANGE)                         # recurved tip
        c.blob(fx, fy, 2.6, 2.1, 0, MAGENTA)
        for d in (-150, 150):
            petal(c, fx, fy, d, 10.5, 3.2, False)
        rng = random.Random(5)
        for _ in range(22):                                   # golden freckles
            d = rng.choice((-38, 38, -98, 98, -150, 150))
            t = rng.uniform(1.5, 6)
            r = math.radians(d)
            x, y = fx + math.sin(r) * t + rng.uniform(-.8, .8), fy - math.cos(r) * t * .85
            if c.get(x, y) in (MAGENTA, MAGENTA_L, GOLD, GOLD_L):
                c.set(x, y, GOLD_XL)
        stamen(c, (fx, fy), (fx - 7, fy - 3), (fx - 6, fy - 11))
        stamen(c, (fx, fy), (fx + 2, fy - 7), (fx + 1, fy - 13))
        stamen(c, (fx, fy), (fx + 7, fy - 2), (fx + 7, fy - 9))
        sparkles = [(fx - 15, fy - 9), (fx + 13, fy - 12), (fx + 15, fy + 6), (fx - 16, fy + 9), (fx - 2, fy - 18)]
    return c, sparkles


def month_grid(mdays, today, x0, y0):
    first = today.replace(day=1)
    n = calendar.monthrange(today.year, today.month)[1]
    counts = {d.day: c for d, c in mdays}
    top = max(counts.values(), default=0)
    levels = [("#21262d", "#161b22"), (PINK_D, "#4a1430"), (PINK, PINK_D), (PINK_M, PINK), (GOLD, GOLD_D)]
    cell, gap, out = 16, 5, []
    for i, ch in enumerate("MTWTFSS"):
        out.append(f'<text x="{x0 + i * (cell + gap) + 4}" y="{y0 - 10}" font-family="{SANS}" '
                   f'font-size="10" fill="{SILVER}">{ch}</text>')
    for day in range(1, n + 1):
        idx = first.weekday() + day - 1
        x, y = x0 + (idx % 7) * (cell + gap), y0 + (idx // 7) * (cell + gap)
        if day > today.day:
            out.append(f'<rect x="{x + 1}" y="{y + 1}" width="{cell - 2}" height="{cell - 2}" fill="none" '
                       f'stroke="{DIM}" stroke-width="2"/>')
            continue
        cnt = counts.get(day, 0)
        lvl = 0 if cnt == 0 else min(4, math.ceil(4 * cnt / top))
        face, side = levels[lvl]
        out.append(f'<rect x="{x + 3}" y="{y + 3}" width="{cell}" height="{cell}" fill="{side}"/>'
                   f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{face}"><title>{today:%b} {day}: {cnt}</title></rect>')
        if day == today.day:
            out.append(f'<rect x="{x - 3}" y="{y - 3}" width="{cell + 6}" height="{cell + 6}" fill="none" '
                       f'stroke="{TEAL}" stroke-width="2"/>')
    return "".join(out)


def pixel_garden_svg(cur, start, end, longest, year_total, mdays, today, stage):
    """One 1000x300 strip: fan | streak + month stats | lily."""
    # ── fan (left) ──
    frac = min(cur, FAN_FULL_AT) / FAN_FULL_AT
    target = FAN_MIN + frac * (FAN_MAX - FAN_MIN)
    spreads = [target] if frac == 0 else [FAN_MIN + (target - FAN_MIN) * k / 6 for k in range(7)]
    fx0, fy0 = 14, 26
    fan_glow = (f'<ellipse class="glow" cx="{fx0 + PIV_X * 4}" cy="{fy0 + (PIV_Y - 12) * 4}" '
                f'rx="{60 + 70 * frac:.0f}" ry="{40 + 40 * frac:.0f}" fill="url(#fanGlow)"/>')
    fan = frames_svg([fan_canvas(a) for a in spreads], fx0, fy0, 4, .14)

    # ── lily (right) ──
    lx, ly = 826, 36
    frames = [lily_canvas(k)[0] for k in range(stage + 1)]
    _, sparkles = lily_canvas(stage)
    hx, hy = BASE[0] + 3, BASE[1] - {3: 28, 4: 32, 5: 34}.get(stage, 0)
    lily_glow = (f'<circle class="glow" cx="{lx + hx * 4}" cy="{ly + hy * 4}" r="{60 if stage == 5 else 36}" '
                 f'fill="url(#lilyGlow)"/>') if stage >= 4 else ""
    lily = frames_svg(frames, lx, ly, 4, .45, extra_last=lily_glow)
    sp = sparkle_svg(sparkles, lx, ly, 4)
    if sp:                                                   # sparkles join the last frame
        lily = lily[:lily.rfind("</g>")] + sp + "</g>"

    # ── streak numbers (middle left) ──
    ax = 292
    span = f"{start:%b %d} → {end:%b %d}" if cur else "no active streak · fan closed"
    hdots = "".join(f"M{ax + i * 8} 152h4v4h-4z" for i in range(30))

    # ── month numbers (middle right) ──
    bx = 580
    mcount = sum(c for _, c in mdays)
    bar = "".join(f'<rect x="{bx + i * 30}" y="282" width="24" height="6" '
                  f'fill="{(GOLD if i == 4 else PINK_M) if i < stage else DIM}"/>' for i in range(5))
    vdots = "".join(f"M558 {34 + i * 8}h3v3h-3z" for i in range(30))

    t = lambda x, y, txt, size=14, fill=SILVER, extra="": (
        f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" fill="{fill}"{extra}>{txt}</text>')
    label = lambda x, y, txt: t(x, y, txt, 13, GOLD, ' font-weight="600" letter-spacing="2"')
    # a big number with its unit right after it; the tspan flow avoids measuring text widths
    stat = lambda x, y, n, size, unit, usize: t(
        x, y, f'<tspan font-size="{size}" font-weight="700" fill="{WHITE}">{n}</tspan>'
              f'<tspan dx="8" font-size="{usize}">{unit}</tspan>', usize)
    plural = lambda n, word: word if n == 1 else word + "s"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 300" width="1000" height="300" role="img" aria-label="Streak {cur} days, longest {longest}; {mcount} contributions in {today:%B}; lily {STAGE_NAMES[stage]}">
  <title>Streak: {cur} days (longest {longest}) · {mcount} contributions in {today:%B} · lily: {STAGE_NAMES[stage]}</title>
  {css()}
  <defs>
    <radialGradient id="fanGlow"><stop offset="0" stop-color="{PINK_M}" stop-opacity=".45"/><stop offset=".6" stop-color="#a21caf" stop-opacity=".12"/><stop offset="1" stop-color="#a21caf" stop-opacity="0"/></radialGradient>
    <radialGradient id="lilyGlow"><stop offset="0" stop-color="{GOLD_L}" stop-opacity=".55"/><stop offset=".5" stop-color="{PINK_M}" stop-opacity=".18"/><stop offset="1" stop-color="{PINK_M}" stop-opacity="0"/></radialGradient>
  </defs>
  {fan_glow}
  {fan}
  {label(ax, 48, "CURRENT STREAK")}
  {stat(ax, 110, cur, 60, plural(cur, "day"), 20)}
  {t(ax, 136, span)}
  <path fill="{DIM}" d="{hdots}"/>
  {label(ax, 182, "LONGEST")}
  {stat(ax, 212, longest, 26, plural(longest, "day"), 14)}
  {label(ax, 240, "PAST YEAR")}
  {stat(ax, 270, f"{year_total:,}", 26, plural(year_total, "contribution"), 14)}
  {t(ax, 294, f'the fan is <tspan fill="{TEAL}">{round(frac * 100)}% open</tspan>', 13)}
  <path fill="{DIM}" d="{vdots}"/>
  {label(bx, 48, f"{today:%B}".upper())}
  {stat(bx, 92, mcount, 40, plural(mcount, "contribution"), 16)}
  {month_grid(mdays, today, bx, 124)}
  {t(bx, 274, f'stage {stage}/5 · <tspan fill="{PINK_L}">{STAGE_NAMES[stage]}</tspan>', 14, WHITE)}
  {bar}
  {lily}
</svg>
"""


# ═══════════════════════════════ main ═══════════════════════════════

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", nargs=2, type=int, metavar=("STREAK", "MONTH"))
    ap.add_argument("--stage", type=int, help="force a lily stage 0-5 (preview only)")
    ap.add_argument("--out", default=str(ROOT / "assets"))
    args = ap.parse_args()

    if args.demo:
        days = demo_calendar(*args.demo)
    else:
        user = os.environ.get("GITHUB_USER")
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not (user and token):
            raise SystemExit("set GITHUB_USER and GH_TOKEN (or use --demo)")
        days = fetch_calendar(user, token)

    today = days[-1][0]
    cur, start, end, longest = streaks(days)
    mdays = [(d, c) for d, c in days if (d.year, d.month) == (today.year, today.month)]
    mcount = sum(c for _, c in mdays)
    stage = args.stage if args.stage is not None else lily_stage(
        mcount, today.day, calendar.monthrange(today.year, today.month)[1])
    stage = max(0, min(5, stage))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    svg = pixel_garden_svg(cur, start, end, longest, sum(c for _, c in days), mdays, today, stage)
    (out / "pixel-garden.svg").write_text(svg, encoding="utf-8")
    print(f"streak={cur} longest={longest} month={mcount} stage={stage} ({STAGE_NAMES[stage]}) -> {out}")


if __name__ == "__main__":
    main()
