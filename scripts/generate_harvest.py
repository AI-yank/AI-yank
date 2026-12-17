#!/usr/bin/env python3
"""
Standalone, zero-dependency GitHub Contribution Harvest Game SVG generator.
Fetches live 53x7 contribution data from GitHub's GraphQL API (when GITHUB_TOKEN
is set) and renders dark + light animated Q-style pixel-art harvest SVGs:
  - assets/waifu-harvest-dark.svg
  - assets/waifu-harvest-light.svg

More commits on a day = LARGER grown crop!
  - NONE (0)           : Tilled soil / paddy water
  - FIRST_QUARTILE (1) : Tiny sprout
  - SECOND_QUARTILE (2): Medium budding crop
  - THIRD_QUARTILE (3) : Large ripe crop
  - FOURTH_QUARTILE (4): Giant sparkling overflowing prize crop!

Usage:
  GITHUB_TOKEN=... python3 scripts/generate_harvest.py --username AI-yank --out-dir assets
"""

import argparse
import json
import math
import os
import random
import urllib.request
import urllib.error

W, H = 30, 28

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


# ---------------------------------------------------------------------------
# 1. GitHub GraphQL Contribution Fetcher (stdlib only, no pip packages!)
# ---------------------------------------------------------------------------
def fetch_github_contributions(username, token):
    """Return (grid[row][col], total_contributions) for the last ~53 weeks."""
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                weekday
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "waifu-harvest-action",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")

    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"][-53:]  # keep up to 53 most recent weeks
    cols = len(weeks)
    grid = [[0 for _ in range(cols)] for _ in range(7)]
    for c, week in enumerate(weeks):
        for day in week["contributionDays"]:
            r = int(day["weekday"])
            lvl = LEVEL_MAP.get(day["contributionLevel"], 0)
            if 0 <= r < 7:
                grid[r][c] = lvl
    return grid, total


def fallback_contributions(cols=53):
    """Deterministic demo contribution grid used when running offline without GITHUB_TOKEN."""
    grid = [[0 for _ in range(cols)] for _ in range(7)]
    for r in range(7):
        for c in range(cols):
            v = ((c * 37 + r * 17 + (c ^ r) * 13) * 2654435761) & 0xFFFFFFFF
            p = v % 100
            boost = 16 if c > 40 else (8 if c > 25 else 0)
            p = max(0, p - boost)
            if p < 24:
                lvl = 0
            elif p < 52:
                lvl = 1
            elif p < 74:
                lvl = 2
            elif p < 89:
                lvl = 3
            else:
                lvl = 4
            grid[r][c] = lvl
    return grid, None


# ---------------------------------------------------------------------------
# 2. Pixel Grid Helpers
# ---------------------------------------------------------------------------
def make_canvas(w=W, h=H):
    return [["." for _ in range(w)] for _ in range(h)]


def put(grid, x, y, ch):
    if 0 <= y < len(grid) and 0 <= x < len(grid[0]):
        grid[y][x] = ch


def hline(grid, x1, x2, y, ch):
    for x in range(x1, x2 + 1):
        put(grid, x, y, ch)


def rect(grid, x1, y1, x2, y2, ch):
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            put(grid, x, y, ch)


def add_outline(grid, outline_ch="O"):
    h, w = len(grid), len(grid[0])
    out = [row[:] for row in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] == ".":
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] != ".":
                        out[y][x] = outline_ch
                        break
    return out


def grid_to_svg_rects(grid, color_map):
    rects = []
    for y, row in enumerate(grid):
        x = 0
        w = len(row)
        while x < w:
            ch = row[x]
            if ch == ".":
                x += 1
                continue
            x2 = x + 1
            while x2 < w and row[x2] == ch:
                x2 += 1
            fill = color_map[ch]
            rects.append(f'<rect x="{x}" y="{y}" width="{x2 - x}" height="1" fill="{fill}"/>')
            x = x2
    return "".join(rects)


