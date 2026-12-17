#!/usr/bin/env python3
"""Generate cohesive dark-glass & vibrant-orange SVG cards for RaunakxShrivastva's GitHub profile."""

import json
import math
import os
import re
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USER", "RaunakxShrivastva")
DAYS_TO_SHOW = 30
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "assets")


def gh_json(url: str):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    return json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))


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


def compute_streaks(days: list[tuple[str, int]]):
    # Current streak
    curr_len = 0
    curr_end = None
    curr_start = None
    for i, (d, c) in enumerate(reversed(days)):
        if c > 0:
            if curr_end is None:
                curr_end = d
            curr_start = d
            curr_len += 1
        elif i == 0:
            continue
        else:
            break

    # Longest streak
    best_len, best_start, best_end = 0, None, None
    run_len, run_start = 0, None
    for d, c in days:
        if c > 0:
            if run_len == 0:
                run_start = d
            run_len += 1
            if run_len >= best_len:
                best_len = run_len
                best_start = run_start
                best_end = d
        else:
            run_len = 0
            run_start = None

    return curr_len, curr_start, curr_end, best_len, best_start, best_end


def fetch_repo_stats(username: str):
    repos = gh_json(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner")
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    lang_totals: dict[str, int] = {}
    for r in repos:
        if r.get("fork"):
            continue
        try:
            langs = gh_json(r["languages_url"])
            for k, v in langs.items():
                lang_totals[k] = lang_totals.get(k, 0) + v
        except Exception:
            pass
    return stars, len(repos), lang_totals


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


def build_tech_stack_svg() -> str:
    cards = [
        (0, 0, "#7c6bff", "#1d1b38", "Python & Data Science", [
            ("Python", "#3776ab"), ("NumPy", "#4dabcf"), ("Pandas", "#8b5cf6"), ("Matplotlib", "#e67e22")
        ]),
        (456, 0, "#ff8c00", "#291c12", "Web & Frameworks", [
            ("HTML5", "#e34f26"), ("CSS3", "#264de4"), ("JavaScript", "#f7df1e"), ("Django", "#0c4b33")
        ]),
        (0, 118, "#e05260", "#29161b", "Core Languages", [
            ("C Language", "#555555"), ("Java", "#ed8b00"), ("Rust", "#dea584")
        ]),
        (456, 118, "#38bdf8", "#122230", "Environment & Tools", [
            ("Linux", "#fcc624"), ("PowerShell", "#5391fe"), ("Docker", "#2496ed"), ("Git", "#f05032"),
            ("GitHub", "#c9d1d9"), ("VS Code", "#007acc"), ("Slint", "#2383e2")
        ]),
    ]

    blocks = []
    for idx, (cx, cy, accent, tint, title, pills) in enumerate(cards):
        gid = f"cardGrad{idx}"
        blocks.append(
            f'<defs><linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="100%">'
            f'<stop offset="0%" stop-color="{tint}"/>'
            f'<stop offset="100%" stop-color="#13161f"/>'
            f'</linearGradient></defs>'
            f'<rect x="{cx + 1}" y="{cy + 1}" width="442" height="104" rx="14" fill="url(#{gid})" stroke="{accent}" stroke-opacity="0.38" stroke-width="1.3"/>'
            f'<circle cx="{cx + 22}" cy="{cy + 26}" r="4.5" fill="{accent}"/>'
            f'<text x="{cx + 35}" y="{cy + 31}" fill="#f0f6fc" font-size="14.5" font-weight="700" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">{title}</text>'
        )
        px, py = cx + 18, cy + 48
        for name, dot_col in pills:
            pw = max(62, len(name) * 7.6 + 28)
            if px + pw > cx + 428:
                px = cx + 18
                py += 26
            blocks.append(
                f'<rect x="{px:.0f}" y="{py}" width="{pw:.0f}" height="22" rx="6" fill="#0d1117" fill-opacity="0.72" stroke="#ffffff" stroke-opacity="0.1"/>'
                f'<circle cx="{px + 12:.0f}" cy="{py + 11}" r="3.5" fill="{dot_col}"/>'
                f'<text x="{px + 21:.0f}" y="{py + 15}" fill="#e6edf3" font-size="11.5" font-weight="500" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">{name}</text>'
            )
            px += pw + 7

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="224" viewBox="0 0 900 224" role="img" aria-label="Languages and Tools">
  {"".join(blocks)}
</svg>
'''


def build_stats_overview_svg(stars: int, total_commits: int, repo_count: int, lang_totals: dict[str, int]) -> str:
    # Left card: GitHub Stats, Right card: Most Used Languages
    lang_colors = {
        "QML": "#41cd52", "TypeScript": "#3178c6", "JavaScript": "#f1e05a",
        "CSS": "#663399", "Rust": "#dea584", "Slint": "#2383e2",
        "Python": "#3572a5", "HTML": "#e34c26", "Shell": "#89e051",
        "C": "#555555", "C++": "#f34b7d", "Lua": "#000080",
    }
    top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:8]
    total_bytes = sum(v for _, v in top_langs) or 1

    # Segmented bar + legend + donut
    bar_x, bar_y, bar_w = 480, 62, 396
    cur_x = bar_x
    bar_segs = []
    donut_segs = []
    donut_cx, donut_cy, donut_r = 824, 134, 34
    circumference = 2 * math.pi * donut_r
    acc_len = 0.0

    legend_items = []
    for i, (lang, b) in enumerate(top_langs):
        pct = (b / total_bytes) * 100.0
        col = lang_colors.get(lang, "#ff9500")
        seg_w = max(2.0, (b / total_bytes) * bar_w)
        bar_segs.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="8" fill="{col}"/>')
        cur_x += seg_w

        dash = (b / total_bytes) * circumference
        donut_segs.append(
            f'<circle cx="{donut_cx}" cy="{donut_cy}" r="{donut_r}" fill="none" stroke="{col}" stroke-width="11" '
            f'stroke-dasharray="{dash:.2f} {circumference:.2f}" stroke-dashoffset="{-acc_len:.2f}" '
            f'transform="rotate(-90 {donut_cx} {donut_cy})"/>'
        )
        acc_len += dash

        col_idx = 0 if i < 4 else 1
        row_idx = i if i < 4 else i - 4
        lx = 482 + col_idx * 150
        ly = 98 + row_idx * 24
        legend_items.append(
            f'<circle cx="{lx}" cy="{ly - 4}" r="4.5" fill="{col}"/>'
            f'<text x="{lx + 11}" y="{ly}" fill="#e6edf3" font-size="11.5" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">{lang}: <tspan fill="#9aa5b1">{pct:.1f}%</tspan></text>'
        )

    grade = "A+" if total_commits >= 600 else ("A" if total_commits >= 300 else "B+")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="204" viewBox="0 0 900 204" role="img" aria-label="GitHub Stats and Languages">
  <defs>
    <linearGradient id="panelBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#141822"/>
      <stop offset="100%" stop-color="#10131b"/>
    </linearGradient>
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#006d32"/>
      <stop offset="100%" stop-color="#39d353"/>
    </linearGradient>
    <clipPath id="barClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="8" rx="4"/></clipPath>
  </defs>

  <!-- Left Card: Stats -->
  <rect x="1" y="1" width="442" height="202" rx="14" fill="url(#panelBg)" stroke="#ffffff" stroke-opacity="0.1" stroke-width="1.2"/>
  <text x="24" y="34" fill="#f0f6fc" font-size="15" font-weight="700" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">Raunak Shrivastva's GitHub Stats</text>

  <g font-size="12.5" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">
    <text x="26" y="72" fill="#9aa5b1">⭐  Total Stars Earned:</text><text x="248" y="72" fill="#ffffff" font-weight="700">{stars}</text>
    <text x="26" y="100" fill="#9aa5b1">🔥  Total Contributions (1y):</text><text x="248" y="100" fill="#ffffff" font-weight="700">{total_commits}</text>
    <text x="26" y="128" fill="#9aa5b1">📦  Public Repositories:</text><text x="248" y="128" fill="#ffffff" font-weight="700">{repo_count}</text>
    <text x="26" y="156" fill="#9aa5b1">⚡  Status:</text><text x="248" y="156" fill="#39d353" font-weight="700">Active Builder</text>
  </g>

  <!-- Animated Grade Ring -->
  <circle cx="370" cy="116" r="36" fill="none" stroke="#26a641" stroke-opacity="0.22" stroke-width="7"/>
  <circle cx="370" cy="116" r="36" fill="none" stroke="url(#ringGrad)" stroke-width="7" stroke-linecap="round"
          stroke-dasharray="190 230" transform="rotate(-90 370 116)">
    <animateTransform attributeName="transform" type="rotate" from="-90 370 116" to="270 370 116" dur="8s" repeatCount="indefinite"/>
  </circle>
  <text x="370" y="124" text-anchor="middle" fill="#7ee787" font-size="22" font-weight="800" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">{grade}</text>

  <!-- Right Card: Languages -->
  <rect x="457" y="1" width="442" height="202" rx="14" fill="url(#panelBg)" stroke="#ffffff" stroke-opacity="0.1" stroke-width="1.2"/>
  <text x="480" y="34" fill="#f0f6fc" font-size="15" font-weight="700" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">Most Used Languages</text>
  <g clip-path="url(#barClip)">{"".join(bar_segs)}</g>
  {"".join(legend_items)}
  {"".join(donut_segs)}
</svg>
'''


def build_streak_svg(total_contribs: int, first_date: str, curr_len: int, curr_start: str, curr_end: str, best_len: int, best_start: str, best_end: str) -> str:
    fmt = lambda d: datetime.strptime(d, "%Y-%m-%d").strftime("%b %d") if d else "-"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="118" viewBox="0 0 900 118" role="img" aria-label="Contribution Streak">
  <defs>
    <linearGradient id="streakBg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#141822"/>
      <stop offset="50%" stop-color="#1a1824"/>
      <stop offset="100%" stop-color="#0f2018"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="898" height="116" rx="14" fill="url(#streakBg)" stroke="#26a641" stroke-opacity="0.35" stroke-width="1.2"/>
  <text x="24" y="28" fill="#f0f6fc" font-size="14" font-weight="700" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">Contribution Streak</text>

  <line x1="300" y1="42" x2="300" y2="98" stroke="#ffffff" stroke-opacity="0.1"/>
  <line x1="600" y1="42" x2="600" y2="98" stroke="#ffffff" stroke-opacity="0.1"/>

  <g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">
    <text x="72" y="64" fill="#ffffff" font-size="20" font-weight="800">{total_contribs}</text>
    <text x="72" y="83" fill="#c9d1d9" font-size="11.5">Total Contributions</text>
    <text x="72" y="99" fill="#8b949e" font-size="10.5">{fmt(first_date)} – Present</text>
    <text x="34" y="78" font-size="24">📈</text>

    <text x="374" y="64" fill="#39d353" font-size="20" font-weight="800">{curr_len} Days</text>
    <text x="374" y="83" fill="#c9d1d9" font-size="11.5">Current Streak</text>
    <text x="374" y="99" fill="#8b949e" font-size="10.5">{fmt(curr_start)} – {fmt(curr_end)}</text>
    <text x="336" y="78" font-size="24">🔥</text>

    <text x="674" y="64" fill="#7ee787" font-size="20" font-weight="800">{best_len} Days</text>
    <text x="674" y="83" fill="#c9d1d9" font-size="11.5">Longest Streak</text>
    <text x="674" y="99" fill="#8b949e" font-size="10.5">{fmt(best_start)} – {fmt(best_end)}</text>
    <text x="636" y="78" font-size="24">🏆</text>
  </g>
</svg>
'''


def build_activity_svg(all_days: list[tuple[str, int]], streak: int) -> str:
    recent = all_days[-DAYS_TO_SHOW:]
    total_30d = sum(c for _, c in recent)
    peak_date, peak_val = max(recent, key=lambda x: x[1])
    today_val = recent[-1][1]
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

    grid_lines = []
    for step in range(5):
        frac = step / 4.0
        gy = pad_t + plot_h - frac * (plot_h - 8)
        gval = round(frac * max_val)
        grid_lines.append(
            f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{W - pad_r}" y2="{gy:.1f}" '
            f'stroke="#26a641" stroke-opacity="0.14" stroke-dasharray="4 6"/>'
            f'<text x="{pad_l - 10}" y="{gy + 4:.1f}" text-anchor="end" '
            f'fill="#8b949e" font-size="11" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">{gval}</text>'
        )

    x_ticks = []
    for idx, (date_str, _) in enumerate(recent):
        if idx % 5 == 0 or idx == len(recent) - 1:
            tx = pts[idx][0]
            label = datetime.strptime(date_str, "%Y-%m-%d").strftime("%b %d")
            x_ticks.append(
                f'<text x="{tx:.1f}" y="{H - 20}" text-anchor="middle" '
                f'fill="#8b949e" font-size="11" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">{label}</text>'
            )

    nodes = []
    for idx, (date_str, val) in enumerate(recent):
        px, py = pts[idx]
        if val == 0:
            nodes.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.2" fill="#006d32" opacity="0.45"/>')
            continue
        is_special = (idx == len(recent) - 1) or (val == peak_val)
        r_base = 4.5 if is_special else 3.2
        r_hi = 7.0 if is_special else 4.6
        delay = f"{(idx * 0.08):.2f}s"
        if is_special:
            nodes.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="#26a641" opacity="0.32">'
                f'<animate attributeName="r" values="6;14;6" dur="2.2s" begin="{delay}" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.45;0.05;0.45" dur="2.2s" begin="{delay}" repeatCount="indefinite"/>'
                f'</circle>'
            )
        nodes.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r_base}" fill="#7ee787" stroke="#26a641" stroke-width="2">'
            f'<title>{date_str}: {val} contributions</title>'
            f'<animate attributeName="r" values="{r_base};{r_hi};{r_base}" dur="2.6s" begin="{delay}" repeatCount="indefinite"/>'
            f'</circle>'
        )

    embers = []
    for i in range(10):
        ex = pad_l + (i + 0.5) * (plot_w / 10.0)
        ey_start = pad_t + plot_h - 6
        ey_end = pad_t + 18 + (i % 3) * 18
        dur = f"{3.2 + (i % 4) * 0.7:.1f}s"
        beg = f"{(i * 0.45):.2f}s"
        embers.append(
            f'<circle cx="{ex:.1f}" cy="{ey_start:.1f}" r="1.8" fill="#39d353" opacity="0">'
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
      <stop offset="100%" stop-color="#0f2118"/>
    </linearGradient>
    <linearGradient id="strokeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#006d32">
        <animate attributeName="stop-color" values="#006d32;#26a641;#006d32" dur="4s" repeatCount="indefinite"/>
      </stop>
      <stop offset="50%" stop-color="#26a641">
        <animate attributeName="stop-color" values="#26a641;#39d353;#26a641" dur="4s" repeatCount="indefinite"/>
      </stop>
      <stop offset="100%" stop-color="#7ee787">
        <animate attributeName="stop-color" values="#7ee787;#26a641;#7ee787" dur="4s" repeatCount="indefinite"/>
      </stop>
    </linearGradient>
    <linearGradient id="areaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#26a641" stop-opacity="0.46"/>
      <stop offset="65%" stop-color="#006d32" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#0e4429" stop-opacity="0.0"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#26a641" stop-opacity="0"/>
      <stop offset="50%" stop-color="#39d353" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#26a641" stop-opacity="0"/>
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

  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#bgGrad)" stroke="#26a641" stroke-opacity="0.35" stroke-width="1.5"/>

  <circle cx="34" cy="36" r="5" fill="#39d353">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.6s" repeatCount="indefinite"/>
  </circle>
  <text x="48" y="41" fill="#ffffff" font-size="16" font-weight="700" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">
    Contribution Pulse · Last 30 Days
  </text>
  <text x="48" y="59" fill="#9aa5b1" font-size="11.5" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">
    @{USERNAME} · updated {updated}
  </text>

  <g font-family="ui-monospace,SFMono-Regular,Menlo,monospace">
    <rect x="468" y="22" width="96" height="42" rx="9" fill="#26a641" fill-opacity="0.14" stroke="#26a641" stroke-opacity="0.35"/>
    <text x="516" y="39" text-anchor="middle" fill="#39d353" font-size="14" font-weight="700">{total_30d}</text>
    <text x="516" y="55" text-anchor="middle" fill="#c9d1d9" font-size="9.5">30D COMMITS</text>

    <rect x="574" y="22" width="102" height="42" rx="9" fill="#26a641" fill-opacity="0.14" stroke="#26a641" stroke-opacity="0.35"/>
    <text x="625" y="39" text-anchor="middle" fill="#7ee787" font-size="14" font-weight="700">{peak_val} ({peak_label})</text>
    <text x="625" y="55" text-anchor="middle" fill="#c9d1d9" font-size="9.5">PEAK DAY</text>

    <rect x="686" y="22" width="88" height="42" rx="9" fill="#26a641" fill-opacity="0.14" stroke="#26a641" stroke-opacity="0.35"/>
    <text x="730" y="39" text-anchor="middle" fill="#39d353" font-size="14" font-weight="700">{streak}d</text>
    <text x="730" y="55" text-anchor="middle" fill="#c9d1d9" font-size="9.5">STREAK</text>

    <rect x="784" y="22" width="84" height="42" rx="9" fill="#26a641" fill-opacity="0.25" stroke="#39d353" stroke-opacity="0.6"/>
    <text x="826" y="39" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="700">{today_val}</text>
    <text x="826" y="55" text-anchor="middle" fill="#7ee787" font-size="9.5">TODAY</text>
  </g>

  {"".join(grid_lines)}
  {"".join(x_ticks)}

  <path d="{area_d}" fill="url(#areaGrad)"/>
  <g clip-path="url(#plotClip)">
    {"".join(embers)}
    <rect x="{pad_l - 80}" y="{pad_t - 10}" width="80" height="{plot_h + 12}" fill="url(#scanGrad)">
      <animate attributeName="x" from="{pad_l - 80}" to="{W - pad_r}" dur="4.2s" repeatCount="indefinite"/>
    </rect>
  </g>

  <path d="{line_d}" fill="none" stroke="url(#strokeGrad)" stroke-width="3.2" stroke-linecap="round" filter="url(#neonGlow)" stroke-dasharray="2200" stroke-dashoffset="2200">
    <animate attributeName="stroke-dashoffset" from="2200" to="0" dur="1.8s" fill="freeze"/>
  </path>

  {"".join(nodes)}
</svg>
'''


def main() -> None:
    os.makedirs(ASSETS_DIR, exist_ok=True)
    days = fetch_contributions(USERNAME)
    total_contribs = sum(c for _, c in days)
    curr_len, curr_start, curr_end, best_len, best_start, best_end = compute_streaks(days)
    stars, repo_count, lang_totals = fetch_repo_stats(USERNAME)

    files = {
        "tech-stack.svg": build_tech_stack_svg(),
        "stats-overview.svg": build_stats_overview_svg(stars, total_contribs, repo_count, lang_totals),
        "streak-card.svg": build_streak_svg(total_contribs, days[0][0], curr_len, curr_start, curr_end, best_len, best_start, best_end),
        "activity-graph.svg": build_activity_svg(days, curr_len),
    }
    for name, content in files.items():
        p = os.path.join(ASSETS_DIR, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Generated {name} ({len(content)} bytes)")


if __name__ == "__main__":
    main()
