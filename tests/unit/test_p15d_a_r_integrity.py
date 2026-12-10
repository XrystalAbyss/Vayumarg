# -*- coding: utf-8 -*-
"""P1.5D-A-R integrity regression tests.

Covers the acceptance gates: strict digest validity, ledger-to-file
reconciliation, corrected IMD categories, raw vs qualified populations,
storm-disjoint partition integrity, label time-offset classification and
historical-role immutability.

Byte-level SHA-256 recomputation is sampled here; the full 172-file recompute
lives in reports/v3/p15d_a_r_hash_audit.json.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from vayumarg.data.resolver import DataResolver

REPO = Path(__file__).resolve().parents[2]
_RESOLVER = DataResolver(repo_root=REPO)
V3 = REPO / "reports/v3"
RAW_A = "data/raw/satellite/insat/p15d_a"
RAW_B = "data/raw/satellite/insat/p15b"
HEX64 = re.compile(r"^[0-9a-f]{64}$")

LEDGERS = {
    "p15d_a": (V3 / "p15d_a_verification.json", RAW_A),
    "p15b": (V3 / "p15b_verification.json", RAW_B),
}


def _resolve_raw(raw_rel: str, identifier: str) -> Path:
    return _RESOLVER.resolve(f"{raw_rel}/{identifier}", verify_hash=False, allow_remote=False)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(ledger: Path):
    d = _load(ledger)
    return d["rows"] if "rows" in d else d["files"]


# ---------------------------------------------------------------- digest validity
@pytest.mark.parametrize("key", list(LEDGERS))
def test_every_stored_digest_is_64_hex(key):
    rows = _rows(LEDGERS[key][0])
    assert rows, "ledger is empty"
    for r in rows:
        assert HEX64.match(r.get("sha256", "")), f"{r['identifier']}: malformed digest"


def test_no_digest_contains_non_hexadecimal_characters():
    """Guard the reported corruption: no 'O', 'I', 'l', spaces or truncation."""
    for key, (ledger, _) in LEDGERS.items():
        for r in _rows(ledger):
            d = r.get("sha256", "")
            assert len(d) == 64, f"{key}:{r['identifier']} length {len(d)}"
            assert set(d) <= set("0123456789abcdef"), f"{key}:{r['identifier']} non-hex"


# ------------------------------------------------------- ledger-to-file reconciliation
@pytest.mark.parametrize("key", list(LEDGERS))
def test_every_ledger_entry_exists_with_matching_size(key):
    _, raw = LEDGERS[key]
    for r in _rows(LEDGERS[key][0]):
        p = _resolve_raw(raw, r["identifier"])
        assert p.is_file(), f"missing {r['identifier']}"
        recorded = r.get("actual_size", r.get("size"))
        assert p.stat().st_size == recorded, f"size drift {r['identifier']}"


@pytest.mark.parametrize("key", list(LEDGERS))
def test_sampled_digests_match_bytes(key):
    _, raw = LEDGERS[key]
    rows = _rows(LEDGERS[key][0])
    sample = rows[:: max(1, len(rows) // 8)][:8]
    for r in sample:
        h = hashlib.sha256()
        with _resolve_raw(raw, r["identifier"]).open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        assert h.hexdigest() == r["sha256"], f"byte mismatch {r['identifier']}"


def test_hash_audit_records_zero_problems():
    audit = _load(V3 / "p15d_a_r_hash_audit.json")
    assert audit["total_problems"] == 0
    assert audit["total_verified"] == 172


# ------------------------------------------------------------- population counts
def test_raw_and_qualified_populations_are_distinct():
    inv = _load(V3 / "p15d_a_combined_inventory.json")
    c = inv["combined"]
    assert c["total_observations"] == 172          # raw
    assert c["four_channel_valid"] == 166          # qualified
    assert c["status_counts"]["PARTIAL_CHANNEL"] == 6
    assert c["independent_cyclones"] == 11
    assert c["by_source"] == {"P1.5B": 60, "P1.5D-A": 112}


def test_partial_crops_are_exactly_six_with_reasons():
    partials = []
    for name in ("p15c_granule_quality_ledger.json", "p15d_a_granule_quality_ledger.json"):
        partials += [r for r in _load(V3 / name) if not r.get("four_channel_ok")]
    assert len(partials) == 6
    for r in partials:
        assert r.get("reasons"), f"{r['identifier']} has no rejection reason"


# ------------------------------------------------------- partition integrity
def test_storm_partition_is_disjoint_and_roles_immutable():
    prov = _load(V3 / "p15d_a_provenance_freeze.json")
    roles = {s["storm"]: s["historical_role"] for s in prov["storms"]}
    assert roles["HAMOON"] == roles["MIDHILI"] == roles["FENGAL"] == "candidate_train"
    assert roles["NIVAR"] == roles["MANDOUS"] == "candidate_val"
    held = {"TAUKTAE", "GATI", "DANA", "OCKHI", "TITLI", "KYARR"}
    assert all(roles[s] == "candidate_test" for s in held)
    assert all(roles[s] == "development_only" for s in ("FANI", "AMPHAN", "BIPARJOY", "REMAL"))
    assert all(s["historical_role_mutable"] is False for s in prov["storms"])
    assert prov["partition_status"] == "NOT_APPROVED_FOR_MODEL_TRAINING"


def test_partition_qualified_counts_match_ledgers():
    inv = _load(V3 / "p15d_a_combined_inventory.json")
    g = inv["severe_intensity_by_historical_group"]
    assert g["candidate_train"]["valid_four_channel"] == 40
    assert g["candidate_train"]["observations"] == 42
    assert g["candidate_val"]["valid_four_channel"] == 27
    assert g["candidate_test"]["valid_four_channel"] == 99


def test_training_cohort_has_no_extremely_severe_examples():
    inv = _load(V3 / "p15d_a_combined_inventory.json")
    t = inv["training_readiness"]
    assert t["train_group"]["obs_ge_90kt_extremely_severe_cs"] == 0
    assert t["train_group"]["per_image_wind_max_kt"] == 65.0
    assert t["train_group"]["obs_ge_48kt_severe_cs"] > 0      # severe IS reached
    assert t["held_out_group"]["obs_ge_120kt_super_cs"] == 15
    assert t["held_out_group"]["per_image_wind_max_kt"] == 130.0


# ------------------------------------------------------- label timing
def test_new_labels_are_direct_nearest_fixes_not_interpolated():
    rows = _load(V3 / "p15d_a_besttrack_labels.json")
    assert len(rows) == 112
    for r in rows:
        imd = r["imd_primary"]
        assert imd["directly_observed"] is True
        assert imd["intensity_method"] == "direct"
        assert imd["position_method"] == "direct"
        assert imd["intensity_offset_seconds"] is not None
        assert imd["position_offset_seconds"] is not None
        assert imd["position_match_method"] == "direct"
        assert imd["intensity_match_method"] == "direct"
        assert imd["imd_record_key"]
        assert imd["dt_seconds"] > 0        # none are exact-time
        assert r["jtwc_usa_secondary"]["status"] == "not_used_as_label"


def test_position_and_intensity_offsets_are_separate_fields():
    rows = _load(V3 / "p15d_a_besttrack_labels.json")
    assert all("position_offset_seconds" in r["imd_primary"] for r in rows)
    assert all("intensity_offset_seconds" in r["imd_primary"] for r in rows)
    assert all("imd_record_key" in r["imd_primary"] for r in rows)


def test_original_imd_wind_values_are_preserved():
    rows = _load(V3 / "p15d_a_besttrack_labels.json")
    assert all(r["imd_primary"]["wind_kt_imd_3min"] is not None for r in rows)
    assert all(r["imd_primary"]["wind_averaging"] == "3-minute sustained" for r in rows)
