"""Taxon-name hygiene shared by the Treatise build_{taxon}_db.py scripts.

The scoda-engine taxon search convention (scoda-engine docs/TAXON_SEARCH.md)
requires that ``taxon.name`` holds the name only: no abbreviations ("P."),
brackets, trailing "?" or parser leftovers ("=", "scope:", "Cryptostomata.]").
OCR'd Treatise sources contain such lines; these helpers keep them out.
"""

import re

# Name rule from the search convention (Latin letters, spaces, . ( ) -).
NAME_RULE = re.compile(r'^[A-Za-zÀ-ÿĀ-žŠšŽž .()-]+$')

_YAML_LINE = re.compile(r'^(---\s*$|-\s+\w+:|[a-z_]+:(\s|$))')
_SUBGENUS_LINE = re.compile(r'^\??[A-Z][a-z]?\.\s*\(')
_PLACEHOLDER = re.compile(r'(?i)^u(n(c(e(r(t(a(i(n)?)?)?)?)?)?)?)?$')
_SINGLE_NAME = re.compile(r'^[A-Za-zÀ-ÿĀ-ž][A-Za-zÀ-ÿĀ-ž-]*$')

SKIPPED = []  # (name, reason) collected during a build, for the build log


def is_noise_line(stripped):
    """Header (YAML) remnants and OCR prose; never a taxon line.

    Taxon and rank lines start with a capital letter or '?'; synonym lines
    ('= X') are handled before this check.
    """
    if _YAML_LINE.match(stripped):
        return True
    return stripped[:1].islower()


def is_subgenus_line(stripped):
    """Abbreviated subgenus lines such as "P. (Equirostra) COOPER, 1951"."""
    return bool(_SUBGENUS_LINE.match(stripped))


def clean_taxon_name(name, has_explicit_rank):
    """Return (name, questionable) or (None, False) when the token is no name.

    - leading/trailing '?' is stripped and reported as questionable;
    - trailing punctuation ("INDET.", "Cryptostomata.]", "uncertain),") is cut;
    - truncated placeholders after a rank keyword ("Family Un", "Unce",
      "Suborder U") and compound headers ("Order and Family UNCERTAIN")
      become "Uncertain";
    - anything else that is not a single Latin word is rejected.
    """
    questionable = False
    raw = name
    name = name.strip()
    if name.startswith("?"):
        questionable = True
        name = name[1:]
    name = name.rstrip(".,;:)]}")
    if name.endswith("?"):
        questionable = True
        name = name[:-1].rstrip(".,;:)]}")
    if has_explicit_rank and (_PLACEHOLDER.match(name) or name.lower() == "and"):
        # "Superfamily and Family UNCERTAIN" -> placeholder at the first rank
        return "Uncertain", questionable
    if not _SINGLE_NAME.match(name):
        SKIPPED.append((raw, "not a single Latin word"))
        return None, False
    return name, questionable
