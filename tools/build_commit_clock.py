#!/usr/bin/env python3
"""Generate two self-contained celestial commit-clock SVGs.

Public default-branch commits are counted by author-date using GitHub's commit
search API. Only public results are requested; the workflow token is optional
for local use. No private repository information or tokens enter the artwork.

Run: GITHUB_TOKEN=... python3 tools/build_commit_clock.py
Offline: python3 tools/build_commit_clock.py --placeholder
Test: python3 tools/build_commit_clock.py --counts counts.json --as-of YYYY-MM-DD
"""
from __future__ import annotations

import argparse
import calendar
from datetime import date, datetime, timezone
from html import escape
import json
import math
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
THEMES = {
    "night": {"paper": "#171d30", "ink": "#f3e9d3", "soft": "#aeb8d0", "gold": "#d4b172",
              "dim": "#485371", "lapis": "#557bb4", "edge": "#725b43", "bright": "#ffdfa0"},
    "day": {"paper": "#f4ecda", "ink": "#30293d", "soft": "#5d5d71", "gold": "#9b6a31",
            "dim": "#c3b79e", "lapis": "#527cae", "edge": "#b7a078", "bright": "#9b6a31"},
}
API = "https://api.github.com/search/commits"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FONT = "Georgia,Times New Roman,serif"
SANS = "Arial,Helvetica,sans-serif"


def month_ranges(as_of: date) -> list[tuple[date, date]]:
    """12 chronological calendar months, including the current month to date."""
    month = as_of.year * 12 + as_of.month - 1
    result = []
    for index in range(month - 11, month + 1):
        year, m = divmod(index, 12)
        start = date(year, m + 1, 1)
        end = min(date(year, m + 1, calendar.monthrange(year, m + 1)[1]), as_of)
        result.append((start, end))
    return result


def count_month(user: str, start: date, end: date, token: str = "") -> int:
    # Search indexes the default branch only. Never infer private counts.
    query = f"author:{user} author-date:{start.isoformat()}..{end.isoformat()} is:public"
    url = API + "?" + urlencode({"q": query, "per_page": 1})
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "MSpider3-profile-commit-clock"}
    if token:
        headers["Authorization"] = "Bearer " + token
    error = "unknown error"
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=25) as response:
                payload = json.load(response)
            n = payload.get("total_count")
            if payload.get("incomplete_results") is not False:
                raise ValueError("GitHub reported incomplete search results")
            if type(n) is not int or n < 0:
                raise ValueError("GitHub returned an invalid commit count")
            return n
        except HTTPError as exc:
            error = f"GitHub API HTTP {exc.code}"
            if exc.code not in (403, 429, 500, 502, 503, 504):
                break
            retry_after = exc.headers.get("Retry-After", "")
            wait = min(30, max(3, int(retry_after))) if retry_after.isdigit() else 4 * (attempt + 1)
        except (URLError, ValueError, OSError) as exc:
            error = str(exc)
            wait = 4 * (attempt + 1)
        if attempt < 2:
            time.sleep(wait)
    raise RuntimeError(f"Cannot fetch {start:%Y-%m}: {error}")


def svg_text(x, y, value, size, color, *, family=FONT, anchor="start", weight=400, italic=False):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" '
            f'font-size="{size}" font-weight="{weight}" font-style="{"italic" if italic else "normal"}" '
            f'text-anchor="{anchor}">{escape(str(value))}</text>')


def sun(cx, cy, r, gold, lapis, *, rim=True):
    """Alternating narrow gold and lapis rays from the reference clock/sun motif."""
    result = f'<g transform="translate({cx} {cy})">'
    for i in range(12):
        angle = i * 30
        length = r if i % 2 == 0 else r * .78
        result += (f'<path d="M0 {-length:.2f} L{r*.10:.2f} {-r*.38:.2f} 0 {-r*.24:.2f} '
                   f'L{-r*.10:.2f} {-r*.38:.2f}Z" transform="rotate({angle})" '
                   f'fill="{gold if i % 2 == 0 else lapis}"/>')
    result += f'<circle r="{r*.24:.2f}" fill="{gold if rim else lapis}"/>'
    if rim:
        result += f'<circle r="{r*.106:.2f}" fill="{lapis}"/>'
    return result + "</g>"