# ---------------------------------------------------------------------------
# 3. Polished Q-Style (30x28) AI Waifu Sprites
# ---------------------------------------------------------------------------
def build_q_frame(char_id, frame):
    g = make_canvas(W, H)
    bob = -1 if frame in (1, 3) else 0
    sway = -1 if frame == 0 else (1 if frame == 2 else 0)
    blink = (frame == 3)
    sparkle = (frame in (1, 3))
    y0 = 4 + bob

    # Back features (wings, tails, hair)
    if char_id == "claude":
        rect(g, 7, y0 + 5, 22, y0 + 14, "h")
        rect(g, 5, y0 + 9, 9, y0 + 16, "H")
        hline(g, 5 + sway, 8 + sway, y0 + 17, "H")
        hline(g, 6 + sway, 8 + sway, y0 + 18, "h")
        put(g, 5 + sway, y0 + 18, "L")
        rect(g, 21, y0 + 10, 23, y0 + 16, "H")
        hline(g, 22, 23 + (1 if sway > 0 else 0), y0 + 17, "h")
        put(g, 23 + (1 if sway > 0 else 0), y0 + 18, "h")

    elif char_id == "gpt":
        wy = 15 + bob + (-1 if frame in (1, 3) else 0)
        hline(g, 2, 8, wy, "X")
        hline(g, 1, 7, wy + 1, "h")
        hline(g, 2, 6, wy + 2, "H")
        put(g, 1, wy + 2, "X")
        put(g, 3, wy + 3, "h")
        put(g, 6, wy + 3, "h")
        hline(g, 21, 27, wy, "X")
        hline(g, 22, 28, wy + 1, "h")
        hline(g, 23, 27, wy + 2, "H")
        put(g, 28, wy + 2, "X")
        put(g, 26, wy + 3, "h")
        put(g, 23, wy + 3, "h")
        rect(g, 7, y0 + 5, 22, y0 + 14, "h")
        rect(g, 6, y0 + 10, 9, y0 + 16, "H")
        hline(g, 6 + sway, 9, y0 + 17, "h")
        put(g, 7 + sway, y0 + 18, "T")
        ty = 22 + bob + (1 if frame == 0 else 0)
        hline(g, 5, 10, ty, "H")
        hline(g, 4, 9, ty + 1, "h")
        hline(g, 2, 5, ty, "h")
        put(g, 3, ty - 1, "X")
        put(g, 5, ty - 1, "X")
        put(g, 7, ty - 1, "T")
        put(g, 2, ty + 1, "H")

    elif char_id == "gemini":
        rect(g, 7, y0 + 5, 22, y0 + 13, "h")
        rect(g, 5, y0 + 9, 8, y0 + 12, "H")
        hline(g, 5 + sway, 8 + sway, y0 + 13, "M")
        hline(g, 4 + sway, 7 + sway, y0 + 14, "M")
        hline(g, 5 + sway, 7 + sway, y0 + 15, "m")
        put(g, 6 + sway, y0 + 16, "m")
        rect(g, 21, y0 + 9, 24, y0 + 12, "H")
        rx = 1 if sway > 0 else 0
        hline(g, 21 + rx, 24 + rx, y0 + 13, "M")
        hline(g, 22 + rx, 24 + rx, y0 + 14, "M")
        hline(g, 22 + rx, 24 + rx, y0 + 15, "m")
        put(g, 23 + rx, y0 + 16, "m")
        ty = 22 + bob + (-1 if frame == 2 else 0)
        hline(g, 7, 10, ty, "h")
        hline(g, 4, 7, ty, "H")
        hline(g, 3, 5, ty - 1, "M")
        put(g, 2, ty - 2, "m")
        put(g, 3, ty - 2, "m")

    elif char_id == "deepseek":
        rect(g, 7, y0 + 5, 22, y0 + 14, "h")
        rect(g, 5, y0 + 10, 9, y0 + 16, "H")
        hline(g, 5 + sway, 8 + sway, y0 + 17, "L")
        rect(g, 21, y0 + 10, 23, y0 + 15, "H")
        ty = 22 + bob + (1 if frame == 0 else (-1 if frame == 2 else 0))
        hline(g, 6, 10, ty, "G")
        hline(g, 5, 9, ty + 1, "G")
        hline(g, 6, 8, ty + 1, "a")
        hline(g, 4, 6, ty - 1, "G")
        put(g, 2, ty - 3, "G")
        put(g, 3, ty - 2, "G")
        put(g, 4, ty - 2, "G")
        put(g, 1, ty - 1, "G")
        put(g, 2, ty - 1, "G")
        put(g, 2, ty, "a")

    # Tiny 2px stubby Q-style feet
    fy = 24
    if frame == 0:
        rect(g, 12, fy, 13, fy + 1, "F")
        rect(g, 17, fy - 1, 18, fy, "F")
    elif frame == 2:
        rect(g, 12, fy - 1, 13, fy, "F")
        rect(g, 17, fy, 18, fy + 1, "F")
    else:
        rect(g, 12, fy - 1, 13, fy, "F")
        rect(g, 16, fy - 1, 17, fy, "F")

    if char_id in ("gemini", "deepseek"):
        put(g, 12, fy - 1 if frame != 0 else fy, "C")
        put(g, 17 if frame not in (1, 3) else 16, fy - 1 if frame != 2 else fy, "C")

    # Compact 5px Q-style dress
    by = 19 + bob
    rect(g, 11, by, 19, by + 2, "C")
    rect(g, 10, by + 2, 20, by + 4, "K")

    if char_id == "claude":
        rect(g, 11, by, 19, by + 1, "C")
        hline(g, 11, 19, by, "s")
        put(g, 15, by, "A")
        put(g, 15, by + 1, "K")
        hline(g, 11, 19, by + 2, "K")
        rect(g, 10, by + 3, 20, by + 4, "C")
        put(g, 15, by + 3, "T")
        put(g, 15, by + 4, "T")
        put(g, 11, by + 4, "K")
        put(g, 19, by + 4, "K")
    elif char_id == "gpt":
        rect(g, 11, by, 19, by + 1, "C")
        hline(g, 11, 19, by, "T")
        put(g, 15, by, "X")
        put(g, 15, by + 1, "T")
        rect(g, 10, by + 2, 20, by + 4, "C")
        hline(g, 11, 19, by + 2, "X")
        put(g, 12, by + 3, "h")
        put(g, 15, by + 3, "h")
        put(g, 18, by + 3, "h")
        hline(g, 10, 20, by + 4, "T")
    elif char_id == "gemini":
        rect(g, 11, by, 19, by + 1, "K")
        hline(g, 14, 16, by, "C")
        put(g, 15, by + 1, "a")
        hline(g, 11, 19, by + 2, "M")
        rect(g, 10, by + 3, 20, by + 4, "K")
        rect(g, 13, by + 3, 17, by + 4, "C")
        put(g, 11, by + 4, "a")
        put(g, 19, by + 4, "a")
    elif char_id == "deepseek":
        rect(g, 11, by, 19, by + 1, "K")
        rect(g, 14, by, 16, by + 1, "C")
        put(g, 15, by, "k")
        rect(g, 10, by + 2, 20, by + 4, "K")
        rect(g, 13, by + 2, 17, by + 3, "C")
        hline(g, 10, 20, by + 4, "C")

    # Stubby arms
    arm_ly = by + 1 + (1 if frame == 2 else 0)
    arm_ry = by + 1 + (1 if frame == 0 else 0)
    put(g, 10, arm_ly, "C")
    put(g, 9, arm_ly + 1, "S")
    put(g, 20, arm_ry, "C")
    put(g, 21, arm_ry + 1, "S")

    if char_id == "claude":
        rect(g, 10, by, 12, by + 2, "X")
        put(g, 11, by + 1, "A")

    # Large Q-style head & glossy 3x4 eyes
    rect(g, 9, y0 + 5, 21, y0 + 13, "S")
    hline(g, 10, 20, y0 + 14, "S")
    put(g, 9, y0 + 12, "s")
    put(g, 10, y0 + 13, "s")
    put(g, 10, y0 + 14, "s")

    if blink:
        bch = "O" if char_id == "gemini" else "e"
        hline(g, 11, 13, y0 + 10, bch)
        put(g, 11, y0 + 11, bch)
        hline(g, 17, 19, y0 + 10, bch)
        put(g, 19, y0 + 11, bch)
    else:
        for eye_idx, ex in enumerate((11, 17)):
            if char_id == "gemini" and eye_idx == 1:
                e_main, e_dark, e_shine = "Y", "y", "W"
            else:
                e_main, e_dark, e_shine = "E", "e", "a"
            hline(g, ex, ex + 2, y0 + 8, e_dark)
            rect(g, ex, y0 + 9, ex + 2, y0 + 11, e_main)
            put(g, ex + 1, y0 + 9, e_dark)
            put(g, ex, y0 + 9, "W")
            put(g, ex + 2, y0 + 11, e_shine)

    hline(g, 10, 11, y0 + 12, "B")
    hline(g, 19, 20, y0 + 12, "B")
    put(g, 15, y0 + 13, "B")
    put(g, 16, y0 + 13, "s")

    # Hair crown & bangs
    hline(g, 11, 19, y0, "H")
    hline(g, 9, 21, y0 + 1, "H")
    hline(g, 8, 22, y0 + 2, "H")
    rect(g, 7, y0 + 3, 22, y0 + 6, "H")

    if char_id == "gpt":
        hline(g, 10, 12, y0 + 1, "h")
        hline(g, 17, 19, y0 + 1, "h")
        hline(g, 8, 22, y0 + 5, "h")
        put(g, 14, y0 + 4, "h")
        put(g, 15, y0 + 4, "h")
    else:
        hline(g, 11, 13, y0 + 2, "L")
        hline(g, 16, 18, y0 + 2, "L")
        put(g, 10, y0 + 3, "L")
        put(g, 14, y0 + 3, "L")
        put(g, 19, y0 + 3, "L")

    hline(g, 8, 22, y0 + 6, "H")
    for bx in (10, 14, 15, 16, 20):
        put(g, bx, y0 + 7, "H")
    put(g, 15, y0 + 8, "h")
    for sy in range(y0 + 7, y0 + 14):
        put(g, 8, sy, "H")
        put(g, 9, sy, "H" if sy < y0 + 10 else "h")
    for sy in range(y0 + 7, y0 + 13):
        put(g, 21, sy, "H" if sy < y0 + 10 else "h")
        put(g, 22, sy, "h")

    # Head accessories
    if char_id == "claude":
        put(g, 19, y0 + 1, "A")
        put(g, 19, y0 + 3, "A")
        put(g, 18, y0 + 2, "A")
        put(g, 20, y0 + 2, "A")
        put(g, 19, y0 + 2, "W" if sparkle else "a")
        put(g, 21, y0 + 2, "K")
        put(g, 21, y0 + 3, "K")
        put(g, 22, y0 + 3, "K")
        put(g, 21, y0 + 4, "C")
        put(g, 22, y0 + 4, "C")
    elif char_id == "gpt":
        put(g, 9, y0 + 1, "G")
        put(g, 8, y0, "X")
        put(g, 8, y0 - 1, "G")
        put(g, 9, y0 - 2, "X")
        put(g, 21, y0 + 1, "G")
        put(g, 22, y0, "X")
        put(g, 22, y0 - 1, "G")
        put(g, 21, y0 - 2, "X")
        put(g, 15, y0 - 1, "H")
        put(g, 16, y0 - 1, "h")
        put(g, 23, y0 + 6, "S")
        put(g, 21, y0 + 3, "X")
        put(g, 22, y0 + 3, "W")
    elif char_id == "gemini":
        hline(g, 8, 10, y0 + 1, "H")
        put(g, 8, y0, "H")
        put(g, 9, y0, "H")
        put(g, 8, y0 - 1, "H")
        put(g, 9, y0 + 1, "B")
        hline(g, 19, 21, y0 + 1, "H")
        put(g, 20, y0, "H")
        put(g, 21, y0, "H")
        put(g, 21, y0 - 1, "H")
        put(g, 20, y0 + 1, "B")
        put(g, 14, y0 - 1, "H")
        put(g, 15, y0 - 2, "L")
        put(g, 20, y0 + 2, "a")
        put(g, 20, y0 + 4, "a")
        put(g, 19, y0 + 3, "a")
        put(g, 21, y0 + 3, "a")
        put(g, 20, y0 + 3, "W")
        if sparkle:
            put(g, 4, y0 + 1, "a")
            put(g, 5, y0 + 2, "W")
            put(g, 26, y0 + 1, "a")
    elif char_id == "deepseek":
        hline(g, 10, 20, y0 + 1, "C")
        for hx in (11, 13, 15, 17, 19):
            put(g, hx, y0, "C")
        put(g, 13, y0 - 1, "H")
        put(g, 14, y0 - 2, "H")
        put(g, 15, y0 - 2, "L")
        put(g, 16, y0 - 1, "H")
        hline(g, 6, 7, y0 + 5, "G")
        hline(g, 4, 6, y0 + 6, "G")
        hline(g, 3, 5, y0 + 7, "G")
        put(g, 5, y0 + 7, "a")
        hline(g, 22, 23, y0 + 5, "G")
        hline(g, 23, 25, y0 + 6, "G")
        hline(g, 24, 26, y0 + 7, "G")
        put(g, 24, y0 + 7, "a")

    return add_outline(g, "O")


