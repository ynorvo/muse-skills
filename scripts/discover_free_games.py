#!/usr/bin/env python3
"""Auto-discover free-to-keep games for free-games.md (pilot).

Sources (all public, no API key / login):
  - Epic Games Store freeGamesPromotions (store-site-backend-static)
  - GOG giveaway details endpoint (404 JSON = no active giveaway)
  - Steam store search (specials + maxprice=free) verified per-app via
    appdetails (discount_percent == 100, type == "game" only — no DLC).
    Steam exposes no promo end
    date in these APIs, so Ends is "—" for Steam rows: never inferred.

Output: markdown table rows matching free-games.md columns
  | Game | Platform | Ends | Regular price | How to claim |
With --write, merges rows into free-games.md: existing rows are kept
(manual entries survive), expired rows (Ends in the past) are dropped,
new rows are added, deduped by (title, platform), sorted by Ends.

Stdlib only. Dates come from API payloads only.
"""
import argparse
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (compatible; muse-skills-freegames/0.1)"}

EPIC_URL = ("https://store-site-backend-static.ak.epicgames.com/"
            "freeGamesPromotions?locale=en-US&country=US&allowCountries=US")
GOG_GIVEAWAY_URL = "https://www.gog.com/giveaway/api/getGiveawayDetails"
STEAM_SEARCH_URL = ("https://store.steampowered.com/search/results/?query"
                    "&start=0&count=50&maxprice=free&specials=1&json=1"
                    "&cc=us&l=en")
STEAM_DETAILS_URL = ("https://store.steampowered.com/api/appdetails"
                     "?appids={appid}&cc=us&l=en&filters=basic,price_overview")

CLAIM = {
    "Epic Games Store": ("Claim the base game in the Epic Games Store "
                         "(Free Games section) and complete the $0 checkout; "
                         "stays in your library, no download needed before "
                         "the deadline"),
    "GOG": ("Claim the giveaway on GOG before the deadline; DRM-free, "
            "yours to keep once claimed"),
    "Steam": ("Add to your Steam library while it is 100% off; verify the "
              "store page shows Free / -100% (not a free weekend) before "
              "claiming"),
}


def fetch_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def fmt_ends(iso_utc):
    """ISO UTC timestamp -> 'YYYY-MM-DD HH:MM ET' (None stays None)."""
    if not iso_utc:
        return None
    dt = datetime.fromisoformat(iso_utc.replace("Z", "+00:00"))
    return dt.astimezone(ET).strftime("%Y-%m-%d %H:%M ET")


def epic_games():
    data = fetch_json(EPIC_URL)
    elements = data["data"]["Catalog"]["searchStore"]["elements"]
    out = []
    now = datetime.now(timezone.utc)
    for e in elements:
        promos = (e.get("promotions") or {}).get("promotionalOffers") or []
        for group in promos:
            for offer in group.get("promotionalOffers", []):
                # discountPercentage 0 == 100% off in Epic's payload.
                if offer["discountSetting"]["discountPercentage"] != 0:
                    continue
                start = datetime.fromisoformat(
                    offer["startDate"].replace("Z", "+00:00"))
                end = datetime.fromisoformat(
                    offer["endDate"].replace("Z", "+00:00"))
                if not (start <= now < end):
                    continue
                slug = e.get("productSlug") or e.get("urlSlug")
                price = e["price"]["totalPrice"]
                regular = price.get("fmtPrice", {}).get("originalPrice")
                # Mystery-game offers report originalPrice 0; do not invent.
                if not regular or regular == "0":
                    regular = None
                elif not regular.startswith("$"):
                    regular = "$" + regular
                out.append({
                    "title": e["title"],
                    "platform": "Epic Games Store",
                    "ends": fmt_ends(offer["endDate"]),
                    "regular": regular,
                    "url": (f"https://store.epicgames.com/en-US/p/{slug}"
                            if slug else None),
                })
    return out


def gog_games():
    """GOG giveaway endpoint: 404 JSON when no giveaway is active.

    NOTE (2027-01-01 pilot test): endpoint returned 404 while a giveaway
    (Anna's Quest, ends 2027-01-02) was listed manually, so treat GOG as
    best-effort only; manual rows are preserved by --write merge.
    """
    try:
        data = fetch_json(GOG_GIVEAWAY_URL, {
            "Accept": "application/json",
            "X-Requested-With": "XMLHttpRequest",
        })
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        raise
    # Payload shape varies; only trust explicit fields.
    title = data.get("title") or (data.get("game") or {}).get("title")
    if not title:
        return []
    slug = data.get("slug") or (data.get("game") or {}).get("slug")
    return [{
        "title": title,
        "platform": "GOG",
        "ends": fmt_ends(data.get("endDate") or data.get("endsAt")),
        "regular": data.get("basePrice") or data.get("regularPrice"),
        "url": f"https://www.gog.com/en/game/{slug}" if slug else None,
    }]


