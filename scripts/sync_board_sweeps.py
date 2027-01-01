#!/usr/bin/env python3
"""Sync sweepstakes rows from free-sweepstakes-list.md into board/items*.json.

The list is the source of truth: expired rows are already pruned by
`maintain_list.py maintain`, so this script makes the board's Sweepstakes
entries match the list exactly.

Existing entries keep their zh/es translations and get a fresh Ends date and
English description. New list rows are added with English text for zh/es until
someone translates them, and list those fields in `fallback_en` so the board
marks them as English; rows no longer in the list are removed.
"""
import glob
import json
import re
import sys

LIST = "free-sweepstakes-list.md"
BOARD = sorted(glob.glob("board/items*.json"))
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK = "../free-sweepstakes-list.html"


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return bool(re.match(r"^\|[\s:|-]+\|$", line.strip()))


def norm_cell(cell):
    return re.sub(r"\s+", " ", cell.strip()).lower()


def is_sweeps(item):
    return item.get("cat_en") == "Sweepstakes"


def read_list():
    lines = open(LIST, encoding="utf-8").read().splitlines()
    rows, seen, i = [], set(), 0
    found_table = False
    while i < len(lines):
        line = lines[i]
        if line.lstrip().startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            header = split_row(line)
            norm = [norm_cell(c) for c in header]
            required = ("promotion", "prize", "ends")
            if not all(c in norm for c in required):
                sys.exit(f"Unrecognized promotion table header: {line}")
            found_table = True
            name_idx = norm.index("promotion")
            prize_idx = norm.index("prize")
            ends_idx = norm.index("ends")
            how_idx = norm.index("how to enter") if "how to enter" in norm else None
            rules_idx = norm.index("rules") if "rules" in norm else None
            ncols = len(header)
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = split_row(lines[i])
                if len(cells) != ncols:
                    sys.exit(f"Malformed row (expected {ncols} columns): {lines[i]}")
                m = re.match(r"^\[([^\]]+)\]\((https?://[^)\s]+)\)$", cells[name_idx])
                if not m:
                    sys.exit(f"Missing [name](link) in Promotion cell: {lines[i]}")
                title = m.group(1)
                ends = cells[ends_idx]
                if not DATE_RE.match(ends):
                    sys.exit(f"No Ends date in row: {lines[i]}")
                if title not in seen:
                    seen.add(title)
                    how = cells[how_idx] if how_idx is not None else ""
                    mail_only = bool(re.search(r"only free[^.]*mail|mail[^.]*only free", how, re.I))
                    link = m.group(2)
                    if mail_only:
                        link = LINK
                        if rules_idx is not None:
                            rules = re.search(r"\((https?://[^)\s]+)\)", cells[rules_idx])
                            if rules:
                                link = rules.group(1)
                    rows.append((title, cells[prize_idx], ends, link, mail_only))
                i += 1
        else:
            i += 1
    if not found_table:
        sys.exit(f"No promotion table found in {LIST}")
    return rows


def main():
    rows = read_list()

    files = [(path, json.load(open(path, encoding="utf-8"))) for path in BOARD]

    old_sweeps, old_pos = {}, None
    for path, items in files:
        for idx, it in enumerate(items):
            if is_sweeps(it):
                old_sweeps.setdefault(it["title"], it)
                if old_pos is None:
                    old_pos = (path, idx)

    new_sweeps, added, updated = [], [], 0
    for title, prize, ends, url, mail_only in rows:
        desc = f"{prize} · Free entry by mail only · {ends}" if mail_only else f"{prize} · {ends}"
        old = old_sweeps.get(title)
        if old:
            it = dict(old)
            if it.get("ends") != ends or it.get("desc") != desc or it.get("link") != url:
                updated += 1
            old_ends = it.get("ends") or ""
            it["desc"] = desc
            it["ends"] = ends
            it["link"] = url
            fallback = it.get("fallback_en") or []
            if old_ends and old_ends != ends:
                for k in ("desc_zh", "desc_es"):
                    if it.get(k) and k not in fallback:
                        it[k] = re.sub(r"\d{4}-\d{2}-\d{2}\s*$", ends, it[k])
            for k in ("desc_zh", "desc_es"):
                if k in fallback:
                    it[k] = desc
        else:
            added.append(title)
            it = {
                "cat": "Sweepstakes 抽奖",
                "title": title,
                "desc": desc,
                "ends": ends,
                "link": url,
                "tags": ["sweepstakes"],
                "cat_en": "Sweepstakes",
                "cat_zh": "抽奖",
                "cat_es": "Sorteos",
                "title_zh": title,
                "desc_zh": desc,
                "title_es": title,
                "desc_es": desc,
                "fallback_en": ["title_zh", "desc_zh", "title_es", "desc_es"],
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
        print(f"Removed sweepstakes not in list: {t}")
    for t in added:
        print(f"Added sweepstakes (English only, needs zh/es translation): {t}")
    print(f"Board sweepstakes: {len(rows)} in list, {len(added)} added, {updated} updated, {len(removed)} removed.")
    if not changed:
        print("Board unchanged.")


if __name__ == "__main__":
    main()
