#!/usr/bin/env python3
"""Fetch the public Behance RSS feed and write behance.json (newest first).
Standard library only. Exits non-zero if the feed can't be read, so a broken
sync shows up as a failed run in the Actions tab instead of failing silently."""
import json, re, sys, html, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import timezone

USER = "aliabdennacer"
URL = f"https://www.behance.net/feeds/user?username={USER}"
OUT = "behance.json"
KEEP = 30

def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; portfolio-sync/1.0; +https://aliabdennacer.github.io)",
        "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.iter("item"):
        g = lambda tag: (it.findtext(tag) or "").strip()
        link = g("link")
        m = re.search(r"/gallery/(\d+)", link)
        if not m:
            continue
        body = g("description") or ""
        for el in it:  # content:encoded fallback
            if el.tag.endswith("}encoded") and el.text and "<img" not in body:
                body = el.text
        im = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', body)
        try:
            d = parsedate_to_datetime(g("pubDate")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            d = ""
        items.append({"id": m.group(1), "title": html.unescape(g("title")), "url": link.split("?")[0],
                      "image": html.unescape(im.group(1)) if im else "", "date": d})
    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:KEEP]

def main():
    try:
        items = parse(fetch(URL))
    except Exception as e:
        print(f"Could not read the Behance feed: {e}", file=sys.stderr)
        return 1
    if not items:
        print("Feed contained no projects; leaving behance.json unchanged.", file=sys.stderr)
        return 1
    try:
        old = json.load(open(OUT, encoding="utf-8")).get("items")
    except Exception:
        old = None
    if old == items:
        print("No changes.")
        return 0
    from datetime import datetime
    json.dump({"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": URL, "items": items},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Wrote {len(items)} projects.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
