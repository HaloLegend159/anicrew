"""
build_catalog.py - builds catalog.json for the AniCrew site.

Pulls every anime from MyAnimeList through the Jikan API (api.jikan.moe),
keeps the fields the site needs, and writes a compact catalog.json.

Run it from the repo folder:   py build_catalog.py
Takes roughly 20-30 minutes (Jikan allows ~1 request/second).
If it gets interrupted, just run it again - it resumes where it stopped.
Re-run it whenever you want fresh scores/new shows, then commit catalog.json.

No pip installs needed - standard library only.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://api.jikan.moe/v4/anime"
OUT = "catalog.json"
PARTIAL = "catalog.partial.json"
SFW = True          # True = skip adult (Rx) titles
DELAY = 1.2         # seconds between requests (Jikan: 3/sec, 60/min)
IMG_PREFIX = "https://cdn.myanimelist.net/images/anime/"

STATUS_CODES = {"Finished Airing": "F", "Currently Airing": "A", "Not yet aired": "U"}


def fetch(url):
    """GET a Jikan URL with retries/backoff on rate limits and server errors."""
    for attempt in range(10):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AniCrew-catalog-builder/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                wait = min(90, 4 * (2 ** attempt))
                print(f"  HTTP {e.code} - waiting {wait}s and retrying...")
                time.sleep(wait)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            wait = min(90, 4 * (2 ** attempt))
            print(f"  Network error ({e}) - waiting {wait}s and retrying...")
            time.sleep(wait)
    raise RuntimeError(f"Gave up on {url}")


def short_rating(r):
    if not r:
        return ""
    return r.split(" - ")[0].strip()  # "PG-13 - Teens 13 or older" -> "PG-13"


def slim(a):
    """Convert a Jikan anime object to the compact catalog format."""
    img = ((a.get("images") or {}).get("jpg") or {}).get("image_url") or ""
    if img.startswith(IMG_PREFIX):
        img = img[len(IMG_PREFIX):]
    year = a.get("year")
    if not year:
        year = (((a.get("aired") or {}).get("prop") or {}).get("from") or {}).get("year")
    tags = [g["name"] for key in ("genres", "themes", "demographics") for g in (a.get(key) or [])]
    studios = [s["name"] for s in (a.get("studios") or [])]
    item = {
        "i": a["mal_id"],
        "t": a.get("title") or "",
        "e": a.get("title_english") or "",
        "j": a.get("title_japanese") or "",
        "im": img,
        "ty": a.get("type") or "",
        "ep": a.get("episodes") or 0,
        "st": STATUS_CODES.get(a.get("status"), ""),
        "y": year or 0,
        "se": a.get("season") or "",
        "sc": a.get("score") or 0,
        "sb": a.get("scored_by") or 0,
        "r": a.get("rank") or 0,
        "p": a.get("popularity") or 0,
        "m": a.get("members") or 0,
        "g": tags,
        "stu": studios,
        "rt": short_rating(a.get("rating")),
    }
    # drop empty fields to keep the file small
    return {k: v for k, v in item.items() if v not in ("", 0, [], None) or k == "i"}


def save_partial(page, items):
    with open(PARTIAL, "w", encoding="utf-8") as f:
        json.dump({"page": page, "items": items}, f, ensure_ascii=False)


def main():
    items = {}
    page = 1
    if os.path.exists(PARTIAL):
        with open(PARTIAL, encoding="utf-8") as f:
            saved = json.load(f)
        items = saved["items"]
        page = saved["page"] + 1
        print(f"Resuming from page {page} ({len(items)} anime already saved)")

    last_page = None
    started = time.time()
    pages_done = 0

    while True:
        url = f"{BASE}?page={page}&limit=25&order_by=mal_id&sort=asc" + ("&sfw=true" if SFW else "")
        data = fetch(url)
        for a in data.get("data", []):
            items[str(a["mal_id"])] = slim(a)

        pag = data.get("pagination") or {}
        last_page = pag.get("last_visible_page") or last_page or page
        pages_done += 1
        elapsed = time.time() - started
        eta = (elapsed / pages_done) * max(0, last_page - page)
        print(f"Page {page}/{last_page}  |  {len(items)} anime  |  ~{int(eta // 60)}m {int(eta % 60)}s left")

        if page % 20 == 0:
            save_partial(page, items)

        if not pag.get("has_next_page"):
            break
        page += 1
        time.sleep(DELAY)

    catalog = sorted(items.values(), key=lambda x: x["i"])
    out = {"built": time.strftime("%Y-%m-%d"), "count": len(catalog), "anime": catalog}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    if os.path.exists(PARTIAL):
        os.remove(PARTIAL)
    size_mb = os.path.getsize(OUT) / 1024 / 1024
    print(f"\nDone! Wrote {len(catalog)} anime to {OUT} ({size_mb:.1f} MB)")
    print("Commit catalog.json to your repo so the site can load it.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped. Run again to resume.")
        sys.exit(1)
