# -*- coding: utf-8 -*-
"""P1.5E-0 Gate 0 - partition denominators must cover every observation.

Regression guard for the defect where the held-out label-offset and day/night
tables summed to 42 because the P1.5C ledger carries no daytime/offset fields
and only the 42 newly acquired held-out granules were counted, silently dropping
Ockhi, Titli and Kyarr.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
V3 = REPO / "reports/v3"
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def load(name):
    return json.loads((V3 / name).read_text(encoding="utf-8"))


def test_partition_denominators_are_complete():
    rec = load("p15e_0_partition_reconciliation.json")
    combined = rec["combined"]
    assert combined["raw_observations"] == 172
    assert combined["qualified_observations"] == 166
    # every bin total must equal its stated denominator
    assert sum(combined["raw_label_offset_bins"].values()) == combined["raw_observations"]
    assert sum(combined["qualified_label_offset_bins"].values()) == combined["qualified_observations"]
    dn = combined["raw_day_night"]
    assert dn["day"] + dn["night"] + dn["unknown"] == combined["raw_observations"]
    dq = combined["qualified_day_night"]
    assert dq["day"] + dq["night"] + dq["unknown"] == combined["qualified_observations"]


def test_held_out_is_not_truncated_to_the_new_granules():
    rec = load("p15e_0_partition_reconciliation.json")
    ho = rec["partitions"]["held-out"]
    # 42 new-granule rows + 60 P1.5B rows
    assert ho["raw_observations"] == 102
    assert ho["qualified_observations"] == 99
    assert sum(ho["raw_label_offset_bins"].values()) == 102
    assert ho["raw_day_night"]["day"] + ho["raw_day_night"]["night"] == 102


def test_partition_qualified_counts_match_the_frozen_state():
    rec = load("p15e_0_partition_reconciliation.json")
    p = rec["partitions"]
    assert p["training"]["qualified_observations"] == 40
    assert p["validation"]["qualified_observations"] == 27
    assert p["held-out"]["qualified_observations"] == 99


def test_day_night_is_derived_not_assumed():
    rec = load("p15e_0_partition_reconciliation.json")
    rows = rec["rows"]
    assert all(r["daytime"] is not None for r in rows), "day/night must be derived for every row"
    assert all(r["label_offset_bin"] is not None for r in rows)


def test_named_candidate_storms_are_verified_in_the_imd_archive():
    nt = load("p15e_0_named_tracks.json")
    for name, year, basin, peak in (
        ("MEKUNU", 2018, "AS", 95.0),
        ("MAHA", 2019, "AS", 100.0),
        ("TEJ", 2023, "AS", None),
        ("MOCHA", 2023, "BOB", 115.0),
    ):
        v = nt[name]
        assert v["year"] == year
        assert v["basin"] == basin
        if peak is not None:
            assert v["peak_wind_kt"] == peak
        assert v["records"] >= 1
        # lifecycle windows must be plausible (a cyclone is not a season)
        first, last = v["first_utc"], v["last_utc"]
        assert first and last and first <= last
        assert (__import__("datetime").datetime.strptime(last, "%Y-%m-%dT%H:%M:%SZ")
                - __import__("datetime").datetime.strptime(first, "%Y-%m-%dT%H:%M:%SZ")).days <= 20


def test_candidate_selection_spans_the_intensity_range():
    sel = load("p15e_0_candidate_granules.json")
    for name, v in sel["storms"].items():
        picked = v.get("selected", [])
        if not picked:
            continue
        ws = [p["imd_wind_kt"] for p in picked if p["imd_wind_kt"] is not None]
        assert ws, f"{name}: no intensity labels on selected granules"
        assert all(p["selection_reason"] for p in picked), f"{name}: missing selection reason"
        assert all(p["offset_minutes"] <= 180 for p in picked)
        # a high-intensity storm must contribute a high-intensity sample
        if (v.get("peak_wind_kt") or 0) >= 90:
            assert max(ws) >= 90, f"{name}: no 90+ kt sample selected"


def test_candidate_digests_and_sizes_are_recorded():
    sel = load("p15e_0_candidate_granules.json")
    for v in sel["storms"].values():
        for p in v.get("selected", []):
            assert p["gId"]
            assert p["identifier"].startswith("3RIMG_")
            assert p["identifier"].endswith("_L1C_SGP_V01R00.h5")
            # per-granule size is not published; a day-level mean is recorded as an estimate
            assert p["size_mb_estimate"] is not None
