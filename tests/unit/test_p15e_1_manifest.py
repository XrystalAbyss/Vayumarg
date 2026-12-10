# -*- coding: utf-8 -*-
"""P1.5E-1 regression tests: frozen manifest, repairs, overlap and readiness."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))


def load(n):
    return json.loads((V3 / n).read_text(encoding="utf-8"))


def test_frozen_manifest_has_no_duplicate_source_scenes():
    m = load("p15e_1_frozen_manifest.json")
    ids = [p["identifier"] for v in m["storms"].values() for p in v["selected"]]
    assert len(ids) == 112
    assert len(set(ids)) == 112
    assert m["duplicate_identifiers"] == []


def test_exactly_four_replacements_with_reasons():
    m = load("p15e_1_frozen_manifest.json")
    assert len(m["changes"]) == 4
    for c in m["changes"]:
        assert c["reason"]
        assert c["added_gId"] and c["added_utc"] and c["added_nearest_fix_utc"]
        assert c["added_offset_minutes"] <= 180


def test_bulbul_no_longer_share_a_source_scene_with_maha():
    m = load("p15e_1_frozen_manifest.json")
    maha = {p["identifier"] for p in m["storms"]["MAHA"]["selected"]}
    bulbul = {p["identifier"] for p in m["storms"]["BULBUL"]["selected"]}
    assert not (maha & bulbul)


def test_no_selected_record_has_unknown_solar_geometry():
    m = load("p15e_1_frozen_manifest.json")
    for v in m["storms"].values():
        for p in v["selected"]:
            assert p["daylight"] in ("day", "twilight", "night"), p["identifier"]
            assert p["solar_elevation_deg"] is not None


def test_source_scene_overlap_audit_runs_clean():
    ov = load("p15e_0r_overlap.json")
    assert len(ov["cross_partition_shared_instants"]) == 0
    # the two MAHA/BULBUL shared granules are recorded, not hidden
    assert isinstance(ov["cross_partition_duplicate_files"], dict)


def test_every_manifest_record_carries_full_provenance():
    m = load("p15e_1_frozen_manifest.json")
    for v in m["storms"].values():
        for p in v["selected"]:
            for k in ("gId", "identifier", "utc", "nearest_fix_utc", "position_source",
                      "solar_elevation_deg", "daylight", "lifecycle_phase",
                      "imd_category", "selection_reason", "size_mb_estimate"):
                assert p.get(k) not in (None, ""), f"{p['identifier']} missing {k}"
            assert v["product"] == "3RIMG_L1C_SGP" and v["satellite"] == "INSAT-3DR"


def test_manifest_diff_is_recorded():
    d = load("p15e_1_manifest_diff.json")
    changed = {s for s, v in d["storms"].items() if v["added"] or v["removed"]}
    assert changed == {"BULBUL", "TEJ", "VAYU"}


def test_daylight_is_varied_across_the_manifest():
    m = load("p15e_1_frozen_manifest.json")
    c = Counter(p["daylight"] for v in m["storms"].values() for p in v["selected"])
    assert c["day"] > 0 and c["night"] > 0


def test_held_out_roles_are_unchanged():
    inv = load("p15e_1_inventory.json")
    assert sorted(inv["readiness"]["partitions"]["held-out"]["storms"]) == [
        "DANA", "GATI", "KYARR", "OCKHI", "TAUKTAE", "TITLI"]
    assert inv["readiness"]["model_training_authorized"] is False
    assert inv["readiness"]["production_models_frozen"] is True


def test_training_cohort_is_basin_balanced():
    inv = load("p15e_1_inventory.json")
    basins = inv["readiness"]["partitions"]["training"]["basins"]
    assert basins.get("AS", 0) > 0 and basins.get("BOB", 0) > 0


def test_population_denominators_are_consistent():
    inv = load("p15e_1_inventory.json")
    c = inv["combined"]
    assert c["valid_four_channel_crops"] + c["partial_or_rejected"] == c["raw_observation_records"]


def test_solar_geometry_module_is_importable_and_correct():
    from vayumarg.satellite.solar_geometry import classify_daylight, solar_elevation_deg
    from datetime import UTC, datetime
    assert classify_daylight(solar_elevation_deg(0, 0, datetime(2024, 3, 20, 12, tzinfo=UTC))) == "day"
    assert classify_daylight(solar_elevation_deg(0, 0, datetime(2024, 3, 20, 0, tzinfo=UTC))) == "night"
    assert classify_daylight(None) == "unknown"


def test_imd_categories_match_the_authoritative_scale():
    from vayumarg.satellite.imd_categories import imd_category_name
    assert imd_category_name(34) == "Cyclonic Storm"
    assert imd_category_name(48) == "Severe Cyclonic Storm"
    assert imd_category_name(64) == "Very Severe Cyclonic Storm"
    assert imd_category_name(90) == "Extremely Severe Cyclonic Storm"
    assert imd_category_name(120) == "Super Cyclonic Storm"


def test_range_resume_guard_is_still_enforced(tmp_path):
    subprocess = pytest.importorskip("subprocess")
    from unittest.mock import MagicMock, patch
    import vayumarg.ingestion.mosdac_client as mc
    captured = {}

    def fake_run(cmd, *a, **k):
        script = Path([c for c in cmd if str(c).endswith("mdapi.py")][0])
        captured["text"] = script.read_text(encoding="utf-8")
        proc = MagicMock(); proc.returncode = 0; proc.stdout = "Download Complete!"; proc.stderr = ""
        return proc

    with patch.object(subprocess, "run", fake_run),             patch.object(mc.MOSDACSearchClient, "search") as s:
        res = MagicMock(); res.total_results = 1; res.total_size_mb = 80.0
        res.entries = [MagicMock(record_id="1", identifier="3RIMG_24OCT2023_1215_L1C_SGP_V01R00.h5",
                                 file_size_mb=80.0)]
        s.return_value = res
        d = mc.SecureMOSDACDownloader()
        target = tmp_path / "dl"
        target.mkdir()
        try:
            d.execute_bounded_download(username="u", password="p", dataset_id="3RIMG_L1C_SGP",
                                       start_time="2024-01-01", end_time="2024-01-02",
                                       download_target_dir=target, granule_id="1")
        except Exception:
            pass
    assert "# Range-resume hardening" in captured["text"]
    assert "dest_script.write_text" in Path(
        REPO / "src/vayumarg/ingestion/mosdac_client.py").read_text(encoding="utf-8")
