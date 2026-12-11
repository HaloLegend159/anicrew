"""
build_catalog.py - builds catalog.json for the AniCrew site.

Pulls every anime from MyAnimeList's OFFICIAL API (api.myanimelist.net)
and writes a compact catalog.json. Takes about 1-2 minutes.

You need a free MAL Client ID (see README / instructions):
  myanimelist.net/apiconfig -> Create ID -> copy the "Client ID"
Paste it into CLIENT_ID below, or the script will ask for it.

Run it from the repo folder:   py build_catalog.py
(Or let the GitHub Action in .github/workflows/update-catalog.yml run it weekly.)
No pip installs needed - standard library only.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

CLIENT_ID = ""          # paste your MAL Client ID here (or leave blank and it will ask)
SFW = True              # True = skip adult (Rx) titles
OUT = "catalog.json"
ID_FILE = "mal_client_id.txt"   # remembers your Client ID after the first run (don't upload this file)
IMG_PREFIX = "https://cdn.myanimelist.net/images/anime/"

FIELDS = ("id,title,main_picture,alternative_titles,start_date,start_season,mean,rank,popularity,"
          "num_list_users,num_scoring_users,media_type,status,genres,num_episodes,studios,rating")

TYPES = {"tv": "TV", "movie": "Movie", "ova": "OVA", "ona": "ONA", "special": "Special",
         "tv_special": "TV Special", "music": "Music", "cm": "CM", "pv": "PV"}
STATUS = {"finished_airing": "F", "currently_airing": "A", "not_yet_aired": "U"}
RATINGS = {"g": "G", "pg": "PG", "pg_13": "PG-13", "r": "R", "r+": "R+", "rx": "Rx"}


def get_client_id():
    cid = CLIENT_ID.strip() or os.environ.get("MAL_CLIENT_ID", "").strip()   # env var = GitHub Actions secret
    if not cid and os.path.exists(ID_FILE):
        with open(ID_FILE, encoding="utf-8") as f:
            cid = f.read().strip()
    if not cid and sys.stdin.isatty():
        cid = input("Paste your MAL Client ID and press Enter: ").strip()
        if cid:
            with open(ID_FILE, "w", encoding="utf-8") as f:
                f.write(cid)
    if not cid:
        print("No Client ID - get one at https://myanimelist.net/apiconfig")
        sys.exit(1)
    return cid


def fetch(url, cid):
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={"X-MAL-CLIENT-ID": cid, "User-Agent": "AniCrew-catalog-builder/2.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                print(f"\nMAL rejected the Client ID (HTTP {e.code}). Double-check it at https://myanimelist.net/apiconfig")
                if os.path.exists(ID_FILE):
                    os.remove(ID_FILE)
                sys.exit(1)
            if e.code in (429, 500, 502, 503, 504):
                wait = min(60, 3 * (2 ** attempt))
                print(f"  HTTP {e.code} - waiting {wait}s and retrying...")
                time.sleep(wait)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            wait = min(60, 3 * (2 ** attempt))
            print(f"  Network error ({e}) - waiting {wait}s and retrying...")
            time.sleep(wait)
    raise RuntimeError(f"Gave up on {url}")


def slim(a):
    pic = (a.get("main_picture") or {}).get("medium") or ""
    if pic.startswith(IMG_PREFIX):
        pic = pic[len(IMG_PREFIX):]
    alt = a.get("alternative_titles") or {}
    season = a.get("start_season") or {}
    year = season.get("year") or (int(a["start_date"][:4]) if (a.get("start_date") or "")[:4].isdigit() else 0)
    item = {
        "i": a["id"],
        "t": a.get("title") or "",
        "e": alt.get("en") or "",
        "j": alt.get("ja") or "",
        "im": pic,
        "ty": TYPES.get(a.get("media_type"), ""),
        "ep": a.get("num_episodes") or 0,
        "st": STATUS.get(a.get("status"), ""),
        "y": year,
        "se": season.get("season") or "",
        "sc": a.get("mean") or 0,
        "sb": a.get("num_scoring_users") or 0,
        "r": a.get("rank") or 0,
        "p": a.get("popularity") or 0,
        "m": a.get("num_list_users") or 0,
        "g": [g["name"] for g in (a.get("genres") or [])],
        "stu": [s["name"] for s in (a.get("studios") or [])],
        "rt": RATINGS.get(a.get("rating"), ""),
    }
    return {k: v for k, v in item.items() if v not in ("", 0, [], None) or k == "i"}


def main():
    cid = get_client_id()
    items = {}
    url = (f"https://api.myanimelist.net/v2/anime/ranking?ranking_type=bypopularity&limit=500"
           f"&fields={FIELDS}" + ("" if SFW else "&nsfw=true"))
    page = 0
    while url:
        page += 1
        data = fetch(url, cid)
        for row in data.get("data", []):
            a = row.get("node") or {}
            if "id" in a:
                if SFW and a.get("rating") == "rx":
                    continue
                items[a["id"]] = slim(a)
        print(f"Page {page}  |  {len(items)} anime so far")
        url = (data.get("paging") or {}).get("next")
        time.sleep(0.5)

    catalog = sorted(items.values(), key=lambda x: x["i"])
    out = {"built": time.strftime("%Y-%m-%d"), "count": len(catalog), "anime": catalog}
    # one anime per line so git can store weekly updates as small diffs
    with open(OUT, "w", encoding="utf-8") as f:
        f.write('{"built":%s,"count":%d,"anime":[\n' % (json.dumps(out["built"]), out["count"]))
        f.write(",\n".join(json.dumps(a, ensure_ascii=False, separators=(",", ":")) for a in catalog))
        f.write("\n]}\n")
    size_mb = os.path.getsize(OUT) / 1024 / 1024
    print(f"\nDone! Wrote {len(catalog)} anime to {OUT} ({size_mb:.1f} MB)")
    print("Upload catalog.json to your GitHub repo so the site can load it.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(1)
