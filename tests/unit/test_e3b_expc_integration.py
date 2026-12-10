"""Focused E3B unit & API tests for ExpC experimental integration and checkpoint integrity."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import h5py
import numpy as np
from fastapi.testclient import TestClient

from vayumarg.api.app import app
from vayumarg.ml.experimental_e2 import EXPC_MODEL_ID, ExperimentalSatelliteRunner

REPO = Path(__file__).resolve().parents[2]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def test_e3b_health_version_and_scope() -> None:
    with TestClient(app) as client:
        r = client.get("/v1/health")
        assert r.status_code == 200
        j = r.json()
        assert j["version"] == "4.0.0"
        assert j["satellite_crops_scope"] == "DEMO_AND_REPLAY_SHOWCASE_INVENTORY"
        assert EXPC_MODEL_ID in j["modules"]["module_a"]["registered_experimental_models"]


def test_e3b_expc_live_contract_and_unknown_model_rejection() -> None:
    with TestClient(app) as client:
        # 1. Genuine L1C_SGP development crop succeeds
        r = client.post("/v1/analysis", json={
            "storm_identifier": "ASANI",
            "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
            "model_id": EXPC_MODEL_ID,
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2022-05-08T06:30:00Z",
        })
        assert r.status_code == 200
        j = r.json()
        assert j["requested_model_id"] == EXPC_MODEL_ID
        assert j["executed_model_id"] == EXPC_MODEL_ID
        assert j["model_status"] == "EXPERIMENTAL_CANDIDATE"
        assert j["product_level"] == "L1C_SGP"
        assert j["ensemble_method"] == "arithmetic_mean_3_seeds"
        assert len(j["checkpoint_sha256s"]) == 3
        assert j["wind_convention"] == "JTWC_1min"
        assert j["wind_averaging_period"] == "1-min"
        assert j["confidence_interval_status"] == "UNAVAILABLE_UNCALIBRATED"
        assert j["availability_status"] == "RETROSPECTIVE_HINDCAST"

        # 2. L1B_STD demonstration crop fails closed for ExpC with 422 INCOMPATIBLE_INPUT
        r_l1b = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "model_id": EXPC_MODEL_ID,
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        })
        assert r_l1b.status_code == 422
        assert r_l1b.json()["detail"]["status"] == "INCOMPATIBLE_INPUT"

        # 3. Unknown model ID rejected
        r_unk = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "nonexistent_model_xyz",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        })
        assert r_unk.status_code == 422
        assert r_unk.json()["detail"]["status"] == "UNKNOWN_MODEL_ID"


def test_e3b_incompatible_input_rejected(tmp_path: Path) -> None:
    bad_h5 = tmp_path / "bad_dn.h5"
    with h5py.File(bad_h5, "w") as hf:
        # Raw 10-bit DN counts (> 360 K) instead of calibrated Kelvin
        hf.create_dataset("coregistered/TIR-1", data=np.full((201, 201), 700.0, dtype=np.float32))
        hf.create_dataset("coregistered/WV", data=np.full((201, 201), 240.0, dtype=np.float32))
    runner = ExperimentalSatelliteRunner(device="cpu")
    try:
        runner.predict_insat_crop(EXPC_MODEL_ID, bad_h5)
        raise AssertionError("Expected IncompatibleSatelliteInputError")
    except ValueError as exc:
        assert "INCOMPATIBLE_INPUT" in str(exc)

    # >25% zero-value WV pixels must also be rejected as INCOMPATIBLE_INPUT
    bad_wv_h5 = tmp_path / "bad_wv.h5"
    with h5py.File(bad_wv_h5, "w") as hf:
        hf.create_dataset("coregistered/TIR-1", data=np.full((201, 201), 240.0, dtype=np.float32))
        wv_arr = np.full((201, 201), 235.0, dtype=np.float32)
        wv_arr[:100, :] = 0.0
        hf.create_dataset("coregistered/WV", data=wv_arr)
    try:
        runner.predict_insat_crop(EXPC_MODEL_ID, bad_wv_h5)
        raise AssertionError("Expected IncompatibleSatelliteInputError for >25% invalid WV")
    except ValueError as exc:
        assert "INCOMPATIBLE_INPUT" in str(exc)


def test_e3b_checkpoints_unchanged() -> None:
    reg = json.loads((REPO / "reports/consolidation/U2/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    for item in reg["models"].values():
        fp = REPO / item["checkpoint_path"].replace("\\", "/")
        assert _sha256(fp) == item["trusted_sha256"]

    selected = json.loads((REPO / "reports/evaluation_sprint/M4B/SELECTED_CANDIDATES.json").read_text(encoding="utf-8"))
    for mdata in selected["selected"].values():
        for s in mdata["finalist_seeds"]:
            assert _sha256(REPO / s["checkpoint"]) == s["checkpoint_sha256"]

    ancestry = json.loads((REPO / "reports/evaluation_sprint/M4B/MODEL_ANCESTRY.json").read_text(encoding="utf-8"))
    assert _sha256(REPO / "models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt") == ancestry["m3_parent_checkpoints"]["m3_a3_resnet18_ir1_wv_seed42"]
