#!/usr/bin/env python3
"""Regenerate assets/stats.svg for the GitHub profile README.

Uses only the Python standard library so the GitHub Action needs no dependencies.
Requires GITHUB_TOKEN in the environment (the Action provides it automatically).
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

LOGIN = "gauravgiri078"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "stats.svg"

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    createdAt
    repositories(privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) {
      totalCount
    }
    contributionsCollection {
      contributionCalendar { totalContributions }
      totalCommitContributions
    }
  }
}
"""


def gql(token: str, login: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{login}-profile-stats",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def render(user: dict) -> str:
    created = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    cc = user["contributionsCollection"]
    contributions = cc["contributionCalendar"]["totalContributions"]
    commits = cc["totalCommitContributions"]
    repos = user["repositories"]["totalCount"]
    updated = datetime.now(timezone.utc).strftime("%b %d, %Y")

    tiles = [
        (f"{contributions:,}", "CONTRIBUTIONS \u00b7 12 MO"),
        (f"{commits:,}", "COMMITS \u00b7 12 MO"),
        (f"{repos:,}", "PUBLIC REPOS"),
        (f"{created.year}", "MEMBER SINCE"),
    ]

    tile_svg = []
    for i, (value, label) in enumerate(tiles):
        cx = 120 + i * 240
        tile_svg.append(
            f'<text x="{cx}" y="100" class="sans" font-size="42" font-weight="800" '
            f'fill="url(#numGrad)" text-anchor="middle" letter-spacing="-0.5">{value}</text>'
        )
        tile_svg.append(
            f'<text x="{cx}" y="128" class="mono" font-size="10.5" font-weight="600" '
            f'fill="#8CA3C7" text-anchor="middle" letter-spacing="1.8">{label}</text>'
        )

    dividers = "".join(
        f'<line x1="{x}" y1="60" x2="{x}" y2="126" stroke="#1E293B" stroke-width="1.5"/>'
        for x in (240, 480, 720)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 152" width="960" height="152" role="img" aria-label="Gaurav Giri GitHub stats: {contributions} contributions, {commits} commits, {repos} public repositories, member since {created.year}">
  <defs>
    <linearGradient id="cardBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#080D1C"/>
      <stop offset="55%" stop-color="#0B1228"/>
      <stop offset="100%" stop-color="#160F38"/>
    </linearGradient>
    <linearGradient id="cardStroke" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.55"/>
      <stop offset="50%" stop-color="#818CF8" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#A78BFA" stop-opacity="0.6"/>
    </linearGradient>
    <linearGradient id="numGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#BAE6FD"/>
      <stop offset="55%" stop-color="#7AA2F7"/>
      <stop offset="100%" stop-color="#A78BFA"/>
    </linearGradient>
    <radialGradient id="glowA" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowB" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#8B5CF6" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="clip"><rect width="960" height="152" rx="20"/></clipPath>
    <style>
      .sans {{ font-family: 'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif; }}
      .mono {{ font-family: 'Consolas', 'SFMono-Regular', 'Menlo', 'Courier New', monospace; }}
    </style>
  </defs>

  <g clip-path="url(#clip)">
    <rect width="960" height="152" fill="url(#cardBg)"/>
    <circle cx="40" cy="0" r="220" fill="url(#glowA)"/>
    <circle cx="930" cy="160" r="240" fill="url(#glowB)"/>
  </g>
  <rect x="1" y="1" width="958" height="150" rx="19.5" fill="none" stroke="url(#cardStroke)" stroke-width="1.6"/>

  <circle cx="36" cy="30" r="3.5" fill="#34D399"/>
  <text x="48" y="34" class="mono" font-size="11" font-weight="700" fill="#7DD3FC" letter-spacing="2.2">GITHUB IN NUMBERS</text>
  <text x="924" y="34" class="mono" font-size="10.5" fill="#64748B" text-anchor="end" letter-spacing="0.6">auto-updated \u00b7 {updated}</text>
  <line x1="28" y1="48" x2="932" y2="48" stroke="#1E293B" stroke-width="1.4"/>

  {dividers}
  {''.join(tile_svg)}
</svg>
"""


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("GITHUB_TOKEN is not set", file=sys.stderr)
        return 1
    login = os.environ.get("PROFILE_LOGIN", LOGIN)
    user = gql(token, login)
    svg = render(user)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
