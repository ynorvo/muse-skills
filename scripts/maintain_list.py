#!/usr/bin/env python3
"""Deterministic maintenance for free-sweepstakes-list.md.

Modes:
  maintain     Remove rows whose Ends date has passed, sort each table by
               Ends date, refresh the "Last updated" stamp.
  check-links  HTTP-check every promotion/rules link; write dead ones
               (404/410 only) to dead-links.txt. Bot-blocked responses
               (403/429) and unreachable hosts are NOT reported: promo
               sites routinely block datacenter IPs (GitHub Actions
               included) while working fine for humans, so only a
               definitive 404/410 counts as dead.

Judgment work (finding promotions, verifying rules, classifying) stays
with the Muse scan; this script only does what a script can prove.
"""
import re
import sys
import urllib.error
import urllib.request
from datetime import date

LIST = "free-sweepstakes-list.md"
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
LINK_RE = re.compile(r"\((https?://[^)\s]+)\)")


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return bool(re.match(r"^\|[\s:|-]+\|$", line.strip()))


def norm_cell(cell):
    return re.sub(r"\s+", " ", cell.strip()).lower()


def maintain(today):
    lines = open(LIST, encoding="utf-8").read().splitlines()
    out, removed, i = [], [], 0
    while i < len(lines):
        line = lines[i]
        if line.lstrip().startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            header, sep = line, lines[i + 1]
            header_cells = split_row(header)
            norm = [norm_cell(c) for c in header_cells]
            if not all(c in norm for c in ("promotion", "prize", "ends")):
                sys.exit(f"Unrecognized promotion table header: {line}")
            ncols = len(header_cells)
            ends_idx = norm.index("ends")
            name_idx = norm.index("promotion")
            rows, i = [], i + 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = split_row(lines[i])
                if len(cells) != ncols:
                    sys.exit(f"Malformed row (expected {ncols} columns): {lines[i]}")
                m = DATE_RE.search(cells[ends_idx])
                if not m:
                    sys.exit(f"No Ends date in row: {lines[i]}")
                ends = date.fromisoformat(m.group())
                if ends < today:
                    removed.append(cells[name_idx])
                else:
                    rows.append((ends, cells[name_idx].lower(), lines[i]))
                i += 1
            rows.sort()
            out += [header, sep] + [r[2] for r in rows]
        else:
            out.append(line)
            i += 1
    text = "\n".join(out) + "\n"
    text = re.sub(r"Last updated: \d{4}-\d{2}-\d{2}",
                  f"Last updated: {today.isoformat()}", text)
    open(LIST, "w", encoding="utf-8").write(text)
    for r in removed:
        print(f"Removed expired: {r}")
    print(f"Removed {len(removed)} expired row(s).")


def check_links():
    text = open(LIST, encoding="utf-8").read()
    urls = sorted(set(LINK_RE.findall(text)))
    dead = []
    for url in urls:
        req = urllib.request.Request(url, method="HEAD",
                                     headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                status = resp.status
        except urllib.error.HTTPError as e:
            status = e.code
            if status == 405:  # HEAD not allowed; retry with GET
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        status = resp.status
                except urllib.error.HTTPError as e2:
                    status = e2.code
                except Exception:
                    status = 0
        except Exception:
            status = 0  # DNS / connection failure
        print(f"{status} {url}")
        if status in (404, 410):
            dead.append(f"- {url} (HTTP {status or 'unreachable'})")
    open("dead-links.txt", "w", encoding="utf-8").write("\n".join(dead))
    print(f"{len(dead)} dead link(s) of {len(urls)} checked.")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "maintain"
    if mode == "maintain":
        today = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date.today()
        maintain(today)
    elif mode == "check-links":
        check_links()
    else:
        sys.exit(f"Unknown mode: {mode}")
