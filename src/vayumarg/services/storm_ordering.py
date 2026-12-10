"""Reusable cyclone ordering and search ranking.

One definition shared by the backend API, the header picker, the Atlas and the
Cyclone Explorer so every selector orders identically:

* officially named cyclones first, alphabetically A-Z;
* duplicate names by year (newest first), then stable storm ID;
* unnamed historical systems afterwards, by year (newest first), then SID.

Search ranks exact name/SID matches ahead of name-prefix matches ahead of
other partial matches, with named storms still first inside each relevance
band. Unnamed systems remain findable by SID.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

# Source-specific placeholders that mean "no name was assigned". Anything here
# is an unnamed historical system, never a genuine cyclone name.
UNNAMED_TOKENS = {"UNNAMED", "NOT_NAMED", "NOT NAMED", "UNKNOWN", "NAMELESS", ""}

_UNNAMED_PREFIX = re.compile(r"^UNNAMED[_\s:-]*", re.IGNORECASE)


def is_unnamed(name: str | None) -> bool:
    """True when a source name carries no official cyclone name."""
    if name is None:
        return True
    key = str(name).strip().upper()
    if key in UNNAMED_TOKENS:
        return True
    # Generated identifiers such as UNNAMED_1980_1980284N09092.
    return bool(_UNNAMED_PREFIX.match(key))


def _year(storm: dict[str, Any]) -> int:
    try:
        return int(storm.get("season_year") or 0)
    except (TypeError, ValueError):
        return 0


def _sid(storm: dict[str, Any]) -> str:
    return str(storm.get("canonical_sid") or storm.get("storm_sid") or storm.get("storm_id") or "")


def sort_key(storm: dict[str, Any]) -> tuple:
    """Deterministic named-first ordering key."""
    name = storm.get("canonical_name") or ""
    unnamed = is_unnamed(name)
    return (
        1 if unnamed else 0,
        "" if unnamed else str(name).upper(),
        -_year(storm),
        _sid(storm),
    )


def sort_storms(storms: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(storms, key=sort_key)


def _relevance(storm: dict[str, Any], tokens: list[str]) -> int:
    """Lower is better. 0 = exact, 1 = prefix, 2 = partial, 9 = no match."""
    name = str(storm.get("canonical_name") or "").upper()
    sid = _sid(storm).upper()
    year = str(_year(storm))

    for tok in tokens:
        if not tok:
            continue
        if tok == name or tok == sid:
            return 0
    for tok in tokens:
        if tok and (name.startswith(tok) or sid.startswith(tok)):
            return 1
    for tok in tokens:
        if not tok:
            continue
        if tok in name or tok in sid or tok == year:
            return 2
    return 9


def search_rank(storm: dict[str, Any], query: str | None) -> tuple:
    """Search ordering: relevance band, then named first, then the base sort."""
    tokens = [t for t in str(query or "").upper().split() if t]
    if not tokens:
        return sort_key(storm)
    return (
        _relevance(storm, tokens),
        1 if is_unnamed(storm.get("canonical_name")) else 0,
        "" if is_unnamed(storm.get("canonical_name")) else str(storm.get("canonical_name") or "").upper(),
        -_year(storm),
        _sid(storm),
    )


def search_storms(storms: Iterable[dict[str, Any]], query: str | None) -> list[dict[str, Any]]:
    """Rank globally before any pagination is applied."""
    rows = list(storms)
    tokens = [t for t in str(query or "").upper().split() if t]
    if not tokens:
        return sort_storms(rows)
    return sorted(rows, key=lambda s: search_rank(s, query))
