"""P1.5B pilot manifest and storage budget acceptance tests."""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
MANIFEST = BASE / "data/manifests/p15b_download_manifest.json"
DEDUP = BASE / "reports/v3/p15b_evidence/pilot_dedup_analysis.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_manifest_is_planning_only_and_download_not_authorized():
    m = _load(MANIFEST)
    assert m["status"] == "PLANNING_ONLY_NOT_AUTHORIZED_FOR_DOWNLOAD"
    assert m["approved_scope"]["download_authorized"] is False
    assert m["safety"]["no_download_before_final_manifest_authorization"] is True
    assert m["safety"]["no_credentials_in_repository"] is True
    assert m["safety"]["do_not_download_full_ten_storm_archive"] is True
    for section in ("first_validation_batch", "full_three_storm_pilot"):
        assert all(r["download_authorized"] is False for r in m[section]["records"])
        assert all(r["downloaded"] is False for r in m[section]["records"])


def test_first_batch_is_two_to_five_gb_and_balanced():
    m = _load(MANIFEST)
    fb = m["first_validation_batch"]
    assert fb["file_count"] == 60
    assert 2.0 <= fb["actual_size_gb"] <= 5.0
    assert fb["per_storm"] == {"OCKHI": 20, "TITLI": 20, "KYARR": 20}
    assert all(r["provider_size_mb"] is not None for r in fb["records"])
    assert len({r["identifier"] for r in fb["records"]}) == 60
    assert len({r["acquisition_utc"] for r in fb["records"]}) == 60


def test_full_pilot_size_matches_provider_total():
    m = _load(MANIFEST)
    fp = m["full_three_storm_pilot"]
    assert fp["file_count"] == 1599
    assert fp["provider_total_size_mb"] == 68152.0
    assert fp["provider_total_size_gb"] == 66.55


def test_deduplication_found_no_collisions():
    d = _load(DEDUP)
    total = sum(v["catalog_total_results"] for v in d["storms"].values())
    unique_ids = sum(v["unique_granule_identities"] for v in d["storms"].values())
    unique_times = sum(v["unique_acquisition_utc"] for v in d["storms"].values())
    assert total == unique_ids == unique_times == 1599
    assert all(not v["identity_duplicates"] for v in d["storms"].values())
    assert all(not v["acquisition_utc_collisions"] for v in d["storms"].values())


def test_storage_budget_preserves_reserve():
    m = _load(MANIFEST)
    sb = m["storage_budget"]
    assert sb["owner_reported_free_space_gb"] == 150.0
    assert sb["required_free_reserve_gb"] == 40.0
    assert sb["projected_free_after_first_batch_gb"] >= sb["required_free_reserve_gb"]
    assert sb["projected_free_after_full_pilot_gb"] >= sb["required_free_reserve_gb"]
    assert sb["projected_free_after_full_pilot_gb"] == 73.45


def test_manifest_scope_is_three_approved_storms_only():
    m = _load(MANIFEST)
    assert m["approved_scope"]["storms"] == ["OCKHI", "TITLI", "KYARR"]
    names = {r["storm_name"] for r in m["full_three_storm_pilot"]["records"]}
    assert names == {"OCKHI", "TITLI", "KYARR"}
    assert m["product"]["dataset_id"] == "3RIMG_L1C_SGP"
