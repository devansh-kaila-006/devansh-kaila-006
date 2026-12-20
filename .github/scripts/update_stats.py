"""Refresh live Open VSX & GitHub telemetry SVGs for devansh-kaila-006 profile."""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
README = ROOT / "README.md"

USER = "devansh-kaila-006"
HEADERS = {"User-Agent": f"{USER}-profile-telemetry"}

THEMES = {
    "dark": {
        "bg": "#11100e",
        "surface": "#171512",
        "surface2": "#1f1c18",
        "border": "#2d2822",
        "border_soft": "#231f1a",
        "fg": "#f4f1ea",
        "fg2": "#b5ada0",
        "muted": "#82796c",
        "accent": "#f59e0b",
        "live": "#10b981",
        "bar_bg": "#24201b",
    },
    "light": {
        "bg": "#f6f3ed",
        "surface": "#fffdfa",
        "surface2": "#efeae1",
        "border": "#dad1c3",
        "border_soft": "#e6dfd3",
        "fg": "#1c1917",
        "fg2": "#57534e",
        "muted": "#78716c",
        "accent": "#c2410c",
        "live": "#059669",
        "bar_bg": "#e6dfd3",
    },
}

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

FALLBACK = {
    "ide_dl": 7255,
    "ide_ver": "0.0.4",
    "autobot_dl": 6781,
    "autobot_ver": "2.0.2",
    "public_repos": 21,
    "latest_push": "2026-12-20",
    "primary_langs": "TypeScript & Python",
}


def fetch_json(url: str, extra_headers: dict[str, str] | None = None) -> dict | list | None:
    hdrs = dict(HEADERS)
    if extra_headers:
        hdrs.update(extra_headers)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"WARN: failed to fetch {url}: {exc}")
        return None