def steam_games():
    data = fetch_json(STEAM_SEARCH_URL)
    out = []
    for item in data.get("items", []):
        m = re.search(r"/apps/(\d+)/", item.get("logo", ""))
        if not m:
            continue
        appid = m.group(1)
        details = fetch_json(STEAM_DETAILS_URL.format(appid=appid))
        app = (details.get(appid) or {}).get("data") or {}
        price = app.get("price_overview") or {}
        # Search results include merely-discounted and free-weekend
        # titles; only a verified 100% discount counts as free-to-keep.
        if price.get("discount_percent") != 100:
            continue
        # Base games only: DLC needs the base game to be worth anything,
        # so the list excludes it (owner decision, 2027-01-01).
        if app.get("type") != "game":
            continue
        title = app.get("name") or item["name"]
        out.append({
            "title": title,
            "platform": "Steam",
            "ends": None,  # Steam APIs expose no promo end date.
            "regular": price.get("initial_formatted"),
            "url": f"https://store.steampowered.com/app/{appid}/",
        })
    return out


SOURCES = [("Epic", epic_games), ("GOG", gog_games), ("Steam", steam_games)]


def discover():
    games, seen = [], set()
    for name, fn in SOURCES:
        try:
            found = fn()
        except Exception as exc:  # one dead source must not kill the run
            print(f"WARN {name}: {exc}", file=sys.stderr)
            continue
        print(f"{name}: {len(found)} free-to-keep", file=sys.stderr)
        for g in found:
            key = (g["title"].lower(), g["platform"])
            if key not in seen:
                seen.add(key)
                games.append(g)
    return games


def row(g):
    title = f"[{g['title']}] ({g['url']})".replace("] (", "](") if g["url"] \
        else g["title"]
    return (f"| {title} | {g['platform']} | {g['ends'] or '—'} | "
            f"{g['regular'] or '—'} | {CLAIM[g['platform']]} |")


ROW_RE = re.compile(r"^\| (.+?) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \|$")


def parse_existing(text):
    rows = []
    for line in text.splitlines():
        m = ROW_RE.match(line.strip())
        if not m or m.group(1) in ("Game", "---"):
            continue
        title = re.sub(r"^\[(.+)\]\(.+\)$", r"\1", m.group(1))
        rows.append({"title": title, "platform": m.group(2),
                     "ends": None if m.group(3) == "—" else m.group(3),
                     "regular": None if m.group(4) == "—" else m.group(4),
                     "url": (re.search(r"\((https?://[^)]+)\)", m.group(1))
                             or [None, None])[1],
                     "raw": line.strip()})
    return rows


def ends_key(g):
    return g["ends"] or "9999"


def merge_write(path, discovered):
    text = Path(path).read_text()
    today = datetime.now(ET).strftime("%Y-%m-%d")
    kept = []
    for g in parse_existing(text):
        # Drop rows whose stated deadline has passed (date part < today).
        if g["ends"] and g["ends"][:10] < today:
            print(f"drop expired: {g['title']}", file=sys.stderr)
            continue
        kept.append(g)
    seen = {(g["title"].lower(), g["platform"]) for g in kept}
    for g in discovered:
        if (g["title"].lower(), g["platform"]) not in seen:
            kept.append(g)
            seen.add((g["title"].lower(), g["platform"]))
    kept.sort(key=ends_key)
    table = ["| Game | Platform | Ends | Regular price | How to claim |",
             "| --- | --- | --- | --- | --- |"] + [row(g) for g in kept]
    lines, out, in_table = text.splitlines(), [], False
    for line in lines:
        if line.startswith("| Game |"):
            out.extend(table)
            in_table = True
            continue
        if in_table and line.startswith("|"):
            continue
        in_table = False
        out.append(re.sub(r"^Last updated: .*",
                          f"Last updated: {today}.", line))
    Path(path).write_text("\n".join(out) + "\n")
    return kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", metavar="FILE",
                    help="merge discovered rows into this free-games.md")
    args = ap.parse_args()
    games = discover()
    games.sort(key=ends_key)
    for g in games:
        print(row(g))
    if args.write:
        merge_write(args.write, games)
        print(f"merged into {args.write}", file=sys.stderr)


if __name__ == "__main__":
    main()
