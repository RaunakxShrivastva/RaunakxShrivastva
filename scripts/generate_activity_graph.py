#!/usr/bin/env python3
"""Generate an animated, vibrant-orange GitHub contribution activity SVG."""

import math
import os
import re
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USER", "RaunakxShrivastva")
DAYS_TO_SHOW = 30
OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "activity-graph.svg")


def fetch_contributions(username: str) -> list[tuple[str, int]]:
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "replace")
    dates = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"', html)
    tips = dict(re.findall(r'for="([^"]+)"[^>]*>(\d+|No) contribution', html))
    days = sorted((d, 0 if tips.get(i, "0") == "No" else int(tips.get(i, "0"))) for d, i in dates)
    if not days:
        raise RuntimeError("Could not parse contributions from GitHub")
    return days


def compute_streak(days: list[tuple[str, int]]) -> int:
    streak = 0
    for i, (_, count) in enumerate(reversed(days)):
        if count > 0:
            streak += 1
        elif i == 0:
            continue
        else:
            break
    return streak


def catmull_rom_path(pts: list[tuple[float, float]]) -> str:
    if len(pts) < 2:
        return ""
    d = [f"M {pts[0][0]:.2f},{pts[0][1]:.2f}"]
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d.append(f"C {c1x:.2f},{c1y:.2f} {c2x:.2f},{c2y:.2f} {p2[0]:.2f},{p2[1]:.2f}")
    return " ".join(d)


