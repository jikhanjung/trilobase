"""Repairs to the Jell & Adrain 2002 bibliography copied from the canonical DB.

The canonical bibliography was parsed from a PDF text extraction
(data/Jell_and_Adrain_2002_Literature_Cited.txt). Three kinds of damage:

1. Merged entries. A later work by the same author is printed without the
   author ("1990. Title ..."). When the year was followed by no space or a
   comma ("1990.Die ...", "1939, The ..."), the entry was appended to the
   previous one, so e.g. GEYER 1990 and WHITEHOUSE 1939 do not exist.
2. Czech letters lost in extraction: Ř -> "\x02" or nothing, Š -> ".",
   Ě -> "˛" ("P\x02IBYL", ".NAJDR", "VAN˛K").
3. Entries whose year was not found ("BRONGNIART, A.1822. ...").

After repair, genera with no original-description link are matched to the
bibliography by author surnames and year (``relink_original_descriptions``).
"""

import re
import unicodedata

# Garbled -> correct author spellings (authors field, raw entry, taxon author).
AUTHOR_FIXES = [
    ("P\x02IBYL", "PŘIBYL"),
    ("PIBYL", "PŘIBYL"),
    ("VAN˛K", "VANĚK"),
    ("VAN˛#", "VANĚK"),
    (".NAJDR", "ŠNAJDR"),
    (".ARIC", "ŠARIČ"),
    ("VOKA!", "VOKÁČ"),
    ("KLOU!EK", "KLOUČEK"),
    ("SMY!KA", "SMYČKA"),
    ("VALI!EK", "VALÍČEK"),
    ("BRANI°A", "BRAÑA"),
    ("°ARI!", "ŠARIČ"),
    ("COSSMAN, M.", "COSSMANN, M."),
]

# Genera whose JA2002 year has no suffix although the author published several
# works that year. Checked against the literature (PaperMeister doc ids).
YEAR_SUFFIX_OVERRIDES = {
    "Eodaguinaspis": "a",  # Hupé 1953a; Basse 2012, Trilobites Africae p. 58 (doc 2365)
    "Eoshumardia": "c",    # Hupé 1953, p. 242 = 1953c (Traité pp. 44-246); Zhu & Peng 2006 (doc 7407)
}

_DITTO = re.compile(r"^(\d{4})([a-z]?)\s*[.,]")
_YEAR = re.compile(r"\b(1[5-9]\d\d|20[0-2]\d)([a-z])?\b")


def _fix_author_text(s):
    if not s:
        return s
    for bad, good in AUTHOR_FIXES:
        s = s.replace(bad, good)
    return s


# An entry that starts with its author(s): upper-case surname first, then the year.
# "PŘIBYL, A. 1946.", "QIAN Yiyuan 1958.", "SUGIYAMA & OKANO, 1944.",
# "HUPE, P., 1953a (1952).", "deKONINCK, L.G. 1841-1844.", "HUTCHINSON, R.D. 1952The"
_AUTHOR_LINE = re.compile(
    r"^((?:de|Mc|Mac)?[A-ZÀ-ÞĀ-Ž][A-ZÀ-ÞĀ-Ž'’\-]+[\s,&][^\d\[]*?)\s*"
    r"(\d{4})([a-z]?)(?:\s*-\s*\d{4})?(?:\s*\(\d{4}\))?(?=[.,\s\[(A-Z]|$)")
# Cross-reference lines ("CHAO see ZHAO. CHANG see ZHANG.") glued to an entry
_SEE_PREFIX = re.compile(r"^(?:[^.]{1,40}?\bsee [A-Z]+\.\s*)+")


def _read_entries(path):
    """Lines of the Literature Cited file, with author lists that wrap onto the
    next line ("ASTASHKIN, V.A., VARLAMOV, A.I., EGOROVA,") joined and leading
    cross-references removed."""
    with open(path, encoding="utf-8") as f:
        raw = [_fix_author_text(ln.strip()) for ln in f]
    out = []
    i = 0
    while i < len(raw):
        ln = raw[i]
        while (re.match(r"^[A-ZÀ-ÞĀ-Ž][^\d]*,$", ln) and i + 1 < len(raw)):
            i += 1
            ln = ln + " " + raw[i]
        out.append(_SEE_PREFIX.sub("", ln))
        i += 1
    return out


