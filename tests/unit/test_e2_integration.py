"""Gate 6: E2 Reliability & Integration Tests (CUDA/CPU, Missing/Invalid Inputs, Causal Scan End, Contracts)."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import h5py
import numpy as np
import pytest
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.api.server import app  # noqa: E402
from vayumarg.ml.experimental_e2 import ExperimentalSatelliteRunner, ExperimentalWindRunner  # noqa: E402


def test_experimental_satellite_cpu_and_invalid_inputs(tmp_path: Path) -> None:
    runner = ExperimentalSatelliteRunner(device="cpu")
    crop = REPO / "data/processed/satellite/crops/BIPARJOY_20230612_2358_MULTICHANNEL.h5"
    res = runner.predict_insat_crop("a1_resnet18_ir1", crop, ground_truth_jtwc_1min=85.0)
    assert res["device"] == "cpu"
    assert 10.0 <= res["predicted_wind_knots"] <= 170.0
    assert res["target_wind_convention"] == "1-min"

    # Missing checkpoint
    bad_runner = ExperimentalSatelliteRunner(device="cpu", candidates_dir=tmp_path)
    with pytest.raises(FileNotFoundError):
        bad_runner.predict_insat_crop("a1_resnet18_ir1", crop)

    # Invalid HDF5 (missing TIR1 channel)
    bad_h5 = tmp_path / "bad.h5"
    with h5py.File(bad_h5, "w") as f:
        f.create_dataset("WRONG_CH", data=np.zeros((201, 201), dtype=np.float32))
    with pytest.raises(ValueError):
        runner.predict_insat_crop("a1_resnet18_ir1", bad_h5)


def test_experimental_wind_cpu_agency_and_missing_history() -> None:
    runner = ExperimentalWindRunner(device="cpu")
    issue_dt = datetime(2023, 6, 13, 0, 0, tzinfo=UTC)

    # Incompatible agency
    bad_ag = runner.predict("imd_lgbm", [{"observation_time_utc": "2023-06-13T00:00:00Z", "latitude": 18.0, "longitude": 67.0, "wind_speed_knots": 85.0}], issue_dt, agency="JTWC")
    assert bad_ag["status"] == "INCOMPATIBLE_AGENCY_CONVENTION"

    # Missing historical wind
    no_w = runner.predict("imd_compact_gru", [{"observation_time_utc": "2023-06-13T00:00:00Z", "latitude": 18.0, "longitude": 67.0, "wind_speed_knots": None}], issue_dt, agency="IMD")
    assert no_w["status"] == "MISSING_WIND_HISTORY"


def test_api_real_replays_and_invalid_timestamp() -> None:
    client = TestClient(app)

    # Invalid forecast timestamp -> 400
    bad_ts = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": "not-a-timestamp",
        "model_id": "track_hybrid_residual",
    })
    assert bad_ts.status_code == 400

    # TAUKTAE missing satellite
    tauk = client.post("/api/replay/step", json={
        "storm_name": "TAUKTAE",
        "issue_time_utc": "2021-05-17T06:00:00Z",
        "model_id": "track_hybrid_residual",
    })
    assert tauk.status_code == 200
    assert tauk.json()["module_a"]["status"] == "NO_CAUSAL_SATELLITE_FRAME"
    assert tauk.json()["module_b"]["status"] == "SUCCESS"


def test_production_checkpoints_preserved_e2() -> None:
    reg = json.loads((REPO / "reports/consolidation/U2/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    for _mid, m in reg["models"].items():
        cp = REPO / m["checkpoint_path"]
        assert cp.is_file()
        assert hashlib.sha256(cp.read_bytes()).hexdigest() == m["trusted_sha256"]