PALETTES = {
    "claude": {
        "name": "Claude",
        "accent": "#E8743B",
        "colors": {
            "O": "#2A1812", "S": "#FFE9DC", "s": "#D8A990", "B": "#FF98A4",
            "W": "#FFFFFF", "E": "#D4622A", "e": "#5C240E", "H": "#E8743B",
            "h": "#B84A1E", "L": "#FFAB73", "G": "#C85A28", "A": "#FFA940",
            "a": "#FFF0C2", "C": "#FAF4EB", "T": "#E8743B", "K": "#242228",
            "k": "#141218", "F": "#E8D5C4", "X": "#6B3820", "M": "#F4A582",
            "m": "#FFF0C2", "Y": "#FFA940", "y": "#5C240E",
        },
    },
    "gpt": {
        "name": "GPT",
        "accent": "#C4B5FD",
        "colors": {
            "O": "#33304A", "S": "#FFF0E8", "s": "#E6C4B6", "B": "#FFAAC0",
            "W": "#FFFFFF", "E": "#9E88D4", "e": "#51407A", "H": "#FFFFFF",
            "h": "#C6CCE2", "L": "#F4F6FC", "G": "#AEB6D0", "A": "#E2E6F2",
            "a": "#E0D7FF", "C": "#FFFFFF", "T": "#AEB6D2", "K": "#DDE2F2",
            "k": "#AEB6D0", "F": "#E2E7F5", "X": "#8790B0", "M": "#C6CCE2",
            "m": "#FFFFFF", "Y": "#9E88D4", "y": "#51407A",
        },
    },
    "gemini": {
        "name": "Gemini",
        "accent": "#A78BFA",
        "colors": {
            "O": "#1D1638", "S": "#FFEAE0", "s": "#ECC4B8", "B": "#FF9EC4",
            "W": "#FFFFFF", "E": "#E84A7F", "e": "#7A1C42", "Y": "#F5B82E",
            "y": "#8A5608", "H": "#7388F5", "h": "#4B5CC4", "L": "#B8C6FF",
            "G": "#60A5FA", "M": "#B07CF7", "m": "#F096F5", "A": "#C4B5FD",
            "a": "#93E5FF", "C": "#FFFFFF", "T": "#8B5CF6", "K": "#23214A",
            "k": "#141230", "F": "#4A3D8F", "X": "#23214A",
        },
    },
    "deepseek": {
        "name": "DeepSeek",
        "accent": "#5B94D6",
        "colors": {
            "O": "#121A33", "S": "#FFEAE0", "s": "#ECC5B4", "B": "#FF98B0",
            "W": "#FFFFFF", "E": "#6B6DC4", "e": "#2D2E66", "H": "#5B94D6",
            "h": "#3869A8", "L": "#96C8F8", "G": "#2C4278", "A": "#7DD3FC",
            "a": "#CBE8FF", "C": "#FFFFFF", "T": "#5B94D6", "K": "#242D54",
            "k": "#151B36", "F": "#242D54", "X": "#242D54", "M": "#5B94D6",
            "m": "#CBE8FF", "Y": "#6B6DC4", "y": "#2D2E66",
        },
    },
}


# ---------------------------------------------------------------------------
# 4. 13x13 Pixel-Art Crops (Levels 1..4: Sprout -> Bud -> Ripe -> Giant!)
# ---------------------------------------------------------------------------
CROP_PALETTES = {
    "claude": {
        "g": "#2E7D32", "G": "#4CAF50", "l": "#81C784", "b": "#5D3A1A",
        "B": "#8D5524", "p": "#E8743B", "P": "#FFB300", "Y": "#FFE066", "W": "#FFFFFF",
    },
    "gpt": {
        "g": "#3B7A75", "G": "#56A89D", "l": "#8BD3C7", "p": "#B4A5E8",
        "P": "#E2E6F5", "Y": "#FFFFFF", "b": "#7C6BB8", "B": "#D8C8FF", "W": "#FFFFFF",
    },
    "gemini": {
        "g": "#3B4CA8", "G": "#6366F1", "l": "#93C5FD", "p": "#A855F7",
        "P": "#38BDF8", "Y": "#FDE047", "b": "#E84A7F", "B": "#F0ABFC", "W": "#FFFFFF",
    },
    "deepseek": {
        "g": "#2E7D32", "G": "#4CAF50", "l": "#86EFAC", "p": "#E2C275",
        "P": "#F8FAFC", "Y": "#FFFFFF", "b": "#38BDF8", "B": "#BAE6FD", "W": "#FFFFFF",
    },
}


def parse_art(lines):
    return [list(row.ljust(13, ".")[:13]) for row in lines]


