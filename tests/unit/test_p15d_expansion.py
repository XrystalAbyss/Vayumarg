# -*- coding: utf-8 -*-
"""P1.5D Stage 8 - tests for label-timing classification and expansion selection.

Small deterministic fixtures only; the archive is not re-processed.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
import sys  # noqa: E402

sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from vayumarg.satellite.insat_l1c import (  # noqa: E402
    LABEL_EXACT,
    LABEL_INTERPOLATED,
    LABEL_MISSING,
    LABEL_NEARBY,
    classify_label,
    label_timing_bin,
)

try:
    from p15d_select import select_lifecycle
except ImportError:  # script not importable as a module in some runners
    select_lifecycle = None


# --------------------------------------------------------------------------
# label offset bins
# --------------------------------------------------------------------------
@pytest.mark.parametrize(
    "dt_seconds, expected",
    [
        (0.0, "0-30min"),
        (30 * 60.0, "0-30min"),
        (30 * 60.0 + 1, "30-90min"),
        (90 * 60.0, "30-90min"),
        (90 * 60.0 + 1, "90-180min"),
        (180 * 60.0, "90-180min"),
        (180 * 60.0 + 1, ">180min"),
        (6 * 3600.0, ">180min"),
    ],
)
def test_label_timing_bin_boundaries(dt_seconds, expected):
    assert label_timing_bin(dt_seconds) == expected


def test_classify_label_requires_zero_offset_for_exact():
    assert classify_label(0.0, "direct", 40.0) == LABEL_EXACT
    assert classify_label(6.0, "direct", 40.0) != LABEL_EXACT


def test_classify_label_qualifies_nearby_observed():
    cls = classify_label(62.5 * 60.0, "direct", 40.0)
    assert cls == f"{LABEL_NEARBY}_30-90min"


def test_classify_label_interpolation_and_missing():
    assert classify_label(120 * 60.0, "linear_interpolation", None) == LABEL_INTERPOLATED
    assert classify_label(0.0, "direct", None) == LABEL_MISSING


def test_frozen_p15c_labels_contain_no_exact_time_matches():
    qa = json.loads((REPO / "reports/v3/p15d_label_timing_qa.json").read_text(encoding="utf-8"))
    assert qa["summary"]["exact_time_matches"] == 0
    assert qa["summary"]["records"] == 60
    assert set(qa["summary"]["offset_bin_counts"]) <= {"0-30min", "30-90min", "90-180min", ">180min"}
    # every frozen label is a nearby original fix, never an interpolated value
    assert all(r["method"] == "direct" for r in qa["records"])


# --------------------------------------------------------------------------
# lifecycle selection determinism
# --------------------------------------------------------------------------
def _candidates():
    base = datetime(2021, 5, 14, tzinfo=UTC)
    out = []
    for i in range(60):
        t = base + timedelta(hours=3 * i)
        out.append(
            {
                "identifier": f"g{i:03d}",
                "acquisition_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "imd_wind_kt_3min": 25.0 + i,
            }
        )
    return out, base, base + timedelta(hours=3 * 59)


@pytest.mark.skipif(select_lifecycle is None, reason="selection helper not importable")
def test_lifecycle_selection_is_deterministic_and_distinct():
    cands, t0, t1 = _candidates()
    a = select_lifecycle(cands, t0, t1, 14)
    b = select_lifecycle(list(cands), t0, t1, 14)
    assert [x["identifier"] for x in a] == [x["identifier"] for x in b]
    assert len(a) == 14
    assert len({x["identifier"] for x in a}) == 14
    # spread across the whole lifecycle, not clustered
    hours = [
        (datetime.strptime(x["acquisition_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC) - t0).total_seconds()
        / 3600
        for x in a
    ]
    assert hours[0] < 6 and hours[-1] > 3 * 59 - 6


# --------------------------------------------------------------------------
# partition integrity
# --------------------------------------------------------------------------
def test_partition_is_storm_disjoint_and_preserves_preregistered_roles():
    p = REPO / "reports/v3/p15d_partition_manifest.json"
    if not p.is_file():
        pytest.skip("partition manifest not generated yet")
    pm = json.loads(p.read_text(encoding="utf-8"))
    assert pm["storm_disjointness_conflicts"] == []
    roles = {r["storm"]: r["proposed_role"] for r in pm["storms"]}
    for storm in ("OCKHI", "TITLI", "KYARR"):
        assert roles[storm] == "candidate_test"
    for storm in ("FANI", "AMPHAN", "BIPARJOY", "REMAL"):
        assert roles[storm] == "development_only"


def test_candidate_manifest_pairs_every_selection_with_a_track_time():
    m = REPO / "reports/v3/p15d_candidate_granule_manifest.json"
    if not m.is_file():
        pytest.skip("candidate manifest not generated yet")
    man = json.loads(m.read_text(encoding="utf-8"))
    assert man["product_dataset_id"] == "3RIMG_L1C_SGP"
    for storm, info in man["storms"].items():
        for g in info.get("selected", []):
            assert g["nearest_imd_valid_utc"]
            assert g["offset_minutes"] <= 180.0
            assert g["imd_wind_kt_3min"] is not None
            assert g["gId"] and g["identifier"] and g["acquisition_utc"]
