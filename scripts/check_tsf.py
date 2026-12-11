#!/usr/bin/env python3
"""Lint a TSF (Taxonomic Source Format) source file before it goes into a build.

Usage:
    python scripts/check_tsf.py data/sources/treatise_porifera_revised_2004_vol3.txt [...]

Reports structural problems that the build parsers cannot repair:
  - missing / malformed YAML header
  - genera listed before any Family line (they get no family)
  - family-group names (…idae, …inae) on genus lines
  - genus lines without a temporal code in the last '|' field, or with a code
    that paleocore does not define (no Mya range, so no timeline)
  - names that break the scoda-engine name rule (non-Latin letters, OCR junk)
  - lines starting with lower-case text (prose) or a bare author ("See X", "In X")
  - indentation that does not follow the rank nesting
Exit status 1 if any ERROR is found; WARN lines are advisory.
"""

import glob
import os
import re
import sqlite3
import sys

RANKS = ["Phylum", "Subphylum", "Class", "Subclass", "Infraclass", "Superorder",
         "Order", "Suborder", "Infraorder", "Superfamily", "Family", "Subfamily", "Tribe"]
RANK_ORDER = {r: i for i, r in enumerate(RANKS)}
GENUS_ORDER = len(RANKS)
NAME_RULE = re.compile(r'^[A-Za-zÀ-ÿĀ-ž-]+$')
FAMILY_GROUP = re.compile(r'(idae|inae)$')
# real genera can end in -oidea (Orbiculoidea, Blastinoidea): advisory only
SUPERFAMILY_LIKE = re.compile(r'(oidea|acea)$')
TEMPORAL = re.compile(r'^\??[A-Z][A-Z0-9?\-]*(\s*\(.*\))?$')
BARE_AUTHOR = {"See", "In", "And", "The", "Le", "Ko", "Un", "Unce", "U"}
CYRILLIC = re.compile('[Ѐ-ӿ]')


def _known_codes():
    """Temporal codes defined in the latest db/paleocore-*.db (None if absent)."""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'db')
    dbs = sorted(glob.glob(os.path.join(root, 'paleocore-*.db')),
                 key=lambda p: [int(x) for x in re.findall(r'\d+', os.path.basename(p))])
    if not dbs:
        return None
    conn = sqlite3.connect(dbs[-1])
    codes = {c for (c,) in conn.execute(
        "SELECT code FROM temporal_ranges WHERE start_mya IS NOT NULL")}
    conn.close()
    return codes


KNOWN_CODES = _known_codes()


def check(path):
    errors, warns = [], []
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---\n"):
        errors.append((1, "file must start with a '---' line (YAML header), no leading space"))
        body_start = 0
        lines = text.split("\n")
    else:
        lines = text.split("\n")
        try:
            end = lines.index("---", 1)
        except ValueError:
            errors.append((1, "YAML header is not closed with '---'"))
            return errors, warns
        header = "\n".join(lines[1:end])
        if not re.search(r'^reference:\s*\S', header, re.M):
            errors.append((1, "YAML header lacks 'reference:'"))
        body_start = end + 1

    seen_family = False
    stack = []  # (indent, order)
    n_genus = n_family = n_no_temporal = 0
    for i in range(body_start, len(lines)):
        ln = i + 1
        raw = lines[i]
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if "\t" in raw[:indent + 1]:
            errors.append((ln, "tab in indentation; use spaces"))
        if CYRILLIC.search(s):
            errors.append((ln, f"Cyrillic letter: {s[:60]}"))
        if re.match(r'^(\?\s*)?[=~]\s', s):
            continue  # synonym line
        if re.match(r'^\??[A-Z][a-z]*\.\s*\([A-Z][a-z]+\)', s):
            continue  # subgenus line "P. (Equirostra) AUTHOR, YEAR" (not built)
        if s[:1].islower():
            errors.append((ln, f"prose / lower-case line: {s[:60]}"))
            continue
        first = s.split()[0]
        rank = first if first in RANK_ORDER else None
        rest = s[len(first):].strip() if rank else s
        name = rest.split()[0].lstrip("?") if rest.split() else ""
        order = RANK_ORDER[rank] if rank else GENUS_ORDER

        if rank:
            if rank == "Family":
                seen_family = True
                n_family += 1
            if name.upper().rstrip(".") not in ("UNCERTAIN", "INDET") and not NAME_RULE.match(name.rstrip("?")):
                errors.append((ln, f"bad {rank} name {name!r}"))
        else:
            n_genus += 1
            if name in BARE_AUTHOR or re.fullmatch(r'[A-Z][a-z]?\.', name):
                errors.append((ln, f"not a genus name (author fragment / abbreviation): {s[:60]}"))
            elif not NAME_RULE.match(name):
                errors.append((ln, f"bad genus name {name!r}"))
            elif FAMILY_GROUP.search(name):
                errors.append((ln, f"family-group name on a genus line: {name} (needs 'Family'/'Subfamily'/... keyword)"))
            elif SUPERFAMILY_LIKE.search(name):
                warns.append((ln, f"genus name ends like a superfamily: {name} (check it is a genus)"))
            if not seen_family:
                warns.append((ln, f"genus before any Family line: {name}"))
            fields = [f.strip() for f in s.split("|")]
            if len(fields) < 2 or not TEMPORAL.match(fields[-1]):
                n_no_temporal += 1
            elif KNOWN_CODES:
                parts = fields[-1].split()[0].split("-")
                unknown = [c for c in parts if c.lstrip("?") not in KNOWN_CODES]
                if unknown:
                    warns.append((ln, f"temporal code {fields[-1]!r}: {unknown} not in paleocore"))

        # indentation must deepen with rank
        while stack and stack[-1][1] >= order:
            stack.pop()
        if stack and indent <= stack[-1][0]:
            warns.append((ln, f"indent {indent} not deeper than parent (indent {stack[-1][0]})"))
        stack.append((indent, order))

    if n_genus and n_family == 0:
        errors.append((0, f"{n_genus} genera but no Family lines"))
    elif n_genus and n_genus / max(n_family, 1) > 40:
        warns.append((0, f"{n_genus} genera for only {n_family} families: family headers probably missing"))
    if n_genus and n_no_temporal / n_genus > 0.2:
        warns.append((0, f"{n_no_temporal}/{n_genus} genus lines lack a temporal code"))
    return errors, warns


def main(paths):
    bad = False
    for p in paths:
        errors, warns = check(p)
        print(f"== {p}: {len(errors)} error(s), {len(warns)} warning(s)")
        for ln, msg in errors[:60]:
            print(f"  ERROR line {ln}: {msg}")
        for ln, msg in warns[:30]:
            print(f"  WARN  line {ln}: {msg}")
        bad = bad or bool(errors)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
