#!/usr/bin/env python3
"""Auto-discover free-to-keep games for free-games.md (pilot).

Sources (all public, no API key / login):
  - Epic Games Store freeGamesPromotions (store-site-backend-static)
  - Steam store search (specials + maxprice=free, all pages) verified per-app
    via appdetails (discount_percent == 100, final == 0, type == "game" only —
    no DLC; owner decision), then checked on the store page purchase area for
    an active Free Weekend (a temporary license, not free-to-keep; the page's
    embedded `free_weekend: null` key alone is ignored). Steam exposes no promo
    end date, so Ends stays "—" for Steam rows: never inferred.
  - GOG is not an automated source: its giveaway endpoint returns 404 even
    while a giveaway is active. GOG rows stay manual; existing rows are kept
    and pruned by their Ends deadline.

Output: markdown table rows matching free-games.md columns
  | Game | Platform | Ends | Regular price | How to claim |
With --write, merges rows into free-games.md: existing rows are kept
(manual entries and their custom claim text survive), expired rows (Ends at
or before now ET) are dropped, new rows are added, matching rows get fresh
details, and rows are deduped by (title, platform) and sorted by Ends.

Deletion rules:
  - Epic rows are never dropped just because they are absent from a discovery
    run; manual Epic rows survive. They are removed by their Ends deadline.
  - Steam rows: an existing row with an app id is re-checked via appdetails;
    it is dropped when it is no longer 100% off. Steam offers that ended and
    left search results are therefore removed. A failed lookup keeps the row.

Stdlib only. Dates come from API payloads only.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (compatible; muse-skills-freegames/0.2)"}

EPIC_URL = ("https://store-site-backend-static.ak.epicgames.com/"
            "freeGamesPromotions?locale=en-US&country=US&allowCountries=US")
STEAM_SEARCH_URL = ("https://store.steampowered.com/search/results/?query"
                    "&start={start}&count={count}&maxprice=free&specials=1"
                    "&json=1&cc=us&l=en")
STEAM_PAGE_SIZE = 50
STEAM_MAX_PAGES = 20
STEAM_DETAILS_URL = ("https://store.steampowered.com/api/appdetails"
                     "?appids={appid}&cc=us&l=en&filters=basic,price_overview")
STEAM_STORE_URL = "https://store.steampowered.com/app/{appid}/?cc=us&l=en"

EPIC_PLATFORM = "Epic Games Store"
STEAM_PLATFORM = "Steam"

CLAIM = {
    EPIC_PLATFORM: ("Claim the base game in the Epic Games Store "
                    "(Free Games section) and complete the $0 checkout; "
                    "stays in your library, no download needed before "
                    "the deadline"),
    "GOG": ("Claim the giveaway on GOG before the deadline; DRM-free, "
            "yours to keep once claimed"),
    STEAM_PLATFORM: ("Add to your Steam library while it is 100% off; verify "
                     "the store page shows Free / -100% (not a free weekend) "
                     "before claiming"),
}

ENDS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) ET$")
ROW_RE = re.compile(
    r"^\| (.+?) \| (.+?) \| (.+?) \| (.+?) \| (.*?) \|$")
SEPARATOR_RE = re.compile(r"^\|[\s:|-]+\|$")
LINK_CELL_RE = re.compile(r"^\[((?:\\.|[^\]])+)\]\((https?://[^)]+)\)$")
STEAM_APP_RE = re.compile(r"/app/(\d+)(?:[/?#]|$)")
STEAM_IMAGE_APP_RE = re.compile(r"/apps/(\d+)/")
STEAM_FREE_WEEKEND_JSON_RE = re.compile(
    r'(?:&quot;|\")free_weekend(?:&quot;|\")\s*:\s*(?!\s*null\b)')
STEAM_FREE_WEEKEND_AREA_RE = re.compile(
    r"\bfree\s+weekend\b|play for free (?:until|for)|"
    r"free to play (?:until|for)",
    re.IGNORECASE)
STEAM_PURCHASE_AREA_RE = re.compile(r'id="game_area_purchase"')

_steam_cache = {}


def fetch_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def fetch_text(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def fmt_ends(iso_utc):
    """ISO UTC timestamp -> 'YYYY-MM-DD HH:MM ET' (None stays None)."""
    if not iso_utc:
        return None
    dt = datetime.fromisoformat(iso_utc.replace("Z", "+00:00"))
    return dt.astimezone(ET).strftime("%Y-%m-%d %H:%M ET")


def parse_ends(value):
    """'YYYY-MM-DD HH:MM ET' -> aware datetime in ET (or None)."""
    if not value:
        return None
    m = ENDS_RE.match(value.strip())
    if not m:
        return None
    naive = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M")
    # The table shows minutes only. Treat the stored deadline as the end of
    # that minute, and use fold=1 so an ambiguous fall-back ET time is the
    # later occurrence: never prune an offer early.
    return naive.replace(tzinfo=ET, fold=1) + timedelta(seconds=59)


def title_key(title):
    """Identity key: collapse whitespace the same way rendering does."""
    return re.sub(r"\s+", " ", title).strip().lower()


def row_key(g):
    return (title_key(g["title"]), g["platform"].strip())


def escape_cell(text):
    text = re.sub(r"\s+", " ", str(text))
    text = text.replace("\\", "\\\\")
    return text.replace("|", "\\|")


def escape_link_text(text):
    text = re.sub(r"\s+", " ", str(text))
    text = text.replace("\\", "\\\\")
    for ch in ("|", "[", "]"):
        text = text.replace(ch, "\\" + ch)
    return text


def escape_url(url):
    for old, new in ((" ", "%20"), ("|", "%7C"), ("(", "%28"), (")", "%29")):
        url = url.replace(old, new)
    return url


def unescape_cell(text):
    return (text.replace("\\|", "|")
                .replace("\\[", "[")
                .replace("\\]", "]")
                .replace("\\\\", "\\"))


def epic_page_slug(e):
    """Public store page slug; never use the internal urlSlug."""
    for m in e.get("offerMappings") or []:
        if isinstance(m, dict) and m.get("pageSlug"):
            return m["pageSlug"]
    for m in (e.get("catalogNs") or {}).get("mappings") or []:
        if isinstance(m, dict) and m.get("pageSlug"):
            return m["pageSlug"]
    return e.get("productSlug") or None


def epic_games():
    data = fetch_json(EPIC_URL)
    elements = data["data"]["Catalog"]["searchStore"]["elements"]
    out = []
    now = datetime.now(timezone.utc)
    for e in elements:
        cats = {c.get("path", "") for c in e.get("categories") or []}
        # Base games only (owner decision, 2027-01-01): skip DLC and bundles.
        if any(p in cats for p in ("addons", "dlc", "bundles")):
            continue
        if "games" not in cats:
            continue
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
                slug = epic_page_slug(e)
                price = e["price"]["totalPrice"]
                regular = price.get("fmtPrice", {}).get("originalPrice")
                # Mystery-game offers report originalPrice 0; do not invent.
                if not regular or regular == "0":
                    regular = None
                elif not regular.startswith("$"):
                    regular = "$" + regular
                out.append({
                    "title": e["title"],
                    "platform": EPIC_PLATFORM,
                    "ends": fmt_ends(offer["endDate"]),
                    "regular": regular,
                    "url": (f"https://store.epicgames.com/en-US/p/{slug}"
                            if slug else None),
                })
    return out


def steam_search_appids():
    """Return [(appid, search_name)] across all result pages."""
    appids, seen = [], set()
    start = 0
    for _ in range(STEAM_MAX_PAGES):
        data = fetch_json(STEAM_SEARCH_URL.format(
            start=start, count=STEAM_PAGE_SIZE))
        items = data.get("items") or []
        new = 0
        for item in items:
            m = STEAM_IMAGE_APP_RE.search(item.get("logo", ""))
            if not m:
                continue
            appid = m.group(1)
            if appid in seen:
                continue
            seen.add(appid)
            appids.append((appid, item.get("name", "")))
            new += 1
        if len(items) < STEAM_PAGE_SIZE or new == 0:
            break
        start += STEAM_PAGE_SIZE
    return appids


def steam_is_free_weekend(page):
    """Detect an active Free Weekend, ignoring the `free_weekend: null` key
    and other embedded data on ordinary store pages."""
    if STEAM_FREE_WEEKEND_JSON_RE.search(page):
        return True
    m = STEAM_PURCHASE_AREA_RE.search(page)
    if not m:
        return False
    area = page[m.start():m.start() + 40000]
    return bool(STEAM_FREE_WEEKEND_AREA_RE.search(area))


def steam_offer(appid):
    """Check one Steam app.

    Returns (True, info) for a free-to-keep base game, (False, reason) when
    the app is not one (DLC, not 100% off, Free Weekend, missing), and
    (None, reason) when the check could not be completed.
    """
    if appid in _steam_cache:
        return _steam_cache[appid]
    try:
        details = fetch_json(STEAM_DETAILS_URL.format(appid=appid))
    except Exception as exc:
        result = (None, f"appdetails failed: {exc}")
        _steam_cache[appid] = result
        return result
    entry = details.get(appid) or {}
    if not entry.get("success"):
        result = (False, "appdetails success=false")
    else:
        app = entry.get("data") or {}
        price = app.get("price_overview") or {}
        # Search results include merely-discounted and free-weekend titles;
        # only a verified 100% discount to $0 counts as free-to-keep.
        if app.get("type") != "game":
            result = (False, f"type={app.get('type')}")
        elif (price.get("discount_percent") != 100
              or price.get("final") != 0 or not price.get("initial")):
            result = (False, f"not 100% off to $0 "
                             f"({price.get('discount_percent')}%)")
        else:
            try:
                page = fetch_text(STEAM_STORE_URL.format(appid=appid))
            except Exception as exc:
                result = (None, f"store page failed: {exc}")
            else:
                if steam_is_free_weekend(page):
                    # A Free Weekend grants a temporary license only.
                    result = (False, "free weekend")
                else:
                    result = (True, {
                        "title": app.get("name", ""),
                        "regular": price.get("initial_formatted"),
                        "url": f"https://store.steampowered.com/app/{appid}/",
                    })
    _steam_cache[appid] = result
    return result


def steam_games():
    out = []
    for appid, search_name in steam_search_appids():
        ok, info = steam_offer(appid)
        if ok is True:
            out.append({
                "title": info["title"] or search_name,
                "platform": STEAM_PLATFORM,
                "ends": None,  # Steam APIs expose no promo end date.
                "regular": info["regular"],
                "url": info["url"],
            })
        elif ok is None:
            print(f"WARN Steam app {appid}: {info}", file=sys.stderr)
    return out


SOURCES = [("Epic", EPIC_PLATFORM, epic_games),
           ("Steam", STEAM_PLATFORM, steam_games)]


def discover():
    games, seen, succeeded = [], set(), set()
    for name, platform, fn in SOURCES:
        try:
            found = fn()
        except Exception as exc:  # one dead source must not kill the run
            print(f"WARN {name}: {exc}", file=sys.stderr)
            continue
        succeeded.add(platform)
        print(f"{name}: {len(found)} free-to-keep", file=sys.stderr)
        for g in found:
            key = row_key(g)
            if key not in seen:
                seen.add(key)
                games.append(g)
    return games, succeeded


def row(g):
    title = g["title"]
    if g.get("url"):
        cell = f"[{escape_link_text(title)}]({escape_url(g['url'])})"
    else:
        cell = escape_cell(title)
    claim = g.get("claim")
    if claim is None:
        claim = CLAIM.get(g["platform"], "")
    return (f"| {cell} | {escape_cell(g['platform'])} | "
            f"{escape_cell(g['ends'] or '—')} | "
            f"{escape_cell(g['regular'] or '—')} | {escape_cell(claim)} |")


def parse_existing(text):
    rows = []
    for line in text.splitlines():
        m = ROW_RE.match(line.strip())
        if not m or m.group(1) in ("Game", "---"):
            continue
        cell = m.group(1).strip()
        link = LINK_CELL_RE.match(cell)
        if link:
            title = unescape_cell(link.group(1))
            url = link.group(2)
        else:
            title = unescape_cell(cell)
            url = None
        rows.append({
            "title": title,
            "platform": unescape_cell(m.group(2).strip()),
            "ends": None if m.group(3).strip() == "—" else m.group(3).strip(),
            "regular": (None if m.group(4).strip() == "—"
                        else m.group(4).strip()),
            "url": url,
            "claim": unescape_cell(m.group(5).strip()),
            "raw": line.strip(),
        })
    return rows


def ends_key(g):
    return g["ends"] or "9999"


def verify_existing_steam(g):
    """Drop a Steam row once its app is no longer 100% off to $0."""
    m = STEAM_APP_RE.search(g.get("url") or "")
    if not m:
        return True  # manual row without a verifiable app id: keep
    ok, info = steam_offer(m.group(1))
    if ok is False:
        print(f"drop ended Steam offer: {g['title']} ({info})", file=sys.stderr)
        return False
    if ok is None:
        print(f"WARN keep Steam row {g['title']}: {info}", file=sys.stderr)
    return True


def validate_table(text):
    """Refuse to rewrite the file when any table row cannot be parsed."""
    in_table, found_header = False, False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("| Game |"):
            in_table, found_header = True, True
            continue
        if not in_table:
            continue
        if not s.startswith("|"):
            in_table = False
            continue
        if SEPARATOR_RE.match(s):
            continue
        if not ROW_RE.match(s):
            sys.exit(f"Unparsed table row (leaving file unchanged): {line}")
    if not found_header:
        sys.exit("No games table found (leaving file unchanged).")


def merge_write(path, discovered, succeeded):
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    validate_table(text)
    now = datetime.now(ET)
    today = now.strftime("%Y-%m-%d")
    discovered_by_key = {row_key(g): g for g in discovered}

    kept, seen = [], set()
    for g in parse_existing(text):
        key = row_key(g)
        d = discovered_by_key.get(key)
        if d is not None:
            # Refresh discovered fields BEFORE expiry pruning, so an extended
            # deadline keeps the row and its custom claim text.
            changed = False
            for field in ("ends", "regular", "url"):
                if d.get(field) and g.get(field) != d[field]:
                    g[field] = d[field]
                    changed = True
            if changed:
                print(f"update: {g['title']}", file=sys.stderr)
        if key in seen:
            print(f"drop duplicate: {g['title']} ({g['platform']})",
                  file=sys.stderr)
            continue
        ends = parse_ends(g.get("ends"))
        if ends is not None and ends <= now:
            print(f"drop expired: {g['title']}", file=sys.stderr)
            continue
        if g["platform"] == STEAM_PLATFORM and not verify_existing_steam(g):
            continue
        seen.add(key)
        kept.append(g)

    for d in discovered:
        key = row_key(d)
        if key in seen:
            continue
        g = dict(d)
        g["claim"] = CLAIM.get(g["platform"], "")
        kept.append(g)
        seen.add(key)
        print(f"add: {g['title']} ({g['platform']})", file=sys.stderr)

    kept.sort(key=lambda g: (ends_key(g), g["title"].lower()))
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
    atomic_write(path, "\n".join(out) + "\n")
    return kept


def atomic_write(path, text):
    """Write via a temp file in the same folder, then replace atomically."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp",
                               dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", metavar="FILE",
                    help="merge discovered rows into this free-games.md")
    args = ap.parse_args()
    games, succeeded = discover()
    games.sort(key=ends_key)
    for g in games:
        print(row(g))
    if args.write:
        if not succeeded:
            sys.exit("No source succeeded; leaving file unchanged.")
        merge_write(args.write, games, succeeded)
        print(f"merged into {args.write}", file=sys.stderr)


if __name__ == "__main__":
    main()
