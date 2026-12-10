"""Named-first cyclone ordering and search ranking.

Guards the behaviour the owner asked for: officially named cyclones before
unnamed historical systems, alphabetical within named, deterministic tie-breaks,
and search that ranks exact matches ahead of partial ones without making
unnamed systems unfindable by SID.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vayumarg.services.storm_ordering import (  # noqa: E402
    is_unnamed,
    search_storms,
    sort_storms,
)


def storm(name: str, year: int, sid: str) -> dict:
    return {"canonical_name": name, "season_year": year, "canonical_sid": sid}


@pytest.mark.parametrize(
    "name,expected",
    [
        ("AMPHAN", False),
        ("Kyarr", False),
        ("UNNAMED", True),
        ("NOT_NAMED", True),
        ("NOT NAMED", True),
        ("UNKNOWN", True),
        ("", True),
        (None, True),
        ("UNNAMED_1980_1980284N09092", True),
        ("unnamed_1982_1982120N11083", True),
        ("KYAAR:KYARR", False),
    ],
)
def test_is_unnamed_classification(name, expected):
    assert is_unnamed(name) is expected


def test_named_sort_before_unnamed_and_alphabetical():
    rows = [
        storm("UNNAMED_1980_x", 1980, "1980284N09092"),
        storm("DANA", 2024, "2024295N15092"),
        storm("AMPHAN", 2020, "2020136N10088"),
        storm("BIPARJOY", 2023, "2023156N10067"),
    ]
    out = [r["canonical_name"] for r in sort_storms(rows)]
    assert out == ["AMPHAN", "BIPARJOY", "DANA", "UNNAMED_1980_x"]


def test_duplicate_names_newest_first_then_sid():
    rows = [
        storm("DANA", 2020, "B"),
        storm("DANA", 2024, "Z"),
        storm("DANA", 2024, "A"),
    ]
    out = [(r["season_year"], r["canonical_sid"]) for r in sort_storms(rows)]
    assert out == [(2024, "A"), (2024, "Z"), (2020, "B")]


def test_unnamed_after_named_ordered_by_year_then_sid():
    rows = [
        storm("AMPHAN", 2020, "2020136N10088"),
        storm("UNNAMED_1990_a", 1990, "1990010N01000"),
        storm("UNNAMED_2005_b", 2005, "2005002N02000"),
        storm("UNNAMED_2005_a", 2005, "2005001N01000"),
    ]
    out = [(r["canonical_name"], r["season_year"]) for r in sort_storms(rows)]
    assert out == [
        ("AMPHAN", 2020),
        ("UNNAMED_2005_a", 2005),
        ("UNNAMED_2005_b", 2005),
        ("UNNAMED_1990_a", 1990),
    ]


def test_search_exact_beats_prefix_and_partial():
    rows = [
        storm("ARDANA", 2019, "2019001N01000"),    # partial match
        storm("DANABAY", 2020, "2020001N01000"),   # prefix match
        storm("DANA", 2024, "2024295N15092"),     # exact match
    ]
    out = [r["canonical_name"] for r in search_storms(rows, "DANA")]
    assert out == ["DANA", "DANABAY", "ARDANA"]


def test_equal_relevance_named_first():
    # Both are prefix matches for "DAN", so the named one must lead.
    rows = [
        storm("UNNAMED_1980_x", 1980, "DANACE"),
        storm("DANISH", 2020, "2020001N01000"),
    ]
    out = [r["canonical_name"] for r in search_storms(rows, "DAN")]
    assert out == ["DANISH", "UNNAMED_1980_x"]


def test_search_exact_sid_match():
    rows = [
        storm("UNNAMED_1980_x", 1980, "1980284N09092"),
        storm("AMPHAN", 2020, "2020136N10088"),
    ]
    out = search_storms(rows, "1980284N09092")
    assert out[0]["canonical_sid"] == "1980284N09092"


def test_unnamed_remains_findable_by_year_and_sid():
    rows = [
        storm("AMPHAN", 2020, "2020136N10088"),
        storm("UNNAMED_1980_x", 1980, "1980284N09092"),
    ]
    by_year = search_storms(rows, "1980")
    assert by_year[0]["canonical_sid"] == "1980284N09092"
    by_sid = search_storms(rows, "1980284N09092")
    assert by_sid[0]["canonical_sid"] == "1980284N09092"


def test_ranking_is_global_before_pagination():
    rows = [storm(f"STORM_{i:03d}", 2000 + (i % 20), f"20{i:02d}001N01000") for i in range(500)]
    out = search_storms(rows, "STORM_499")
    assert out[0]["canonical_name"] == "STORM_499"