def get_crop_grid(crop_id, level):
    if level == 1:
        return parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", ".............", ".....l.G.....",
            "......G......", "......g......", ".....ggg.....", ".............",
            ".............",
        ])
    if level == 2:
        art = {
            "claude": [
                ".............", ".............", ".............", ".............",
                ".....pPp.....", ".....PBP.....", ".....pGp.....", "....l.g.G....",
                ".....GgG.....", "......g......", ".....ggg.....", ".............",
                ".............",
            ],
            "gpt": [
                ".............", ".............", ".............", ".............",
                "......Y......", ".....PYP.....", "....pPBPp....", ".....GGG.....",
                "....lGgGl....", ".....ggg.....", ".............", ".............",
                ".............",
            ],
            "gemini": [
                ".............", ".............", ".............", "......P......",
                ".....pYp.....", "....PYWYP....", ".....pYp.....", "......g......",
                "....l.g.G....", ".....ggg.....", ".............", ".............",
                ".............",
            ],
            "deepseek": [
                ".............", ".............", ".............", ".....pPY.....",
                "....P.p.G....", ".....G.g.....", "....lGgG.....", "......g......",
                ".....gGg.....", "....bgggB....", ".............", ".............",
                ".............",
            ],
        }[crop_id]
        return parse_art(art)
    if level == 3:
        art = {
            "claude": [
                ".............", ".............", "....pPYPp....", "...pPbbbPp...",
                "...PYbBbYP...", "...pPbbbPp...", "....pPGPp....", "...lG.g.Gl...",
                "....GGgGG....", "......g......", ".....ggg.....", ".............",
                ".............",
            ],
            "gpt": [
                ".............", ".............", "......Y......", "....Y.Y.Y....",
                "...PYPYPYP...", "..pPPYBYPPp..", "...pPPBPPp...", "..lGGGGGGGl..",
                "...gGGGGgg...", "....ggggg....", ".............", ".............",
                ".............",
            ],
            "gemini": [
                ".............", "......W......", "......P......", ".....pPp.....",
                "...pPYWYPp...", "..PPYWbWYPP..", "...pPYWYPp...", ".....pGp.....",
                "...lG.g.Gl...", ".....ggg.....", ".............", ".............",
                ".............",
            ],
            "deepseek": [
                ".............", ".............", "...pPY.Yp....", "..PYYp.pYP...",
                "..pP.g.pPY...", ".....G..G....", "...lGgGgGl...", "....GGgGG....",
                ".....ggg.....", "...bBgggBb...", ".............", ".............",
                ".............",
            ],
        }[crop_id]
        return parse_art(art)
    art = {
        "claude": [
            ".W...pYp...W.", "...pPYPYPp...", "..pPYbbbYPp..", ".pPYbbBbbYPp.",
            ".PYPbbBbbPYP.", ".pPYbbBbbYPp.", "..pPYbbbYPp..", "...pPYGYPp...",
            "..lGG.g.GGl..", "...GGGgGGG...", "......g......", "....ggggg....",
            ".............",
        ],
        "gpt": [
            ".W....Y....W.", "...Y..Y..Y...", "..PY.PYP.YP..", ".pPYPYWYPYPp.",
            ".pPPYWBWYPPp.", "..pPPBBBPPp..", "...pPPPPPp...", ".lGGGGGGGGGl.",
            "..gGGGGGGGg..", "...ggggggg...", ".............", ".............",
            ".............",
        ],
        "gemini": [
            ".W....W....W.", "......P......", ".....pPp.....", "....pPYPp....",
            "..pPYPWPYPp..", ".PPYWbWbWYPP.", "..pPYPWPYPp..", "....pPYPp....",
            "...lGpGpGl...", "....GGgGG....", ".....ggg.....", ".............",
            ".............",
        ],
        "deepseek": [
            ".W..pPYYp..W.", "..pPYYPYPp...", ".PYYPp.pYYP..", ".PYYp.g.pYYP.",
            "..pP..G..pP..", "....lGgGl....", "..lGGgGgGGl..", "...GGGgGGG...",
            ".....ggg.....", "..bBBgggBBb..", "...bbbbbbb...", ".............",
            ".............",
        ],
    }[crop_id]
    return parse_art(art)


