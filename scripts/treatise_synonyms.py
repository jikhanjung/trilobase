"""Shared handling of Treatise synonym lines for the build_{taxon}_db.py scripts.

In the Treatise TSF sources a synonym line sits under the *senior* (valid)
name and lists a *junior* name, e.g.::

    Lingula BRUGUIERE, 1797 [*L. anatina LAMARCK, 1801] | ... | ?ORD, SIL-REC
      = Pharetra BOLTON, 1798 (j.s.s.)
      = Ligula CUVIER, 1798 (nom. null.)

The assertion must therefore be ``junior SYNONYM_OF senior`` (subject =
junior), the same direction trilobita uses and the ``synonyms`` view assumes.
"""

import re

_TYPE_RE = re.compile(r'j\.s\.s\.|j\.o\.s\.')
# Lower-case words that may follow a junior name without it being a binomen.
_NON_EPITHETS = {"in", "auctt", "auct", "non", "ex", "nom", "sensu", "emend", "nec", "partim"}


def _split_parens(text):
    """Return (text without top-level paren groups, [paren contents])."""
    out, groups, depth, buf = [], [], 0, []
    for ch in text:
        if ch == "(":
            if depth == 0:
                buf = []
            else:
                buf.append(ch)
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
            if depth == 0:
                groups.append("".join(buf).strip())
            else:
                buf.append(ch)
        elif depth:
            buf.append(ch)
        else:
            out.append(ch)
    return re.sub(r'\s+', ' ', "".join(out)).strip(), groups


def parse_treatise_synonym(syn_text):
    """Parse the text after '= ' / '~ ' into the junior name and its data.

    Returns None for species-level names (binomina such as
    ``Graptolithus bryonoides HALL, 1858``), which a genus-level package
    cannot hold, and for homonym notes (a different taxon of the same name).  Otherwise a dict with name, author, year, detail,
    synonym_type and status ('questionable' for a leading '?').
    """
    text = syn_text.strip()
    status = "asserted"
    if text.startswith("?"):
        status = "questionable"
        text = text[1:].strip()

    m = re.match(r'^([A-Z][^\s(]*)\s*(?:\(([A-Z][a-z]+)\))?\s*(.*)$', text)
    if not m:
        return None
    name, subgenus, rest = m.group(1), m.group(2), m.group(3)
    # "Lyttonia (Digilia) DE GREGORIO, 1930" / "C. (Lobograptus) URBANEK, 1958":
    # the junior name is the subgenus.
    if subgenus:
        name = subgenus
    name = name.rstrip(".,")

    first = re.match(r"^([a-z]+)\b(?!')", rest)  # d'ORBIGNY is an author
    if first and first.group(1) not in _NON_EPITHETS:
        return None  # binomen

    rest = re.sub(r'\[[^\]]*\]', '', rest).strip()  # editorial [..] remarks
    authority, details = _split_parens(rest)
    if any("homonym" in d.lower() for d in details):
        return None  # a different taxon that shares the name, not a synonym
    author, year = authority, ""
    ym = re.search(r'\b(\d{4}[a-z]?)\b', authority)
    if ym:
        year = ym.group(1)
        author = authority[:ym.start()].strip().rstrip(",").strip()
        tail = authority[ym.end():].strip().lstrip(",;").strip()
        if tail:
            details.append(tail)
    elif authority.startswith(("auctt", "auct")):
        details.insert(0, authority)
        author = ""
    detail = "; ".join(d for d in details if d)
    tm = _TYPE_RE.search(detail)
    return {
        "name": name,
        "author": author,
        "year": year,
        "detail": detail,
        "synonym_type": tm.group(0) if tm else "",
        "status": status,
    }


def insert_synonym(dst, syn, senior_id, senior_rank, ref_id, resolve_taxon,
                   taxon_index, new_taxa_cache):
    """Insert ``junior <predicate> senior`` and fill the junior's authorship."""
    junior_id = resolve_taxon(syn["name"], senior_rank, dst, taxon_index, new_taxa_cache)
    if junior_id == senior_id:
        return None
    if syn["author"] or syn["year"]:
        dst.execute("""
            UPDATE taxon SET author = COALESCE(NULLIF(author, ''), ?),
                             year = COALESCE(NULLIF(year, ''), ?)
            WHERE id = ? AND (author IS NULL OR author = '' OR year IS NULL OR year = '')
        """, (syn["author"], syn["year"], junior_id))
    dst.execute("""
        INSERT OR IGNORE INTO assertion
            (subject_taxon_id, predicate, object_taxon_id,
             reference_id, assertion_status, curation_confidence,
             synonym_type, notes)
        VALUES (?, ?, ?, ?, ?, 'high', ?, ?)
    """, (junior_id, syn["predicate"], senior_id, ref_id, syn["status"],
          syn["synonym_type"], syn["detail"]))
    return junior_id


def derive_junior_validity(dst):
    """Mark names that occur only as junior synonyms / variant spellings invalid.

    A name that some source still places in the classification (PLACED_IN as
    subject) stays valid: that source treats it as a valid taxon.
    Returns (n_marked_invalid, n_junior_but_placed).
    """
    cur = dst.execute("""
        UPDATE taxon SET is_valid = 0
        WHERE id IN (SELECT subject_taxon_id FROM assertion
                     WHERE predicate IN ('SYNONYM_OF', 'SPELLING_OF'))
          AND id NOT IN (SELECT subject_taxon_id FROM assertion
                         WHERE predicate = 'PLACED_IN')
          AND is_valid = 1
    """)
    marked = cur.rowcount
    placed = dst.execute("""
        SELECT COUNT(DISTINCT subject_taxon_id) FROM assertion
        WHERE predicate IN ('SYNONYM_OF', 'SPELLING_OF')
          AND subject_taxon_id IN (SELECT subject_taxon_id FROM assertion
                                   WHERE predicate = 'PLACED_IN')
    """).fetchone()[0]
    return marked, placed
