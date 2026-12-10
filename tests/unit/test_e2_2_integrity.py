"""Phase E2.2 — Scientific Integrity, Wind Provenance, Model Selection & Causality Tests."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.api.server import app  # noqa: E402
from vayumarg.ml.experimental_e2 import ExperimentalWindRunner  # noqa: E402
from vayumarg.module_a.contracts import ModuleAInferenceRequest  # noqa: E402
from vayumarg.module_a.service import ModuleAInferenceService  # noqa: E402
from vayumarg.services.cyclone_service import load_storm_from_ibtracs_csv  # noqa: E402


def _make_obs(t: str, w: float, ag: str, col: str, avg: str, subbasin: str = "BB") -> dict:
    return {
        "observation_time_utc": t,
        "latitude": 16.0,
        "longitude": 85.0,
        "wind_speed_knots": w,
        "source_agency": ag,
        "source_column": col,
        "wind_averaging_period": avg,
        "subbasin": subbasin,
    }


def test_gate1_wind_provenance_enforcement() -> None:
    runner = ExperimentalWindRunner(device="cpu")
    issue_dt = datetime(2023, 6, 13, 0, 0, tzinfo=UTC)

    # A & E: Genuine NEWDELHI_WIND accepted and produces real LightGBM & GRU forecasts
    imd_hist = [
        _make_obs("2023-06-12T12:00:00Z", 75.0, "IMD", "NEWDELHI_WIND", "3-min", "AS"),
        _make_obs("2023-06-12T18:00:00Z", 80.0, "IMD", "NEWDELHI_WIND", "3-min", "AS"),
        _make_obs("2023-06-13T00:00:00Z", 85.0, "IMD", "NEWDELHI_WIND", "3-min", "AS"),
    ]
    for wid in ("imd_lgbm", "imd_compact_gru"):
        res = runner.predict(wid, imd_hist, issue_dt, agency="IMD")
        assert res["status"] == "SUCCESS"
        assert res["wind_averaging_convention"] == "3-min"
        assert len(res["horizons"]) == 3

    # B: USA_WIND presented as IMD rejected
    usa_hist = [_make_obs("2023-06-13T00:00:00Z", 85.0, "JTWC", "USA_WIND", "1-min", "AS")]
    res_b = runner.predict("imd_lgbm", usa_hist, issue_dt, agency="IMD")
    assert res_b["status"] == "INCOMPATIBLE_WIND_SOURCE"

    # C: Mixed WMO/USA + IMD history rejected
    mixed_hist = imd_hist + [_make_obs("2023-06-12T15:00:00Z", 82.0, "JTWC", "USA_WIND", "1-min", "AS")]
    res_c = runner.predict("imd_lgbm", mixed_hist, issue_dt, agency="IMD")
    assert res_c["status"] == "INCOMPATIBLE_WIND_SOURCE"

    # D: Missing provenance rejected
    unk_hist = [_make_obs("2023-06-13T00:00:00Z", 85.0, "UNKNOWN", "UNKNOWN", "unknown", "AS")]
    res_d = runner.predict("imd_compact_gru", unk_hist, issue_dt, agency="IMD")
    assert res_d["status"] == "INCOMPATIBLE_WIND_SOURCE"

    # F: Future observations ignored
    with_future = imd_hist + [_make_obs("2023-06-13T06:00:00Z", 130.0, "IMD", "NEWDELHI_WIND", "3-min", "AS")]
    res_f1 = runner.predict("imd_lgbm", imd_hist, issue_dt, agency="IMD")
    res_f2 = runner.predict("imd_lgbm", with_future, issue_dt, agency="IMD")
    assert res_f1["horizons"] == res_f2["horizons"]


def test_gate1_csv_loader_reads_newdelhi_wind() -> None:
    st = load_storm_from_ibtracs_csv("BIPARJOY")
    assert st is not None
    imd_rows = [o for o in st["observations"] if o.get("source_column") == "NEWDELHI_WIND"]
    assert len(imd_rows) > 0
    assert all(o["source_agency"] == "IMD" and o["wind_averaging_period"] == "3-min" for o in imd_rows)


def test_gate2_model_selection_and_attribution() -> None:
    client = TestClient(app)

    # Unknown track model -> 400
    r_bad = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:00:00Z",
        "model_id": "nonexistent_track_model",
    })
    assert r_bad.status_code == 400

    # Unknown wind model -> 422 (Literal validation)
    r_bad_w = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:00:00Z",
        "model_id": "track_hybrid_residual",
        "wind_model_id": "fake_wind_model",
    })
    assert r_bad_w.status_code == 422

    # Compare B1 vs B3 actual coordinates & wind_model_id forwarding
    r_b1 = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:00:00Z",
        "model_id": "constant_velocity_geodesic",
        "wind_model_id": "w0_persistence",
    }).json()
    r_b3 = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:00:00Z",
        "model_id": "track_hybrid_residual",
        "wind_model_id": "imd_lgbm",
    }).json()
    assert r_b3["module_b"]["requested_model_id"] == "track_hybrid_residual"
    assert r_b3["module_b"]["resolved_model_id"] == "hybrid_residual"
    assert r_b3["module_b"]["executed_model_id"] == "hybrid_residual"
    assert r_b3["module_b"]["checkpoint_sha256"] == "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"
    assert r_b3["module_b"]["requested_wind_model_id"] == "imd_lgbm"
    assert r_b3["module_b"]["executed_wind_model_id"] == "imd_lgbm"
    assert r_b1["module_b"]["forecast_points"][0]["predicted_latitude"] != r_b3["module_b"]["forecast_points"][0]["predicted_latitude"]


def test_gate3_and_gate4_satellite_metadata_and_no_scalar_conversion() -> None:
    svc = ModuleAInferenceService()
    req = ModuleAInferenceRequest(
        storm_id="BIPARJOY",
        observation_timestamp_utc="2023-06-12T23:58:00Z",
        asset_reference="BIPARJOY_20230612_2358_MULTICHANNEL.h5",
        channel="TIR-1",
    )
    resp = svc.run_inference(req)
    assert resp.imd_wind_equivalent_range_knots is None

    client = TestClient(app)
    a_resp = client.post("/v1/analysis", json={
        "storm_identifier": "BIPARJOY",
        "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
    }).json()
    assert a_resp["intensity"]["confidence_interval_knots"] is None