def _title_from(text):
    """Text after the leading 'YEAR.' (and authors) up to the first sentence end."""
    body = _DITTO.sub("", text, count=1).strip()
    am = _AUTHOR_LINE.match(text)
    if am:
        body = text[am.end():].lstrip(" .,")  # "PŘIBYL, A. 1946. O nekolika ..."
    m = re.search(r"\.\s", body)
    return (body[:m.start()] if m else body).strip()


def repair_references(dst, lit_cited_path):
    """Fix garbled authors, split merged entries, fill missing years.

    Returns a dict of counts.
    """
    counts = {"authors_fixed": 0, "split": 0, "year_filled": 0}

    # 2. Czech letters (references and taxon authors)
    for rid, authors, raw in dst.execute(
            "SELECT id, authors, raw_entry FROM reference").fetchall():
        a2, r2 = _fix_author_text(authors), _fix_author_text(raw)
        if r2 and _SEE_PREFIX.match(r2):  # "KUO see GUO. KURTZ, V.E. 1975. ..."
            r2 = _SEE_PREFIX.sub("", r2)
            a2 = _SEE_PREFIX.sub("", a2 or "")
            if not r2.strip():  # only a cross-reference ("CHU see ZHU."), not a work
                used = dst.execute(
                    "SELECT (SELECT COUNT(*) FROM taxon_reference WHERE reference_id = ?)"
                    " + (SELECT COUNT(*) FROM assertion WHERE reference_id = ?)",
                    (rid, rid)).fetchone()[0]
                if not used:
                    dst.execute("DELETE FROM reference WHERE id = ?", (rid,))
                    counts["cross_refs_removed"] = counts.get("cross_refs_removed", 0) + 1
                    continue
        if (a2, r2) != (authors, raw):
            dst.execute("UPDATE reference SET authors = ?, raw_entry = ? WHERE id = ?",
                        (a2, r2, rid))
            counts["authors_fixed"] += 1
    for tid, author in dst.execute(
            "SELECT id, author FROM taxon WHERE author IS NOT NULL").fetchall():
        a2 = _fix_author_text(author)
        if a2 != author:
            dst.execute("UPDATE taxon SET author = ? WHERE id = ?", (a2, tid))

    # 1. Walk the Literature Cited file in order, carrying the current author
    #    to the year-only lines that follow it. Each entry is then checked
    #    against the copied bibliography: an entry glued to the previous one
    #    is split off, and one filed under the wrong author is re-attributed
    #    (e.g. PŘIBYL's works after the unrecognised "PIBYL, A. 1946" line
    #    had been filed under PRENTICE).
    refs = dst.execute("SELECT id, authors, raw_entry FROM reference "
                       "WHERE raw_entry IS NOT NULL").fetchall()
    counts["reattributed"] = 0
    current = None
    lines = _read_entries(lit_cited_path)
    for line in lines:
        dm = _DITTO.match(line)
        am = None if dm else _AUTHOR_LINE.match(line)
        if am:
            current = am.group(1).strip(" ,.")
            year, suffix = int(am.group(2)), am.group(3) or None
        elif dm and current:
            year, suffix = int(dm.group(1)), dm.group(2) or None
        else:
            continue
        key = line[:40]
        own = [(rid, a) for rid, a, raw in refs if raw.startswith(key)]
        if own:
            for rid, a in own:
                if surnames(a) != surnames(current):
                    dst.execute("UPDATE reference SET authors = ? WHERE id = ?",
                                (current, rid))
                    counts["reattributed"] += 1
            continue
        host = [(rid, a, raw) for rid, a, raw in refs if raw.find(key) > 0]
        if len(host) != 1:
            continue
        rid, _, raw = host[0]
        pos = raw.find(key)
        head, tail = raw[:pos].rstrip(), raw[pos:].strip()
        dst.execute("UPDATE reference SET raw_entry = ? WHERE id = ?", (head, rid))
        cur = dst.execute("""
            INSERT INTO reference (authors, year, year_suffix, title, raw_entry,
                                   reference_type, created_at)
            VALUES (?, ?, ?, ?, ?, 'article', CURRENT_TIMESTAMP)
        """, (current, year, suffix, _title_from(tail), tail))
        refs = [(r, a, (head if r == rid else x)) for r, a, x in refs]
        refs.append((cur.lastrowid, current, tail))
        counts["split"] += 1

    # 3. Missing year
    for rid, authors, raw in dst.execute(
            "SELECT id, authors, raw_entry FROM reference "
            "WHERE year IS NULL AND raw_entry IS NOT NULL").fetchall():
        m = _YEAR.search(raw)
        if not m:
            continue
        new_authors = authors
        if authors and authors.startswith(raw[:m.start()].strip()[:10]):
            new_authors = raw[:m.start()].strip(" .,")
        dst.execute("UPDATE reference SET authors = ?, year = ?, year_suffix = ? "
                    "WHERE id = ?", (new_authors, int(m.group(1)), m.group(2), rid))
        counts["year_filled"] += 1

    return counts