def build_svg(all_days: list[tuple[str, int]]) -> str:
    recent = all_days[-DAYS_TO_SHOW:]
    total_30d = sum(c for _, c in recent)
    peak_date, peak_val = max(recent, key=lambda x: x[1])
    today_val = recent[-1][1]
    streak = compute_streak(all_days)
    max_val = max(peak_val, 4)

    W, H = 900, 300
    pad_l, pad_r, pad_t, pad_b = 56, 36, 92, 52
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    pts = []
    for idx, (_, val) in enumerate(recent):
        x = pad_l + (idx / (len(recent) - 1)) * plot_w
        y = pad_t + plot_h - (val / max_val) * (plot_h - 8)
        pts.append((x, y))

    line_d = catmull_rom_path(pts)
    area_d = f"{line_d} L {pts[-1][0]:.2f},{pad_t + plot_h:.2f} L {pts[0][0]:.2f},{pad_t + plot_h:.2f} Z"

    # Horizontal gridlines + Y labels
    grid_lines = []
    for step in range(5):
        frac = step / 4.0
        gy = pad_t + plot_h - frac * (plot_h - 8)
        gval = round(frac * max_val)
        grid_lines.append(
            f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{W - pad_r}" y2="{gy:.1f}" '
            f'stroke="#ff7b00" stroke-opacity="0.12" stroke-dasharray="4 6"/>'
            f'<text x="{pad_l - 10}" y="{gy + 4:.1f}" text-anchor="end" '
            f'fill="#8b949e" font-size="11" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">{gval}</text>'
        )

    # X-axis date ticks (every 5 days + last)
    x_ticks = []
    for idx, (date_str, _) in enumerate(recent):
        if idx % 5 == 0 or idx == len(recent) - 1:
            tx = pts[idx][0]
            label = datetime.strptime(date_str, "%Y-%m-%d").strftime("%b %d")
            x_ticks.append(
                f'<text x="{tx:.1f}" y="{H - 20}" text-anchor="middle" '
                f'fill="#8b949e" font-size="11" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">{label}</text>'
            )

    # Glowing nodes (pulsing on active days, extra halo on peak & today)
    nodes = []
    for idx, (date_str, val) in enumerate(recent):
        px, py = pts[idx]
        if val == 0:
            nodes.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.2" fill="#ff7b00" opacity="0.35"/>')
            continue
        is_special = (idx == len(recent) - 1) or (val == peak_val)
        r_base = 4.5 if is_special else 3.2
        r_hi = 7.0 if is_special else 4.6
        delay = f"{(idx * 0.08):.2f}s"
        if is_special:
            nodes.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="#ff6b00" opacity="0.28">'
                f'<animate attributeName="r" values="6;14;6" dur="2.2s" begin="{delay}" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.45;0.05;0.45" dur="2.2s" begin="{delay}" repeatCount="indefinite"/>'
                f'</circle>'
            )
        nodes.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r_base}" fill="#ffd166" stroke="#ff5500" stroke-width="2">'
            f'<title>{date_str}: {val} contributions</title>'
            f'<animate attributeName="r" values="{r_base};{r_hi};{r_base}" dur="2.6s" begin="{delay}" repeatCount="indefinite"/>'
            f'</circle>'
        )

    # Floating ember particles along the bottom/area
    embers = []
    for i in range(10):
        ex = pad_l + (i + 0.5) * (plot_w / 10.0)
        ey_start = pad_t + plot_h - 6
        ey_end = pad_t + 18 + (i % 3) * 18
        dur = f"{3.2 + (i % 4) * 0.7:.1f}s"
        beg = f"{(i * 0.45):.2f}s"
        embers.append(
            f'<circle cx="{ex:.1f}" cy="{ey_start:.1f}" r="1.8" fill="#ffb703" opacity="0">'
            f'<animate attributeName="cy" values="{ey_start:.1f};{ey_end:.1f}" dur="{dur}" begin="{beg}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0.85;0" dur="{dur}" begin="{beg}" repeatCount="indefinite"/>'
            f'</circle>'
        )

    peak_label = datetime.strptime(peak_date, "%Y-%m-%d").strftime("%b %d")
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{USERNAME} vibrant orange contribution activity graph">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#141520"/>
      <stop offset="55%" stop-color="#1a1b27"/>
      <stop offset="100%" stop-color="#221712"/>
    </linearGradient>
    <linearGradient id="strokeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ff4d00">
        <animate attributeName="stop-color" values="#ff4d00;#ff9e00;#ff4d00" dur="4s" repeatCount="indefinite"/>
      </stop>
      <stop offset="50%" stop-color="#ff9500">
        <animate attributeName="stop-color" values="#ff9500;#ffd166;#ff9500" dur="4s" repeatCount="indefinite"/>
      </stop>
      <stop offset="100%" stop-color="#ffd166">
        <animate attributeName="stop-color" values="#ffd166;#ff5500;#ffd166" dur="4s" repeatCount="indefinite"/>
      </stop>
    </linearGradient>
    <linearGradient id="areaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ff6b00" stop-opacity="0.48"/>
      <stop offset="65%" stop-color="#ff4500" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#ff4500" stop-opacity="0.0"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ff8800" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ffb703" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#ff8800" stop-opacity="0"/>
    </linearGradient>
    <filter id="neonGlow" x="-15%" y="-30%" width="130%" height="160%">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="plotClip">
      <rect x="{pad_l}" y="{pad_t - 10}" width="{plot_w}" height="{plot_h + 12}" rx="4"/>
    </clipPath>
  </defs>

  <!-- Card Shell -->
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#bgGrad)" stroke="#ff7b00" stroke-opacity="0.28" stroke-width="1.5"/>

  <!-- Header -->
  <circle cx="34" cy="36" r="5" fill="#ff6b00">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.6s" repeatCount="indefinite"/>
  </circle>
  <text x="48" y="41" fill="#ffffff" font-size="16" font-weight="700" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">
    Contribution Pulse · Last 30 Days
  </text>
  <text x="48" y="59" fill="#9aa5b1" font-size="11.5" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">
    @{USERNAME} · updated {updated}
  </text>

  <!-- Stat Pills -->
  <g font-family="ui-monospace,SFMono-Regular,Menlo,monospace">
    <rect x="468" y="22" width="96" height="42" rx="9" fill="#ff6b00" fill-opacity="0.12" stroke="#ff7b00" stroke-opacity="0.3"/>
    <text x="516" y="39" text-anchor="middle" fill="#ffb703" font-size="14" font-weight="700">{total_30d}</text>
    <text x="516" y="55" text-anchor="middle" fill="#c9d1d9" font-size="9.5">30D COMMITS</text>

    <rect x="574" y="22" width="102" height="42" rx="9" fill="#ff6b00" fill-opacity="0.12" stroke="#ff7b00" stroke-opacity="0.3"/>
    <text x="625" y="39" text-anchor="middle" fill="#ffd166" font-size="14" font-weight="700">{peak_val} ({peak_label})</text>
    <text x="625" y="55" text-anchor="middle" fill="#c9d1d9" font-size="9.5">PEAK DAY</text>

    <rect x="686" y="22" width="88" height="42" rx="9" fill="#ff6b00" fill-opacity="0.12" stroke="#ff7b00" stroke-opacity="0.3"/>
    <text x="730" y="39" text-anchor="middle" fill="#ff9500" font-size="14" font-weight="700">{streak}d</text>
    <text x="730" y="55" text-anchor="middle" fill="#c9d1d9" font-size="9.5">STREAK</text>

    <rect x="784" y="22" width="84" height="42" rx="9" fill="#ff5500" fill-opacity="0.22" stroke="#ff9500" stroke-opacity="0.55"/>
    <text x="826" y="39" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="700">{today_val}</text>
    <text x="826" y="55" text-anchor="middle" fill="#ffd166" font-size="9.5">TODAY</text>
  </g>

  <!-- Grid -->
  {"".join(grid_lines)}
  {"".join(x_ticks)}

  <!-- Area & Embers -->
  <path d="{area_d}" fill="url(#areaGrad)"/>
  <g clip-path="url(#plotClip)">
    {"".join(embers)}
    <rect x="{pad_l - 80}" y="{pad_t - 10}" width="80" height="{plot_h + 12}" fill="url(#scanGrad)">
      <animate attributeName="x" from="{pad_l - 80}" to="{W - pad_r}" dur="4.2s" repeatCount="indefinite"/>
    </rect>
  </g>

  <!-- Glowing Animated Curve -->
  <path d="{line_d}" fill="none" stroke="url(#strokeGrad)" stroke-width="3.2" stroke-linecap="round" filter="url(#neonGlow)" stroke-dasharray="2200" stroke-dashoffset="2200">
    <animate attributeName="stroke-dashoffset" from="2200" to="0" dur="1.8s" fill="freeze"/>
  </path>

  <!-- Nodes -->
  {"".join(nodes)}
</svg>
'''


def main() -> None:
    days = fetch_contributions(USERNAME)
    svg = build_svg(days)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
