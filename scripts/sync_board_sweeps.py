#!/usr/bin/env python3
"""Sync sweepstakes rows from free-sweepstakes-list.md into board/items*.json.

Removes expired sweepstakes (and ones no longer in the list), refreshes Ends
and the English description of the rest while keeping their zh/es
translations, and appends new list rows (English text reused for zh/es until
someone translates them).

Run after `maintain_list.py maintain` so expired rows are already gone from
the list.
"""
import glob
import json
import re
import sys
from datetime import date

LIST = "free-sweepstakes-list.md"
BOARD = sorted(glob.glob("board/items*.json"))
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAT = {
    "cat": "Sweepstakes 抽奖",
    "cat_en": "Sweepstakes",
    "cat_zh": "抽奖",
    "cat_es": "Sorteos",
}
LINK = "../free-sweepstakes-list.html"


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return bool(re.match(r"^\|[\s:|-]+\|$", line.strip()))


def is_sweeps(item):
    return item.get("tags") == ["sweepstakes"] or item.get("cat_en") == "Sweepstakes"


def read_list(today):
    lines = open(LIST, encoding="utf-8").read().splitlines()
    rows, seen, i = [], set(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("| Promotion |") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            header = split_row(line)
            if not all(c in header for c in ("Promotion", "Prize", "Ends")):
                i += 1
                continue
            name_idx = header.index("Promotion")
            prize_idx = header.index("Prize")
            ends_idx = header.index("Ends")
            ncols = len(header)
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                cells = split_row(lines[i])
                if len(cells) != ncols:
                    sys.exit(f"Malformed row (expected {ncols} columns): {lines[i]}")
                m = re.match(r"^\[([^\]]+)\]\((https?://[^)\s]+)\)$", cells[name_idx])
                if not m:
                    sys.exit(f"Missing [name](link) in Promotion cell: {lines[i]}")
                title, url = m.groups()
                ends = cells[ends_idx]
                if not DATE_RE.match(ends):
                    sys.exit(f"No Ends date in row: {lines[i]}")
                # Expired rows should already be gone; skip any that remain.
                if date.fromisoformat(ends) >= today and title not in seen:
                    seen.add(title)
                    rows.append((title, cells[prize_idx], ends, url))
                i += 1
        else:
            i += 1
    return rows


def main():
    today = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    rows = read_list(today)

    files = []
    for path in BOARD:
        files.append((path, json.load(open(path, encoding="utf-8"))))

    old_sweeps, old_pos = {}, None
    for path, items in files:
        for idx, it in enumerate(items):
            if is_sweeps(it):
                old_sweeps.setdefault(it["title"], it)
                if old_pos is None:
                    old_pos = (path, idx)

    new_sweeps, added, updated = [], 0, 0
    for title, prize, ends, url in rows:
        desc = f"{prize} · {ends}"
        old = old_sweeps.get(title)
        if old:
            it = dict(old)
            if it.get("ends") != ends or it.get("desc") != desc:
                updated += 1
            old_ends = it.get("ends") or ""
            it["desc"] = desc
            it["ends"] = ends
            if old_ends and old_ends != ends:
                for k in ("desc_zh", "desc_es"):
                    if it.get(k):
                        it[k] = re.sub(r"\d{4}-\d{2}-\d{2}\s*$", ends, it[k])
        else:
            added += 1
            it = {
                "cat": CAT["cat"],
                "title": title,
                "desc": desc,
                "ends": ends,
                "link": LINK,
                "tags": ["sweepstakes"],
                "cat_en": CAT["cat_en"],
                "cat_zh": CAT["cat_zh"],
                "cat_es": CAT["cat_es"],
                "title_zh": title,
                "desc_zh": desc,
                "title_es": title,
                "desc_es": desc,
            }
        new_sweeps.append(it)

    kept_titles = {r[0] for r in rows}
    removed = [t for t in old_sweeps if t not in kept_titles]

    target_path, target_idx = old_pos or (BOARD[0], 0)
    changed = False
    for path, items in files:
        kept = [it for it in items if not is_sweeps(it)]
        if path == target_path:
            kept = kept[:target_idx] + new_sweeps + kept[target_idx:]
        if kept != items:
            changed = True
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps(kept, ensure_ascii=False, separators=(",", ":")))

    for t in removed:
        print(f"Removed expired/absent sweepstakes: {t}")
    print(f"Board sweepstakes: {len(rows)} from list, {added} added, {updated} updated, {len(removed)} removed.")
    if not changed:
        print("Board unchanged.")


if __name__ == "__main__":
    main()
