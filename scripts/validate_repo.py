#!/usr/bin/env python3
"""Validate muse-skills repo structure. Run in CI on every PR and push to main.

Checks (all offline, no network):
1. Every skill folder (dir containing SKILL.md) has valid frontmatter:
   name matching the folder, description present and double-quoted
   (unquoted colons break YAML parsing on skills.sh).
2. Markdown tables: every data row has the same column count as its header.
3. Internal relative links point at files/folders that exist.
4. No obvious secrets (API keys, tokens, passwords) in tracked text files.
Exit 1 with a readable report if anything fails.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors = []

def err(path, msg):
    errors.append(f"{os.path.relpath(path, ROOT)}: {msg}")

# 1. Skill frontmatter
for name in sorted(os.listdir(ROOT)):
    folder = os.path.join(ROOT, name)
    skill = os.path.join(folder, "SKILL.md")
    if not os.path.isdir(folder) or not os.path.exists(skill):
        continue
    text = open(skill, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        err(skill, "missing YAML frontmatter")
        continue
    fm = m.group(1)
    nm = re.search(r"^name:\s*(.+)$", fm, re.M)
    if not nm or nm.group(1).strip().strip('"\'') != name:
        err(skill, f"frontmatter name must equal folder name '{name}'")
    dm = re.search(r'^description:\s*(.+)$', fm, re.M)
    if not dm:
        err(skill, "frontmatter description missing")
    elif not (dm.group(1).strip().startswith('"') and dm.group(1).strip().endswith('"')):
        err(skill, "frontmatter description must be double-quoted")

# 2 + 3. Tables and internal links in all markdown
link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in (".git", ".github")]
    for fn in filenames:
        if not fn.endswith(".md"):
            continue
        path = os.path.join(dirpath, fn)
        lines = open(path, encoding="utf-8").read().splitlines()
        header_cols = None
        for i, line in enumerate(lines, 1):
            s = line.strip()
            if s.startswith("|") and s.endswith("|"):
                cols = s.count("|") - 1
                if re.fullmatch(r"\|[\s:|-]+\|", s):
                    continue  # separator row
                if header_cols is None:
                    header_cols = cols
                elif cols != header_cols:
                    err(path, f"line {i}: table row has {cols} columns, header has {header_cols}")
            else:
                header_cols = None
        for target in link_re.findall("\n".join(lines)):
            t = target.split("#")[0].strip()
            if not t or t.startswith(("http://", "https://", "mailto:", "/")):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(dirpath, t))):
                err(path, f"broken internal link: {target}")

# 4. Secret scan
secret_re = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?i:password|api[_-]?key|secret)\s*[:=]\s*['\"][^'\"]{8,}['\"])")
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d != ".git"]
    for fn in filenames:
        if os.path.splitext(fn)[1] not in (".md", ".py", ".yaml", ".yml", ".json", ".txt"):
            continue
        path = os.path.join(dirpath, fn)
        if os.path.abspath(path) == os.path.abspath(__file__):
            continue
        if secret_re.search(open(path, encoding="utf-8", errors="ignore").read()):
            err(path, "possible secret detected")

if errors:
    print("VALIDATION FAILED")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("All checks passed.")
