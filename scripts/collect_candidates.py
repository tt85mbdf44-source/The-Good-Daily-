#!/usr/bin/env python3
"""Collect candidate positive-news links. This does not fact-check or publish stories."""
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
from html import unescape
import re
from pathlib import Path

FEEDS = [
    ("NASA", "https://www.nasa.gov/feed/"),
    ("NOAA", "https://www.noaa.gov/rss.xml"),
    ("WHO", "https://www.who.int/rss-feeds/news-english.xml"),
    ("ScienceDaily", "https://www.sciencedaily.com/rss/top/science.xml"),
    ("ScienceDaily Health", "https://www.sciencedaily.com/rss/health_medicine.xml"),
    ("ScienceDaily Environment", "https://www.sciencedaily.com/rss/earth_climate.xml"),
]

POSITIVE = {
    "breakthrough": 3, "discovery": 2, "restor": 2, "protect": 2,
    "conserv": 2, "recover": 2, "cure": 2, "treat": 1, "vaccine": 2,
    "decline": 1, "record low": 2, "reduce": 1, "clean": 1,
    "success": 2, "saved": 2, "help": 1, "progress": 1,
    "renewable": 1, "reintroduc": 2, "species": 1, "education": 1,
    "community": 1, "hope": 1, "innov": 1, "improv": 1,
}
NEGATIVE = (
    "war", "attack", "killed", "dead", "death toll", "shooting",
    "election", "political", "lawsuit", "crime", "disaster",
)

def clean(value):
    value = unescape(re.sub(r"<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", value).strip()

def tag_text(node, names):
    for name in names:
        found = node.find(name)
        if found is not None and found.text:
            return clean(found.text)
    return ""

def parse_feed(source, url):
    req = Request(url, headers={"User-Agent": "TheGoodDaily/1.0 (RSS reader)"})
    with urlopen(req, timeout=20) as response:
        data = response.read()
    root = ET.fromstring(data)
    found = []
    for item in root.findall(".//item"):
        title = tag_text(item, ["title"])
        link = tag_text(item, ["link"])
        desc = tag_text(item, ["description"])
        date = tag_text(item, ["pubDate"])
        if title and link and urlparse(link).scheme in ("http", "https"):
            found.append((source, title, desc, link, date))
    # Atom feeds
    ns = {"a": "http://www.w3.org/2005/Atom"}
    if not found:
        for entry in root.findall(".//a:entry", ns):
            title = tag_text(entry, ["{http://www.w3.org/2005/Atom}title"])
            summary = tag_text(entry, ["{http://www.w3.org/2005/Atom}summary",
                                       "{http://www.w3.org/2005/Atom}content"])
            link = ""
            for el in entry.findall("a:link", ns):
                if el.get("rel", "alternate") == "alternate":
                    link = el.get("href", "")
                    break
            date = tag_text(entry, ["{http://www.w3.org/2005/Atom}published",
                                    "{http://www.w3.org/2005/Atom}updated"])
            if title and link.startswith("http"):
                found.append((source, title, summary, link, date))
    return found

def published_at(value):
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except Exception:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except Exception:
            return None

def score(title, desc):
    text = (title + " " + desc).lower()
    if any(term in text for term in NEGATIVE):
        return 0
    return sum(points for term, points in POSITIVE.items() if term in text)

def main():
    now = datetime.now(ZoneInfo("America/Los_Angeles"))
    if now.hour != 6 and __import__("os").environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
        print(f"Not the 6 AM Pacific run ({now:%H:%M}); exiting.")
        return
    candidates, errors = [], []
    cutoff = datetime.now(timezone.utc) - timedelta(days=21)
    for source, url in FEEDS:
        try:
            for story in parse_feed(source, url):
                date_value = published_at(story[4])
                if date_value is None or date_value < cutoff:
                    continue
                points = score(story[1], story[2])
                if points:
                    candidates.append((points, story))
        except Exception as exc:
            errors.append(f"- {source}: {type(exc).__name__}: {exc}")
    # Deduplicate by URL, then keep strongest candidates.
    unique = {}
    for points, story in candidates:
        unique[story[3]] = max((points, story), unique.get(story[3], (0, story)), key=lambda x: x[0])
    ranked = sorted(unique.values(), key=lambda x: x[0], reverse=True)[:30]
    lines = [
        "# The Good Daily — candidate stories",
        "",
        f"Collected: {now:%A, %B %-d, %Y at %I:%M %p Pacific}",
        "",
        "> Draft candidates only. Articles without a readable publication date or older than 21 days are excluded. Headlines and summaries come from publisher feeds; check the original article, date, evidence, and context before publishing. Keyword scoring is not fact-checking.",
        "",
        f"Found **{len(ranked)} recent candidate(s)** with a positive-news keyword signal (last 21 days only).",
        "",
    ]
    for i, (points, story) in enumerate(ranked, 1):
        source, title, desc, link, date = story
        lines += [
            f"## {i}. {title}",
            f"- Source: {source}",
            f"- Feed date: {date or 'Not supplied'}",
            f"- Candidate signal: {points} (automated keyword score only)",
            f"- Original link: {link}",
            f"- Feed description: {desc or 'No description supplied.'}",
            "- Review: ☐ Verify and consider / ☐ Reject",
            "",
        ]
    if errors:
        lines += ["## Feed errors", ""] + errors + [""]
    lines += [
        "## Approval checklist",
        "- [ ] Exactly eight stories selected",
        "- [ ] Every original article opened and checked",
        "- [ ] Publication dates and claims verified",
        "- [ ] Early research and limitations clearly labeled",
        "- [ ] No duplicate stories; genuinely positive and relevant",
        "- [ ] Approved edition added to the app separately",
        "",
    ]
    out = Path("drafts/latest-candidates.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out} with {len(ranked)} candidate(s).")

if __name__ == "__main__":
    main()