def collect_stats() -> dict:
    stats = dict(FALLBACK)

    ide = fetch_json(f"https://open-vsx.org/api/{USER}/agentic-ide-assistant")
    if isinstance(ide, dict) and isinstance(ide.get("downloadCount"), int):
        stats["ide_dl"] = ide["downloadCount"]
        if ide.get("version"):
            stats["ide_ver"] = str(ide["version"])

    bot = fetch_json(f"https://open-vsx.org/api/{USER}/standup-autobot")
    if isinstance(bot, dict) and isinstance(bot.get("downloadCount"), int):
        stats["autobot_dl"] = bot["downloadCount"]
        if bot.get("version"):
            stats["autobot_ver"] = str(bot["version"])

    gh_headers = {}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        gh_headers["Authorization"] = f"Bearer {token}"

    user = fetch_json(f"https://api.github.com/users/{USER}", gh_headers)
    if isinstance(user, dict) and isinstance(user.get("public_repos"), int):
        stats["public_repos"] = user["public_repos"]

    repos = fetch_json(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed", gh_headers)
    if isinstance(repos, list) and repos:
        non_profile = [r for r in repos if isinstance(r, dict) and r.get("name") != USER]
        dates = [str(r.get("pushed_at", ""))[:10] for r in non_profile if r.get("pushed_at")]
        if dates:
            stats["latest_push"] = max(dates)
        lang_counts: dict[str, int] = {}
        for r in non_profile:
            lang = r.get("language")
            if lang:
                lang_counts[str(lang)] = lang_counts.get(str(lang), 0) + 1
        top = sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)[:2]
        if top:
            stats["primary_langs"] = " & ".join(name for name, _ in top)

    stats["combined"] = stats["ide_dl"] + stats["autobot_dl"]
    stats["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    return stats


def render_telemetry(mode: str, t: dict, s: dict) -> str:
    combined = f"{s['combined']:,}+"
    ide_str = f"{s['ide_dl']:,}"
    bot_str = f"{s['autobot_dl']:,}"
    ide_pct = int(round((s["ide_dl"] / max(s["combined"], 1)) * 222))

    cards = [
        ("OPEN VSX DOWNLOADS", combined, f"{ide_str} IDE &#183; {bot_str} Autobot", True),
        ("IEEE ICSSAS 2026", "96.5%", "Doc ID 11559418 &#183; May 2026", False),
        ("DATACAMP ASSOCIATE", "5&#215;", "Proctored &#183; Jul&#8211;Aug 2026", False),
        ("PUBLIC REPOSITORIES", str(s["public_repos"]), f"Latest push {s['latest_push']}", False),
    ]

    card_svg = []
    w = 258
    gap = 24
    start_x = 48
    for i, (label, val, sub, is_primary) in enumerate(cards):
        x = start_x + i * (w + gap)
        stroke = t["accent"] if is_primary else t["border"]
        op = "0.55" if is_primary else "1"
        bar = ""
        if is_primary:
            bar = (
                f'<rect x="{x+18}" y="137" width="222" height="4" rx="2" fill="{t["bar_bg"]}"/>'
                f'<rect x="{x+18}" y="137" width="{ide_pct}" height="4" rx="2" fill="{t["accent"]}"/>'
            )
        else:
            bar = (
                f'<rect x="{x+18}" y="137" width="222" height="1.5" rx="0.8" fill="{t["border_soft"]}"/>'
            )
        card_svg.append(f'''
  <g>
    <rect x="{x}" y="44" width="{w}" height="110" rx="12" fill="{t['surface']}" stroke="{stroke}" stroke-opacity="{op}"/>
    <text x="{x+18}" y="66" font-family="{MONO}" font-size="9.8" font-weight="600" letter-spacing="0.9" fill="{t['muted']}">{label}</text>
    <text x="{x+18}" y="100" font-family="{SANS}" font-size="31" font-weight="750" letter-spacing="-0.8" fill="{t['accent'] if is_primary else t['fg']}">{val}</text>
    <text x="{x+18}" y="123" font-family="{MONO}" font-size="10.2" fill="{t['fg2']}">{sub}</text>
    {bar}
  </g>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="198" viewBox="0 0 1200 198" role="img" aria-label="Live telemetry: {combined} Open VSX downloads, 96.5% IEEE ICSSAS 2026 accuracy, 5x DataCamp Associate certifications, {s['public_repos']} public repositories">
  <rect x="0.5" y="0.5" width="1199" height="197" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
  <circle cx="54" cy="24" r="3.6" fill="{t['live']}"/>
  <text x="65" y="28" font-family="{MONO}" font-size="10.8" font-weight="700" letter-spacing="1.1" fill="{t['fg']}">LIVE TELEMETRY</text>
  <text x="192" y="28" font-family="{MONO}" font-size="10.5" fill="{t['muted']}">&#183;  OPEN-VSX.ORG + GITHUB API  &#183;  {html.escape(s['primary_langs'].upper())}</text>
  <text x="1152" y="28" text-anchor="end" font-family="{MONO}" font-size="10.2" fill="{t['muted']}">SYNCED {s['updated']} UTC</text>
  {''.join(card_svg)}
  <text x="48" y="178" font-family="{MONO}" font-size="9.8" fill="{t['muted']}">Agentic IDE Assistant v{s['ide_ver']} ({ide_str})  &#183;  Standup Autobot v{s['autobot_ver']} ({bot_str})  &#183;  Auto-updated daily via GitHub Actions</text>
</svg>
'''


def patch_readme(s: dict) -> None:
    if not README.exists():
        return
    text = README.read_text(encoding="utf-8")
    replacements = {
        "OPENVSX_IDE": f"{s['ide_dl']:,}+",
        "OPENVSX_BOT": f"{s['autobot_dl']:,}+",
        "OPENVSX_TOTAL": f"{s['combined']:,}+",
    }
    for key, val in replacements.items():
        pattern = re.compile(rf"(<!-- {key}_START -->)(.*?)(<!-- {key}_END -->)")
        text = pattern.sub(lambda m, v=val: f"{m.group(1)}{v}{m.group(3)}", text)
    README.write_text(text, encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    stats = collect_stats()
    for mode, t in THEMES.items():
        (ASSETS / f"telemetry-{mode}.svg").write_text(
            render_telemetry(mode, t, stats), encoding="utf-8"
        )
    patch_readme(stats)
    print(f"Updated telemetry SVGs & README markers: {stats['combined']:,}+ downloads, {stats['public_repos']} repos, updated {stats['updated']}")


if __name__ == "__main__":
    main()