# ---------------------------------------------------------------------------
# 5. SVG Renderer (Dark & Light Themes)
# ---------------------------------------------------------------------------
def generate_harvest_svg(contrib_grid, total_contribs, username, out_dir, theme="dark"):
    is_dark = theme == "dark"
    if is_dark:
        panel_bg, border = "#0d1117", "#30363d"
        text_muted, text_bright = "#8b949e", "#c9d1d9"
        garden_bg = "#121814"
        garden_border = "#243026"
        row_band_a = "#161e18"
        row_band_b = "#131a15"
        paddy_band = "#111f2e"
        soil_empty = "#1c241e"
        soil_mound = "#36281d"
        soil_mound_hi = "#4a3728"
        paddy_mound = "#1b344d"
    else:
        panel_bg, border = "#ffffff", "#d0d7de"
        text_muted, text_bright = "#57606a", "#24292f"
        garden_bg = "#f4f7f1"
        garden_border = "#d5e0ce"
        row_band_a = "#eef4e8"
        row_band_b = "#e7efe0"
        paddy_band = "#e1f0fb"
        soil_empty = "#dde6d5"
        soil_mound = "#cbb89d"
        soil_mound_hi = "#dfd0b8"
        paddy_mound = "#b8d9f2"

    svg_w, svg_h = 846, 336
    rows = 7
    cols = len(contrib_grid[0])
    cell, gap = 11, 3
    step = cell + gap  # 14px
    grid_w = cols * step - gap  # 739px
    grid_x = (svg_w - grid_w) // 2  # 53px
    grid_y = 92  # generous headroom for giant swaying 3x flowers + hopping waifus!
    grid_h = rows * step - gap  # 95px

    row_owner = ["claude", "claude", "gpt", "gpt", "gemini", "gemini", "deepseek"]
    chars = ["claude", "gpt", "gemini", "deepseek"]

    # Lush Level-0 meadow plants (varied grass tufts, tiny lane-tinted wildflowers, & paddy shoots!)
    if is_dark:
        lvl0_pal = {
            "g": "#24542e", "G": "#347d42", "l": "#56ad62",
            "b": "#265a7d", "B": "#4899c9",
            "O": "#e8743b", "V": "#c4b5fd", "C": "#60a5fa", "W": "#e2f1ff",
        }
    else:
        lvl0_pal = {
            "g": "#5e9c61", "G": "#468a4c", "l": "#7ec47a",
            "b": "#589dc9", "B": "#87c4eb",
            "O": "#e8743b", "V": "#8b72d6", "C": "#4f86f7", "W": "#7aa8d6",
        }

    lvl0_variants = [
        # Variant 0: Lush grass sprout
        parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", ".............", "....l...G....",
            ".....G.G.....", ".....gGg.....", "....ggggg....", ".............",
            ".............",
        ]),
        # Variant 1: Cute clover / leafy tuft
        parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", ".............", "....G.l.G....",
            "...lGGGGGl...", ".....gGg.....", ".....ggg.....", ".............",
            ".............",
        ]),
        # Variant 2: Tiny orange-bud wildflower (Claude lane accent)
        parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", "......O......", ".....OOO.....",
            "....l.G.G....", ".....gGg.....", ".....ggg.....", ".............",
            ".............",
        ]),
        # Variant 3: Tiny lavender-bud wildflower (GPT lane accent)
        parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", "......V......", ".....VVV.....",
            "....l.G.G....", ".....gGg.....", ".....ggg.....", ".............",
            ".............",
        ]),
        # Variant 4: Tiny star-bud wildflower (Gemini lane accent)
        parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", "......C......", ".....CCC.....",
            "....l.G.G....", ".....gGg.....", ".....ggg.....", ".............",
            ".............",
        ]),
    ]
    lvl0_paddy = [
        parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", ".....G.l.....", ".....g.G.....",
            "....lGgG.....", "...bBgggBb...", ".............", ".............",
            ".............",
        ]),
        parse_art([
            ".............", ".............", ".............", ".............",
            ".............", ".............", "......W......", "....G.G.l....",
            ".....gGg.....", "...bBgggBb...", ".............", ".............",
            ".............",
        ]),
    ]

    defs_svg = []
    for cid in chars:
        cmap = PALETTES[cid]["colors"]
        for f_idx in range(4):
            defs_svg.append(f'<g id="{cid}-f{f_idx}">{grid_to_svg_rects(build_q_frame(cid, f_idx), cmap)}</g>')
    for cid in chars:
        cmap = CROP_PALETTES[cid]
        for lvl in range(1, 5):
            defs_svg.append(f'<g id="crop-{cid}-{lvl}">{grid_to_svg_rects(get_crop_grid(cid, lvl), cmap)}</g>')
    for vi, vgrid in enumerate(lvl0_variants):
        # Parse 2-char token 'f1'..'f4' cleanly via single-char remap
        defs_svg.append(f'<g id="crop-base-{vi}">{grid_to_svg_rects(vgrid, lvl0_pal)}</g>')
    for pi, pgrid in enumerate(lvl0_paddy):
        defs_svg.append(f'<g id="crop-paddy-{pi}">{grid_to_svg_rects(pgrid, lvl0_pal)}</g>')

    # Easter Egg: Sansan (Kai's grey domestic shorthair tabby cat!) chasing a cat-food can!
    sansan_pal = {
        "O": "#222421", "G": "#9B9D96", "d": "#6A6C66", "S": "#454742",
        "W": "#F5F6F2", "P": "#E5A59A", "E": "#B8C852", "e": "#1E201C",
        "C": "#D64545", "M": "#CBD5E1",
    }
    def parse_free(lines):
        w = max(len(r) for r in lines)
        return [list(r.ljust(w, ".")) for r in lines]
    sansan_f0 = parse_free([
        "...........OO...OO..", "..........OPGO.OGPO.", "..OO......OGGSGSGGO.",
        ".OGSO.....OGGGGGGGGO", ".OSGO.....OGEeGGEeGO", "..OGGO....OGWGPGGWGO",
        "...OGGO..OOOWWWWWOO.", "...OGGGOOGGGSGGSGGGO", "....OGGGGGGSGGGGSGGO",
        ".....OGGGGGGGGGGGWO.", ".....OdddGGGGGGWWWO.", ".....OGGOOdddOOGGGO.",
        ".....OWO......OOWO..", ".....OO........OO...",
    ])
    sansan_f1 = parse_free([
        "...........OO...OO..", ".OO.......OPGO.OGPO.", ".OSGO.....OGGSGSGGO.",
        "..OGSO....OGGGGGGGGO", "..OGGO....OGEeGGEeGO", "...OGGO...OGWGPGGWGO",
        "....OGGO.OOOWWWWWOO.", "....OGGOOGGGSGGSGGGO", ".....OGGGGGSGGGGSGGO",
        ".....OGGGGGGGGGGGWO.", ".....OdddGGGGGGWWWO.", "......OGGOdddOGGGO..",
        "......OWO.....OWO...", "......OO.......OO...",
    ])
    can_grid = parse_free([
        ".OOOOO.", "OMMMMMO", "OCCCCCO", "OCMWMCO", "OCCCCCO", ".OOOOO.",
    ])
    defs_svg.append(f'<g id="sansan-f0">{grid_to_svg_rects(sansan_f0, sansan_pal)}</g>')
    defs_svg.append(f'<g id="sansan-f1">{grid_to_svg_rects(sansan_f1, sansan_pal)}</g>')
    defs_svg.append(f'<g id="sansan-can">{grid_to_svg_rects(can_grid, sansan_pal)}</g>')

    # -----------------------------------------------------------------------
    # 2D Organic Random-Wandering Paths (up, down, diagonal, left, right + pauses!)
    # Each waifu gets a different prime-ish loop duration so they never sync up.
    # -----------------------------------------------------------------------
    x_min = grid_x - 8
    x_max = grid_x + grid_w - 30
    def row_to_y(r):
        return grid_y + r * step - 20

    waifu_meta = {
        "claude":   {"dur": 19.0, "seed": 101, "rows": (0, 3), "crop_label": "Sunflowers"},
        "gpt":      {"dur": 23.0, "seed": 202, "rows": (1, 4), "crop_label": "Moon-Lotus"},
        "gemini":   {"dur": 21.0, "seed": 303, "rows": (2, 5), "crop_label": "Starfruit"},
        "deepseek": {"dur": 25.0, "seed": 404, "rows": (3, 6), "crop_label": "White Rice"},
    }

    # Collect active commit cells so waifus preferentially stroll toward real crops!
    active_by_row = {r: [] for r in range(rows)}
    for r in range(rows):
        for c in range(cols):
            if contrib_grid[r][c] > 0:
                active_by_row[r].append((c, contrib_grid[r][c]))

    def build_wander_path(cid):
        meta = waifu_meta[cid]
        rng = random.Random(meta["seed"])
        r_lo, r_hi = meta["rows"]
        dur = meta["dur"]

        # Pick 16 varied 2D waypoints for extra lively, dynamic farm roaming!
        n_pts = 16
        pts = []
        # Candidate active cells in this waifu's preferred rows (plus occasional full-farm visit)
        pref_cells = []
        for rr in range(r_lo, r_hi + 1):
            for (cc, lvl) in active_by_row[rr]:
                pref_cells.append((cc, rr, lvl))
        all_cells = [(cc, rr, lvl) for rr in range(rows) for (cc, lvl) in active_by_row[rr]]

        for i in range(n_pts):
            # 55% chance to visit an active commit crop, 45% free 2D garden wander
            pool = pref_cells if (pref_cells and rng.random() < 0.78) else all_cells
            if pool and rng.random() < 0.60:
                cc, rr, _ = rng.choice(pool)
                px = max(x_min, min(x_max, grid_x + cc * step - 14))
                py = row_to_y(rr) + rng.randint(-3, 3)
                pause = True
            else:
                # Spread across the whole width so they explore the full 53-week farm
                band = (i % 4) / 4.0
                px = int(x_min + (band + rng.uniform(0.0, 0.25)) * (x_max - x_min))
                px = max(x_min, min(x_max, px))
                rr = rng.randint(0, 6) if rng.random() < 0.25 else rng.randint(r_lo, r_hi)
                py = row_to_y(rr) + rng.randint(-3, 3)
                pause = (rng.random() < 0.35)
            # Avoid duplicate consecutive points
            if pts and abs(px - pts[-1][0]) < 18 and abs(py - pts[-1][1]) < 10:
                px = max(x_min, min(x_max, px + rng.choice([-65, 65])))
                py = row_to_y(rng.randint(r_lo, r_hi))
            pts.append((px, py, pause))

        # Compute smooth timeline (distance-proportional travel + brief harvest pauses)
        segs = []
        total_units = 0.0
        pause_units = 26.0  # ~0.7-0.9s cute pause to harvest
        for i in range(n_pts):
            x1, y1, pause = pts[i]
            x2, y2, _ = pts[(i + 1) % n_pts]
            if pause:
                segs.append(("pause", x1, y1, x1, y1, pause_units))
                total_units += pause_units
            dist = max(24.0, math.hypot(x2 - x1, (y2 - y1) * 1.8))
            segs.append(("move", x1, y1, x2, y2, dist))
            total_units += dist

        # Build CSS @keyframes for 2D position & horizontal facing flip
        move_kf = []
        flip_kf = []
        # Track timed positions [(t_sec, cx_center, cy_feet)] for crop harvest sync
        timeline = []
        cur = 0.0
        last_dir = 1
        for kind, x1, y1, x2, y2, u in segs:
            pct = (cur / total_units) * 100.0
            move_kf.append(f"{pct:.2f}% {{ transform: translate({x1}px, {y1}px); }}")
            if kind == "move":
                dx = x2 - x1
                if abs(dx) > 1:
                    last_dir = 1 if dx > 0 else -1
            flip_kf.append(f"{pct:.2f}% {{ transform: scaleX({last_dir}); }}")
            # Sample intermediate points along move for accurate crop harvest timing
            t0 = (cur / total_units) * dur
            t1 = ((cur + u) / total_units) * dur
            samples = 4 if kind == "move" else 1
            for s in range(samples):
                frac = s / samples
                sx = x1 + (x2 - x1) * frac + 19.0
                sy = y1 + (y2 - y1) * frac + 32.0
                timeline.append((t0 + (t1 - t0) * frac, sx, sy))
            cur += u

        # Close loop cleanly at 100%
        x0, y0, _ = pts[0]
        move_kf.append(f"100% {{ transform: translate({x0}px, {y0}px); }}")
        flip_kf.append(f"100% {{ transform: scaleX({last_dir}); }}")
        return dur, "\n      ".join(move_kf), "\n      ".join(flip_kf), timeline

    waifu_css = []
    waifu_timelines = {}
    for cid in chars:
        dur, mkf, fkf, tl = build_wander_path(cid)
        waifu_timelines[cid] = (dur, tl)
        waifu_css.append(f"""
    .wander-{cid} {{ animation: wander-{cid} {dur:.1f}s linear infinite; }}
    @keyframes wander-{cid} {{
      {mkf}
    }}
    .flip-{cid} {{ transform-origin: 19.2px 0px; animation: flip-{cid} {dur:.1f}s steps(1) infinite; }}
    @keyframes flip-{cid} {{
      {fkf}
    }}""")

    # Cozy Stardew-style garden bed backdrop (no harsh dark wireframe boxes!)
    garden_bed_svg = [
        f'<rect x="{grid_x - 10}" y="{grid_y - 8}" width="{grid_w + 20}" height="{grid_h + 18}" rx="8" fill="{garden_bg}" stroke="{garden_border}" stroke-width="1"/>'
    ]
    for r in range(rows):
        ry = grid_y + r * step - 1
        if r == 6:
            band_fill = paddy_band
        else:
            band_fill = row_band_a if (r % 2 == 0) else row_band_b
        garden_bed_svg.append(
            f'<rect x="{grid_x - 5}" y="{ry}" width="{grid_w + 10}" height="{cell + 2}" rx="3" fill="{band_fill}"/>'
        )

    # ALL 371 cells grow into blooming signature flowers!
    # More commits on a day = FASTER growth cycle + LARGER lush bloom!
    #   Level 0: slow cozy growth (24-32s), medium bloom (1.25x-1.55x)
    #   Level 1: steady growth    (16-20s), medium-large (1.55x-1.85x)
    #   Level 2: brisk growth     (11-14s), large bloom  (1.90x-2.20x)
    #   Level 3: fast growth      (8-10s),  lush bloom   (2.25x-2.60x)
    #   Level 4: turbo growth     (5.5-7s), GIANT prize  (2.65x-3.05x)
    base_scales = {0: 1.38, 1: 1.65, 2: 2.00, 3: 2.38, 4: 2.82}
    growth_durs = {0: 28.0, 1: 18.0, 2: 12.5, 3: 8.8, 4: 6.0}
    crop_tier   = {0: 2,    1: 2,    2: 3,    3: 3,   4: 4}

    soil_svg, crops_svg = [], []
    # Painter-sort back-to-front (r = 0 .. 6) so taller front flowers overlap naturally!
    for r in range(rows):
        owner = row_owner[r]
        is_paddy = (owner == "deepseek")
        for c in range(cols):
            lvl = contrib_grid[r][c]
            cx, cy = grid_x + c * step, grid_y + r * step
            root_x = cx + cell / 2.0
            root_y = cy + cell - 1.5

            # Deterministic per-cell organic size variation & rolling wind wave phase
            hval = ((c * 73 + r * 31 + (c ^ r) * 19) * 2654435761) & 0xFFFFFFFF
            size_jitter = 0.88 + (hval % 27) * 0.01  # 0.88 .. 1.14
            dur_jitter = 0.88 + ((hval >> 8) % 25) * 0.01  # 0.88 .. 1.12
            wind_dur = 2.8 + (hval % 9) * 0.18
            wind_delay = -((c * 0.14 + r * 0.27) % wind_dur)

            # Soil mound / paddy ripple under every growing flower (richer for higher commits)
            mound_rx = 4.6 + lvl * 0.72
            mound_ry = 2.1 + lvl * 0.28
            soil_svg.append(
                f'<ellipse cx="{root_x:.1f}" cy="{root_y + 1.0:.1f}" rx="{mound_rx:.1f}" ry="{mound_ry:.1f}" '
                f'fill="{paddy_mound if is_paddy else (soil_empty if lvl == 0 else soil_mound)}" '
                f'opacity="{"0.75" if lvl == 0 else "1"}"/>'
            )
            if lvl > 0 and not is_paddy:
                soil_svg.append(
                    f'<ellipse cx="{root_x:.1f}" cy="{root_y + 0.4:.1f}" rx="{mound_rx - 1.5:.1f}" ry="{mound_ry - 0.8:.1f}" '
                    f'fill="{soil_mound_hi}" opacity="0.65"/>'
                )

            # Growth duration: more commits -> dramatically faster growth!
            gdur = round(growth_durs[lvl] * dur_jitter, 2)
            # Staggered negative delay so the whole meadow is alive at every growth stage!
            gdelay = -round(((hval >> 16) % 1000) / 1000.0 * gdur, 2)

            # For lvl 0, vary between tier 2 (bud) and tier 3 (bloom) so the meadow looks rich & varied!
            tier = crop_tier[lvl] if lvl > 0 else (3 if (hval % 5 == 0) else 2)
            sc = round(base_scales[lvl] * size_jitter, 2)
            px = root_x - 6.5 * sc
            py = root_y - 11.0 * sc

            breeze_cls = "breeze-lg" if lvl >= 2 else "breeze"
            crops_svg.append(
                f'<g transform="translate({px:.1f},{py:.1f}) scale({sc:.2f})">'
                f'<g class="{breeze_cls}" style="animation-duration:{wind_dur:.2f}s;animation-delay:{wind_delay:.2f}s">'
                f'<g class="flower-grow" style="animation-duration:{gdur:.2f}s;animation-delay:{gdelay:.2f}s">'
                f'<use href="#crop-{owner}-{tier}"/></g></g></g>'
            )

    # Ambient floating pixel sparkles / petals / fireflies drifting across the garden!
    sparkle_colors = ["#FFE066", "#E0D7FF", "#93E5FF", "#F096F5", "#86EFAC", "#FFFFFF"]
    sparkles_svg = []
    srng = random.Random(777)
    for i in range(18):
        sx = srng.randint(grid_x + 4, grid_x + grid_w - 4)
        sy = srng.randint(grid_y - 6, grid_y + grid_h - 4)
        sdur = srng.uniform(3.2, 6.0)
        sdel = -srng.uniform(0.0, sdur)
        scol = sparkle_colors[i % len(sparkle_colors)]
        sz = 2 if (i % 3 != 0) else 3
        sparkles_svg.append(
            f'<rect x="{sx}" y="{sy}" width="{sz}" height="{sz}" fill="{scol}" '
            f'class="sparkle" style="animation-duration:{sdur:.2f}s;animation-delay:{sdel:.2f}s"/>'
        )

    sprite_scale = 1.28
    half_w = (W * sprite_scale) / 2.0

    waifus_svg = []
    for cid in chars:
        pill_color = "#6D5CAE" if (cid == "gpt" and not is_dark) else PALETTES[cid]["accent"]
        label = PALETTES[cid]["name"]
        waifus_svg.append(f'''
    <g class="wander-{cid}">
      <g class="flip-{cid}">
        <g transform="scale({sprite_scale})">
          <ellipse cx="15" cy="26.5" rx="7.5" ry="1.8" fill="#000000" opacity="{0.38 if is_dark else 0.16}"/>
          <use href="#{cid}-f0" class="wf wf0"/>
          <use href="#{cid}-f1" class="wf wf1"/>
          <use href="#{cid}-f2" class="wf wf2"/>
          <use href="#{cid}-f3" class="wf wf3"/>
        </g>
      </g>
      <g transform="translate({half_w:.1f}, -3)">
        <rect x="-19" y="-8.5" width="38" height="10" rx="3" fill="{'#161b22' if is_dark else '#f6f8fa'}" stroke="{pill_color}" stroke-width="0.85" opacity="0.92"/>
        <text x="0" y="-1.5" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="6.4" font-weight="700" fill="{pill_color}">{label}</text>
      </g>
    </g>''')

    # Sansan chasing a cat-food can across the bottom of the meadow!
    sansan_y = grid_y + grid_h - 14
    sansan_x0 = grid_x + 12
    sansan_x1 = grid_x + grid_w - 48
    sansan_svg = f'''
    <g class="sansan-chase">
      <g class="sansan-flip">
        <g transform="scale(1.15)">
          <ellipse cx="11" cy="14" rx="7" ry="1.5" fill="#000000" opacity="{0.36 if is_dark else 0.16}"/>
          <use href="#sansan-f0" class="sf sf0"/>
          <use href="#sansan-f1" class="sf sf1"/>
          <g transform="translate(24, 7)" class="can-hop"><use href="#sansan-can"/></g>
        </g>
      </g>
      <g transform="translate(13, -3)">
        <rect x="-18" y="-8" width="36" height="9.5" rx="3" fill="{'#161b22' if is_dark else '#f6f8fa'}" stroke="#9B9D96" stroke-width="0.85" opacity="0.92"/>
        <text x="0" y="-1.3" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="6.2" font-weight="700" fill="{'#C4C6BF' if is_dark else '#52544E'}">Sansan</text>
      </g>
    </g>'''

    legend_x = 438
    legend_items = []
    for i, cid in enumerate(chars):
        lx = legend_x + i * 92
        accent = "#6D5CAE" if (cid == "gpt" and not is_dark) else PALETTES[cid]["accent"]
        legend_items.append(
            f'<circle cx="{lx}" cy="24" r="3" fill="{accent}"/>'
            f'<text x="{lx + 6}" y="27" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8.8" fill="{text_muted}">{waifu_meta[cid]["crop_label"]}</text>'
        )

    # -----------------------------------------------------------------------
    # Dynamic Harvest Competition Scoreboard (Pure CSS animated race bars + ticking counters!)
    # Reflects each waifu's real lane commit weight while racing neck-and-neck!
    # -----------------------------------------------------------------------
    race_dur = 24.0
    lane_score = {cid: 0 for cid in chars}
    for r in range(rows):
        ow = row_owner[r]
        for c in range(cols):
            lane_score[ow] += contrib_grid[r][c]
    # Normalize DeepSeek's 1-row paddy x2 so she competes fairly against 2-row lanes
    lane_score["deepseek"] *= 2
    max_ls = max(1, max(lane_score.values()))

    # 8-step exciting harvest race trajectories (fraction of bar width 0.08..0.98)
    # Lead swaps back & forth dynamically as each waifu harvests flower clusters!
    race_curves = {
        "claude":   [0.08, 0.24, 0.36, 0.58, 0.66, 0.80, 0.92, 0.96],
        "gpt":      [0.06, 0.18, 0.42, 0.50, 0.72, 0.78, 0.86, 0.91],
        "gemini":   [0.10, 0.28, 0.34, 0.62, 0.68, 0.86, 0.90, 0.98],
        "deepseek": [0.05, 0.20, 0.38, 0.48, 0.64, 0.82, 0.95, 0.93],
    }

    race_panel_y = grid_y + grid_h + 20
    race_panel_h = 88
    bar_x = grid_x + 76
    bar_w = grid_w - 134  # ~605px wide race track!
    bar_h = 9
    bar_gap = 15

    track_bg = "#161b22" if is_dark else "#eaeef2"
    track_stroke = "#262c36" if is_dark else "#d0d7de"
    race_bg = "#0f141a" if is_dark else "#f8fafc"

    race_css = []
    race_rows_svg = []
    for idx, cid in enumerate(chars):
        ry = race_panel_y + 24 + idx * bar_gap
        accent = "#7B61FF" if (cid == "gpt" and not is_dark) else PALETTES[cid]["accent"]
        name = PALETTES[cid]["name"]
        # Scale final target slightly by real lane commit activity (min 40..99 harvested per round)
        bonus = 0.82 + 0.18 * (lane_score[cid] / max_ls)
        pts = [min(0.99, round(v * bonus, 3)) for v in race_curves[cid]]

        # Build smooth CSS scaleX keyframes (with dramatic brief hold at 90-96% before next round!)
        kf_lines = []
        n_steps = len(pts)
        for si, frac in enumerate(pts):
            pct = (si / n_steps) * 88.0
            kf_lines.append(f"{pct:.1f}% {{ transform: scaleX({frac:.3f}); }}")
        kf_lines.append(f"95.0% {{ transform: scaleX({pts[-1]:.3f}); }}")
        kf_lines.append(f"100% {{ transform: scaleX({pts[0]:.3f}); }}")
        race_css.append(f"""
    .rbar-{cid} {{
      transform-origin: {bar_x}px 0px;
      animation: race-{cid} {race_dur:.1f}s ease-in-out infinite;
    }}
    @keyframes race-{cid} {{
      {chr(10).join("      " + l for l in kf_lines)}
    }}""")

        # Ticking live harvest counter (8 stepped numbers synced to bar progress!)
        count_texts = []
        for si, frac in enumerate(pts):
            val = max(1, int(round(frac * 96)))
            count_texts.append(
                f'<text x="{bar_x + bar_w + 46}" y="{ry + 8}" text-anchor="end" '
                f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9" font-weight="700" '
                f'fill="{accent}" class="rc rc{si}">{val}</text>'
            )

        race_rows_svg.append(f'''
    <circle cx="{grid_x + 12}" cy="{ry + 4.5}" r="3" fill="{accent}"/>
    <text x="{grid_x + 20}" y="{ry + 8}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9" font-weight="600" fill="{text_bright}">{name}</text>
    <rect x="{bar_x}" y="{ry}" width="{bar_w}" height="{bar_h}" rx="3" fill="{track_bg}" stroke="{track_stroke}" stroke-width="0.6"/>
    <rect x="{bar_x}" y="{ry}" width="{bar_w}" height="{bar_h}" rx="3" fill="{accent}" class="rbar-{cid}" opacity="0.92"/>
    {"".join(count_texts)}''')

    # CSS for 8-step ticking harvest counters
    rc_css = [f".rc {{ opacity: 0; animation: tickStep {race_dur:.1f}s steps(1) infinite; }}"]
    for si in range(8):
        start_t = -(si / 8.0) * race_dur
        # Each slot is visible for 1/8 of the cycle (using negative delay offset)
        rc_css.append(f".rc{si} {{ animation-delay: {((si / 8.0) * race_dur - race_dur):.2f}s; }}")
    # Note: we actually want rc0 visible at 0..12.5%, rc1 at 12.5..25%, etc., so use positive/negative offset:
    rc_css = [f".rc {{ opacity: 0; animation: tickStep {race_dur:.1f}s steps(1) infinite; }}"]
    for si in range(8):
        # At t=0: slot si needs phase = -si/8 of cycle -> wait: if @keyframes shows 0%..12.5%,
        # then delay = +(si/8)*dur starts slot si at t = (si/8)*dur! To have it work cleanly on loop:
        # Use negative delay for slot 0 (0s), and delay = (si/8)*dur - dur? Wait:
        # With negative delay D = -(1 - si/8)*dur, at t=0 it is at phase (1 - si/8) -> hits 0% at t = (si/8)*dur!
        d_sec = 0.0 if si == 0 else -((1.0 - si / 8.0) * race_dur)
        rc_css.append(f".rc{si} {{ animation-delay: {d_sec:.2f}s; }}")
    rc_css.append("@keyframes tickStep { 0%, 12.49% { opacity: 1; } 12.5%, 100% { opacity: 0; } }")

    foot_y = race_panel_y + race_panel_h + 22
    scale_x = grid_x + grid_w - 208
    key_scales = {1: 0.95, 2: 1.15, 3: 1.38, 4: 1.65}
    growth_key_parts = []
    kx = scale_x + 48
    for lvl in range(1, 5):
        ksc = key_scales[lvl]
        growth_key_parts.append(
            f'<ellipse cx="{kx + 6:.1f}" cy="{foot_y - 1:.1f}" rx="6" ry="2.2" fill="{soil_mound}"/>'
            f'<g transform="translate({kx + 6 - 6.5 * ksc:.1f},{foot_y - 1 - 11.0 * ksc:.1f}) scale({ksc:.2f})"><use href="#crop-claude-{lvl}"/></g>'
        )
        kx += 26
    growth_key = "".join(growth_key_parts)
    footer_left = (
        f"{username} · {total_contribs:,} commits harvested"
        if total_contribs is not None
        else f"{username} · Q-style harvest farm"
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}" shape-rendering="crispEdges">
  <defs>{"".join(defs_svg)}</defs>
  <style>
    .wf {{ opacity: 0; animation: walkFrame 0.42s steps(1) infinite; }}
    .wf0 {{ animation-delay: 0s; }}
    .wf1 {{ animation-delay: -0.315s; }}
    .wf2 {{ animation-delay: -0.21s; }}
    .wf3 {{ animation-delay: -0.105s; }}
    @keyframes walkFrame {{ 0%, 24.99% {{ opacity: 1; }} 25%, 100% {{ opacity: 0; }} }}
    {"".join(waifu_css)}
    {"".join(race_css)}
    {" ".join(rc_css)}
    .live-dot {{ animation: livePulse 1.4s ease-in-out infinite; }}
    @keyframes livePulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
    .sf {{ opacity: 0; animation: catTrot 0.34s steps(1) infinite; }}
    .sf0 {{ animation-delay: 0s; }}
    .sf1 {{ animation-delay: -0.17s; }}
    @keyframes catTrot {{ 0%, 49.99% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    .sansan-chase {{ animation: sansanRun 17s linear infinite; }}
    @keyframes sansanRun {{
      0%   {{ transform: translate({sansan_x0}px, {sansan_y}px); }}
      48%  {{ transform: translate({sansan_x1}px, {sansan_y - 18}px); }}
      50%  {{ transform: translate({sansan_x1}px, {sansan_y - 18}px); }}
      98%  {{ transform: translate({sansan_x0}px, {sansan_y}px); }}
      100% {{ transform: translate({sansan_x0}px, {sansan_y}px); }}
    }}
    .sansan-flip {{ transform-origin: 14px 0px; animation: sansanDir 17s steps(1) infinite; }}
    @keyframes sansanDir {{ 0%, 49.99% {{ transform: scaleX(1); }} 50%, 99.99% {{ transform: scaleX(-1); }} 100% {{ transform: scaleX(1); }} }}
    .can-hop {{ animation: canBounce 0.6s ease-in-out infinite; }}
    @keyframes canBounce {{ 0%, 100% {{ transform: translate(24px, 7px); }} 50% {{ transform: translate(26px, 4px); }} }}
    .breeze {{
      transform-origin: 6.5px 11px;
      animation-name: windSway;
      animation-timing-function: ease-in-out;
      animation-iteration-count: infinite;
    }}
    .breeze-lg {{
      transform-origin: 6.5px 11px;
      animation-name: windSwayLg;
      animation-timing-function: ease-in-out;
      animation-iteration-count: infinite;
    }}
    @keyframes windSway {{
      0%, 100% {{ transform: rotate(-4deg) scaleY(1); }}
      50% {{ transform: rotate(5deg) scaleY(1.05); }}
    }}
    @keyframes windSwayLg {{
      0%, 100% {{ transform: rotate(-5deg) scale(1, 1); }}
      50% {{ transform: rotate(5deg) scale(1.03, 1.05); }}
    }}
    .flower-grow {{
      transform-origin: 6.5px 11px;
      animation-name: growBloom;
      animation-timing-function: ease-in-out;
      animation-iteration-count: infinite;
    }}
    @keyframes growBloom {{
      0%   {{ transform: scale(0.24); opacity: 0.72; }}
      30%  {{ transform: scale(0.56); opacity: 0.90; }}
      65%  {{ transform: scale(0.98); opacity: 1; }}
      84%  {{ transform: scale(1.06); opacity: 1; }}
      90%  {{ transform: scale(1.24); opacity: 1; }}
      95%  {{ transform: scale(0.18); opacity: 0.20; }}
      100% {{ transform: scale(0.24); opacity: 0.72; }}
    }}
    .sparkle {{
      animation-name: floatSparkle;
      animation-timing-function: ease-in-out;
      animation-iteration-count: infinite;
    }}
    @keyframes floatSparkle {{
      0% {{ transform: translate(0px, 6px); opacity: 0; }}
      25% {{ opacity: 0.9; }}
      50% {{ transform: translate(4px, -6px); opacity: 0.35; }}
      75% {{ opacity: 0.95; }}
      100% {{ transform: translate(-2px, -18px); opacity: 0; }}
    }}
  </style>
  <rect x="0.5" y="0.5" width="{svg_w - 1}" height="{svg_h - 1}" rx="10" fill="{panel_bg}" stroke="{border}" stroke-width="1"/>
  <text x="{grid_x}" y="27" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="600" fill="{text_bright}">&gt;_ commit_harvest.exe</text>
  <text x="{grid_x + 150}" y="27" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" fill="{text_muted}">// more commits = faster &amp; bigger!</text>
  {"".join(legend_items)}
  <line x1="{grid_x}" y1="38" x2="{grid_x + grid_w}" y2="38" stroke="{border}" stroke-width="1" opacity="0.6"/>
  <g>{"".join(garden_bed_svg)}</g>
  <g>{"".join(soil_svg)}</g>
  <g>{"".join(crops_svg)}</g>
  <g>{"".join(waifus_svg)}{sansan_svg}</g>
  <g>{"".join(sparkles_svg)}</g>

  <!-- Live Harvest Competition Scoreboard -->
  <g>
    <rect x="{grid_x - 10}" y="{race_panel_y}" width="{grid_w + 20}" height="{race_panel_h}" rx="8" fill="{race_bg}" stroke="{border}" stroke-width="0.9"/>
    <circle cx="{grid_x + 4}" cy="{race_panel_y + 13}" r="3" fill="#39d353" class="live-dot"/>
    <text x="{grid_x + 12}" y="{race_panel_y + 16}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.2" font-weight="700" fill="{text_bright}">HARVEST COMPETITION</text>
    <text x="{bar_x + bar_w + 46}" y="{race_panel_y + 16}" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8.5" fill="{text_muted}">CROPS HARVESTED</text>
    {"".join(race_rows_svg)}
  </g>

  <text x="{grid_x}" y="{foot_y}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" fill="{text_muted}">{footer_left}</text>
  <text x="{scale_x}" y="{foot_y}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.2" fill="{text_muted}">Sprout</text>
  {growth_key}
  <text x="{kx + 4}" y="{foot_y}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.2" fill="{text_muted}">Giant</text>
</svg>
'''
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"waifu-harvest-{theme}.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Generate animated Pixel Waifu Commit Harvest SVGs.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "AI-yank"))
    parser.add_argument("--out-dir", default="assets")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        try:
            contrib_grid, total = fetch_github_contributions(args.username, token)
            print(f"Fetched live contributions for {args.username}: {total} total ({len(contrib_grid[0])} weeks)")
        except (urllib.error.URLError, RuntimeError, KeyError) as exc:
            print(f"Warning: GraphQL fetch failed ({exc}); falling back to demo grid.")
            contrib_grid, total = fallback_contributions()
    else:
        print("No GITHUB_TOKEN set; using deterministic demo grid (set GITHUB_TOKEN for live data).")
        contrib_grid, total = fallback_contributions()

    for theme in ("dark", "light"):
        path = generate_harvest_svg(contrib_grid, total, args.username, args.out_dir, theme)
        print(f"Wrote {path} ({os.path.getsize(path):,} bytes)")


if __name__ == "__main__":
    main()