def polar(cx, cy, r, angle):
    a = math.radians(angle - 90)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def make_svg(ranges, counts, theme, user, as_of):
    c = THEMES[theme]
    p, ink, soft, gold, dim, lapis, edge, bright = (c[k] for k in
        ("paper", "ink", "soft", "gold", "dim", "lapis", "edge", "bright"))
    available = counts is not None
    count_values = counts if available else [None] * 12
    maximum = max(counts, default=0) if available else 0
    total = sum(counts) if available else None
    # Angle is a calendar clock: January at 12 o'clock, December before it.
    angles = [(start.month - 1) * 30 for start, _ in ranges]
    cx, cy = 244, 194
    body = [f'<rect x="1" y="1" width="998" height="388" rx="7" fill="{p}" stroke="{edge}" stroke-width="1.3"/>',
            f'<rect x="10" y="10" width="980" height="370" rx="2" fill="none" stroke="{edge}" stroke-width=".65"/>',
            f'<path d="M21 41V21H41 M959 21H979V41 M21 349V369H41 M959 369H979V349" fill="none" stroke="{gold}" stroke-width="1.4"/>',
            f'<circle cx="{cx}" cy="{cy}" r="129" fill="none" stroke="{edge}" stroke-width=".8"/>',
            f'<circle cx="{cx}" cy="{cy}" r="121" fill="none" stroke="{edge}" stroke-dasharray="1 5" stroke-width="1.1"/>',
            f'<circle cx="{cx}" cy="{cy}" r="47" fill="none" stroke="{edge}" stroke-width=".8"/>',
            f'<circle cx="{cx}" cy="{cy}" r="38" fill="none" stroke="{dim}" stroke-dasharray="2 5" stroke-width=".8"/>']
    for idx in range(60):
        a = idx * 6
        r1 = 129 if idx % 5 == 0 else 131
        r2 = 137 if idx % 5 == 0 else 134
        x1, y1 = polar(cx, cy, r1, a)
        x2, y2 = polar(cx, cy, r2, a)
        body.append(f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" stroke="{gold if idx % 5 == 0 else edge}" stroke-width="{1.25 if idx % 5 == 0 else .62}"/>')
    # A longer/brighter petal indicates more commits; the 12 months are in calendar order.
    for (start, _), n, angle in zip(ranges, count_values, angles):
        active = n is not None and n > 0
        # Square-root scale keeps smaller nonzero months visible without misrepresenting labels.
        strength = math.sqrt(n / maximum) if active and maximum else 0
        r = 66 + 50 * strength if active else 54
        fill = gold if active else dim
        opacity = .42 + .58 * strength if active else .64
        month = MONTHS[start.month - 1]
        n_label = str(n) if n is not None else "—"
        desc = f"{month} {start.year}: {n_label} commits" if n is not None else f"{month} {start.year}: waiting for data"
        body.append(f'<g><title>{escape(desc)}</title><g transform="translate({cx} {cy}) rotate({angle})">')
        body.append(f'<path d="M0 -48 9 -58 0 {-r:.2f} -9 -58Z" fill="{fill}" opacity="{opacity:.2f}"/>'
                    if active else f'<path d="M0 -49 4 -54 0 -59 -4 -54Z" fill="{dim}" opacity=".6"/>')
        body.append("</g>")
        lx, ly = polar(cx, cy, 155, angle)
        body.append(svg_text(round(lx, 2), round(ly + 4, 2), month, 15, ink, family=SANS, anchor="middle", weight=600))
        body.append("</g>")
    body.append(sun(cx, cy, 34, gold, lapis))
    # One slow SMIL sweep is supported by SVG image renderers. No JavaScript or filter effects.
    # The static marker is retained for reduced-motion users and renderers that ignore animation.
    body.append(f'<g class="still">{sun(cx, cy - 121, 10, bright, lapis)}</g>')
    body.append(f'<g class="motion"><animateTransform attributeName="transform" type="rotate" '
                f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="24s" repeatCount="indefinite" />'
                f'{sun(cx, cy - 121, 10, bright, lapis)}</g>')
    body.append(f'<path d="M455 48V342" stroke="{edge}" stroke-width=".8"/>')
    body.append(svg_text(490, 69, "The solar commit clock", 32, ink, weight=700))
    period = f"{ranges[0][0]:%b %Y} – {ranges[-1][0]:%b %Y}"
    body.append(svg_text(490, 99, period + " · current month to date", 17, soft, family=SANS))
    body.append(svg_text(490, 171, f"{total:,}" if available else "—", 60, ink, weight=700))
    body.append(svg_text(490, 197, "public commits across 12 calendar months", 17, soft, family=SANS))
    if available:
        peak = max(range(12), key=lambda i: counts[i])
        peak_label = f"{ranges[peak][0]:%b %Y} · {counts[peak]:,} commits" if maximum else "No commits in this period"
        active_label = f"{sum(n > 0 for n in counts)} of 12 active months"
    else:
        peak_label = "Awaiting first data refresh"
        active_label = "Scheduled refresh has not run yet"
    body.append(svg_text(490, 241, peak_label, 21, gold, weight=700))
    body.append(svg_text(490, 269, active_label, 17, soft, family=SANS))
    # Small, exact month values avoid relying on petal length alone.
    for i, ((start, _), n) in enumerate(zip(ranges, count_values)):
        col, row = i % 6, i // 6
        x = 490 + col * 77
        y = 307 + row * 23
        body.append(svg_text(x, y, f"{MONTHS[start.month-1]} {n:,}" if n is not None else f"{MONTHS[start.month-1]} —", 13, ink, family=SANS))
    note = f"GitHub public default-branch search · {as_of.isoformat()} UTC" if available else "GitHub public default-branch search · data not yet synced"
    body.append(svg_text(490, 363, note, 12, soft, family=SANS))
    desc = "; ".join(f"{a:%b %Y}: {n} commits" for (a, _), n in zip(ranges, counts)) if available else "Waiting for the first GitHub Actions refresh."
    title = f"{user} — solar commit clock; {total:,} public commits" if available else f"{user} — solar commit clock, data pending"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="390" viewBox="0 0 1000 390" role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>'
            '<style>.still{display:none}@media(prefers-reduced-motion:reduce){.motion{display:none}.still{display:inline}}</style>'
            + "".join(body) + "</svg>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user", default="MSpider3")
    parser.add_argument("--as-of", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--output", type=Path, default=ROOT / ".readme")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--placeholder", action="store_true")
    source.add_argument("--counts", type=Path, help="Offline JSON list of 12 nonnegative commit counts, oldest first")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", args.user):
        parser.error("Invalid GitHub username")
    ranges = month_ranges(args.as_of)
    if args.placeholder:
        counts = None
    elif args.counts:
        counts = json.loads(args.counts.read_text())
        if not isinstance(counts, list) or len(counts) != 12 or any(type(n) is not int or n < 0 for n in counts):
            parser.error("--counts must contain exactly 12 nonnegative integers")
    else:
        token = os.environ.get("GITHUB_TOKEN", "")
        # Unauthenticated search permits fewer requests per minute; use a token for 12 monthly ranges.
        if not token:
            parser.error("Set GITHUB_TOKEN to fetch all 12 months, or use --counts / --placeholder")
        counts = []
        for start, end in ranges:
            n = count_month(args.user, start, end, token)
            counts.append(n)
            print(f"{start:%Y-%m}: {n} commits")
    # Fetch and validate all months before replacing either file. API failures preserve the last successful SVGs.
    args.output.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        svg = make_svg(ranges, counts, theme, args.user, args.as_of)
        dest = args.output / f"commit-clock-{theme}.svg"
        temp = dest.with_suffix(".tmp")
        temp.write_text(svg, encoding="utf-8")
        temp.replace(dest)
        print("Wrote", dest)


if __name__ == "__main__":
    main()