def _fold(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch)).upper()


_SURNAME = re.compile(r"^[A-Z][A-Z'’\-]+$")


def surnames(author_text):
    """Upper-case surname tokens: 'PRANTL, F. & PŘIBYL, A.' -> ['PRANTL', 'PRIBYL'],
    'LU Yanhao,' -> ['LU'], 'W. ZHANG' -> ['ZHANG']."""
    if not author_text:
        return []
    out = []
    for tok in re.split(r"[\s,&]+", unicodedata.normalize("NFC", author_text)):
        if not tok or tok.endswith("."):
            continue
        f = _fold(tok)
        if tok == tok.upper() and _SURNAME.match(f) and len(f) >= 2 and f not in ("JR", "AND"):
            out.append(f)
    return out


def _work_authors(genus_author):
    """Authors of the publishing work: 'REPINA in REPINA et al.' -> ('REPINA', et_al=True)."""
    a = genus_author or ""
    if re.search(r"\bin\b", a):
        a = re.split(r"\bin\b", a, maxsplit=1)[1]
    et_al = bool(re.search(r"\bet al\.?", a))
    a = re.sub(r"\bet al\.?", "", a)
    return surnames(a), et_al


def relink_original_descriptions(dst):
    """Link genera that have no original_description reference.

    A genus is linked only when exactly one bibliography entry has the same
    year (and suffix, if the genus has one) and the same surnames. For
    'X et al.' the entry must start with X and have at least two authors.
    Entries with a year range ('1851-1878') also match years inside it.
    """
    refs = []
    for rid, authors, year, suffix, raw in dst.execute(
            "SELECT id, authors, year, year_suffix, raw_entry FROM reference "
            "WHERE year IS NOT NULL").fetchall():
        y1 = y2 = int(year)
        rm = re.search(r"\b(\d{4})\s*-\s*(\d{4})\b", (raw or "")[:120])
        if rm and int(rm.group(1)) == y1:
            y2 = int(rm.group(2))
        refs.append((rid, surnames(authors), y1, y2, suffix or ""))

    genera = dst.execute("""
        SELECT t.id, t.author, t.year, COALESCE(t.year_suffix, ''), t.name
        FROM taxon t
        WHERE t.rank = 'Genus' AND t.author IS NOT NULL AND t.year GLOB '[0-9][0-9][0-9][0-9]*'
          AND NOT EXISTS (SELECT 1 FROM taxon_reference r
                          WHERE r.taxon_id = t.id
                            AND r.relationship_type = 'original_description')
    """).fetchall()

    linked = 0
    for tid, author, year, suffix, name in genera:
        ym = re.match(r"(\d{4})([a-z]?)", year)
        y, suffix = int(ym.group(1)), suffix or ym.group(2) or YEAR_SUFFIX_OVERRIDES.get(name, "")
        names, et_al = _work_authors(author)
        if not names:
            continue
        cands = []
        for rid, rnames, y1, y2, rsuf in refs:
            if not (y1 <= y <= y2):
                continue
            if suffix and rsuf and suffix != rsuf:
                continue
            if et_al:
                ok = rnames[:len(names)] == names and len(rnames) > len(names)
            else:
                ok = rnames == names
            if ok:
                cands.append((rid, rsuf, y1 == y2))
        if suffix:
            exact = [c for c in cands if c[1] == suffix]
            cands = exact or cands
        if len(cands) != 1:
            continue
        rid, _, single_year = cands[0]
        dst.execute("""
            INSERT OR IGNORE INTO taxon_reference
                (taxon_id, reference_id, relationship_type, match_confidence, match_method)
            VALUES (?, ?, 'original_description', ?, 'build_author_year')
        """, (tid, rid, "medium" if single_year else "low"))
        linked += 1
    return linked
