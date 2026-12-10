# -*- coding: utf-8 -*-
"""P1.5E-0R regression tests: solar geometry, track completeness, basin identity."""
from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.solar_geometry import (  # noqa: E402
    classify_daylight,
    solar_elevation_deg,
)


def load(name):
    return json.loads((V3 / name).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ solar geometry
def test_solar_geometry_matches_reference_values():
    # equinox, local solar noon on the equator -> sun almost overhead
    assert solar_elevation_deg(0, 0, datetime(2024, 3, 20, 12, 0, tzinfo=UTC)) == pytest.approx(89.6, abs=0.5)
    # June solstice on the tropic -> sun overhead
    assert solar_elevation_deg(23.4, 0, datetime(2024, 6, 21, 12, 0, tzinfo=UTC)) == pytest.approx(89.9, abs=0.5)
    # local solar midnight -> sun far below the horizon
    assert solar_elevation_deg(0, 0, datetime(2024, 3, 20, 0, 0, tzinfo=UTC)) == pytest.approx(-89.6, abs=0.5)


def test_daylight_thresholds_are_documented_and_exclusive():
    assert classify_daylight(89.0) == "day"
    assert classify_daylight(6.0) == "day"          # inclusive lower bound
    assert classify_daylight(5.9) == "twilight"
    assert classify_daylight(0.0) == "twilight"
    assert classify_daylight(-6.0) == "twilight"    # inclusive lower bound
    assert classify_daylight(-6.1) == "night"
    assert classify_daylight(-89.0) == "night"


def test_missing_solar_inputs_are_unknown_never_night():
    assert classify_daylight(None) == "unknown"
    from vayumarg.satellite.solar_geometry import daylight_from_coords
    assert daylight_from_coords(None, 80.0, datetime(2023, 5, 1, tzinfo=UTC)) == (None, "unknown")
    assert daylight_from_coords(13.0, None, datetime(2023, 5, 1, tzinfo=UTC)) == (None, "unknown")
    assert daylight_from_coords(13.0, 80.0, None) == (None, "unknown")


def test_naive_datetime_is_treated_as_utc():
    naive = datetime(2024, 3, 20, 12, 0)          # no tzinfo
    aware = datetime(2024, 3, 20, 12, 0, tzinfo=UTC)
    assert solar_elevation_deg(0, 0, naive) == pytest.approx(solar_elevation_deg(0, 0, aware))


# ------------------------------------------------------------------ track completeness
def test_tej_and_mocha_tracks_are_complete():
    nt = load("p15e_0_named_tracks.json")
    # the official 2023 RSMC report lists many more than the 4 / 7 previously extracted
    assert nt["TEJ"]["records"] >= 30, "TEJ track truncated"
    assert nt["MOCHA"]["records"] >= 35, "MOCHA track truncated"
    assert nt["TEJ"]["peak_wind_kt"] == 95.0, "TEJ authoritative peak is 95 kt"
    assert nt["MOCHA"]["peak_wind_kt"] == 115.0


def test_track_fixes_are_chronological_and_unique():
    nt = load("p15e_0_named_tracks.json")
    for name in ("TEJ", "MOCHA", "MAHA", "MEKUNU"):
        ts = [r["valid_utc"] for r in nt[name]["track"]]
        assert ts == sorted(ts), f"{name} not chronological"
        assert len(ts) == len(set(ts)), f"{name} has duplicate fix times"


# ------------------------------------------------------------------ basin identity
def test_kyarr_is_arabian_sea():
    ident = load("p15e_0r_storm_identity.json")
    assert ident["storms"]["KYARR"]["basin_official"] == "AS"
    assert ident["storms"]["KYARR"]["basin_from_track"] == "AS"
    assert ident["discrepancies"] == []


def test_held_out_basin_distribution_is_corrected():
    ident = load("p15e_0r_storm_identity.json")
    ho = ident["existing_population_basins"]["by_partition"]["held-out"]
    assert ho["raw"] == {"AS": 68, "BOB": 34}


def test_every_selected_storm_has_a_verified_basin():
    ident = load("p15e_0r_storm_identity.json")
    sel = load("p15e_0_candidate_granules.json")
    for name in sel["storms"]:
        assert ident["storms"][name]["basin_official"] in ("AS", "BOB")
        assert ident["storms"][name]["basin_from_track"] in ("AS", "BOB", "unknown")


# ------------------------------------------------------------------ manifest integrity
def test_manifest_records_carry_full_provenance():
    sel = load("p15e_0_candidate_granules.json")
    for storm, v in sel["storms"].items():
        for p in v["selected"]:
            assert p["gId"]
            assert p["identifier"].startswith("3RIMG_")
            assert p["identifier"].endswith("_L1C_SGP_V01R00.h5")
            assert p["utc"] and p["nearest_fix_utc"]
            assert p["daylight"] in ("day", "twilight", "night", "unknown")
            assert p["solar_elevation_deg"] is not None or p["daylight"] == "unknown"
            assert p["lifecycle_phase"] in ("early", "intensifying", "peak", "weakening")
            assert p["selection_reason"]
            assert v["product"] == "3RIMG_L1C_SGP" and v["satellite"] == "INSAT-3DR"


def test_provider_identifiers_are_unique_within_each_storm():
    sel = load("p15e_0_candidate_granules.json")
    for storm, v in sel["storms"].items():
        ids = [p["identifier"] for p in v["selected"]]
        assert len(ids) == len(set(ids)), f"{storm} has duplicate granules"


def test_cross_storm_shared_source_scenes_are_explicitly_flagged():
    sel = load("p15e_0_candidate_granules.json")
    ov = load("p15e_0r_overlap.json")
    ids = [p["identifier"] for v in sel["storms"].values() for p in v["selected"]]
    dupes = {i for i in ids if ids.count(i) > 1}
    # MAHA and BULBUL coexisted in Nov 2019; any shared granule must be documented
    assert dupes == {k for k in ov["cross_partition_duplicate_files"] if k in set(ids)}


def test_daylight_is_actually_varied_not_all_missing():
    sel = load("p15e_0_candidate_granules.json")
    classes = {p["daylight"] for v in sel["storms"].values() for p in v["selected"]}
    assert "day" in classes, "the all-night classification defect is not fixed"
    assert "night" in classes
    # unknown is permitted only where the best-track row carries no position
    for v in sel["storms"].values():
        for p in v["selected"]:
            if p["daylight"] == "unknown":
                assert p["solar_elevation_deg"] is None
                assert p["imd_lat"] is None and p["imd_lon"] is None


def test_source_scene_overlap_is_audited():
    ov = load("p15e_0r_overlap.json")
    assert ov["totals"]["unique_files"] > 0
    # same file may legitimately image two storms; it must never cross partitions
    assert isinstance(ov["cross_partition_duplicate_files"], dict)
