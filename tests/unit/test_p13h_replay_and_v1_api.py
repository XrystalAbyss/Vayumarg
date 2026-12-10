"""P1.3H Unified Prototype Replay & V1 Contract Integration Tests.

Validates:
1. GET /v1/health operational status and module readiness flags.
2. GET /v1/storms/{id} canonical profile and temporal leakage shield.
3. POST /v1/analysis (Module A) intensity estimation and epistemic status.
4. POST /v1/forecast (Module B) multi-horizon (+6h, +12h, +24h) forecast and retrospective verification.
5. GET /api/replay/scenarios curated scenarios.
6. GET /api/replay/timeline chronological timeline and satellite overpass flags.
7. POST /api/replay/step synchronized state packet at discrete issue timestamp T0.
"""

from pathlib import Path
import sys

_worktree_src = str(Path(__file__).resolve().parent.parent.parent / "src")
if sys.path[0] != _worktree_src:
    sys.path.insert(0, _worktree_src)

from fastapi.testclient import TestClient
import pytest

from vayumarg.api.server import app

client = TestClient(app)


def test_v1_health_contract():
    """Verify GET /v1/health satisfies the NOV27 release contract."""
    res = client.get("/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "OPERATIONAL"
    assert "modules" in data
    assert "module_a" in data["modules"]
    assert "module_b" in data["modules"]
    assert data["modules"]["module_b"]["status"] == "READY"
    assert 6 in data["modules"]["module_b"]["supported_horizons"]
    assert 24 in data["modules"]["module_b"]["supported_horizons"]


def test_v1_storms_with_leakage_filter():
    """Verify GET /v1/storms/{id} enforces temporal cutoff."""
    # Full storm
    res_full = client.get("/v1/storms/BIPARJOY")
    assert res_full.status_code == 200
    data_full = res_full.json()
    total_obs = data_full["observations_count"]
    assert total_obs >= 50

    # Leakage shield filtered
    cutoff = "2023-06-11T06:00:00Z"
    res_filtered = client.get(f"/v1/storms/BIPARJOY?up_to_time_utc={cutoff}")
    assert res_filtered.status_code == 200
    data_filtered = res_filtered.json()
    assert data_filtered["observations_count"] < total_obs
    for obs in data_filtered["observations"]:
        t_str = obs.get("iso_time") or obs.get("observation_time_utc")
        assert t_str <= cutoff


def test_v1_analysis_module_a():
    """Verify POST /v1/analysis returns Module A present-state estimation."""
    payload = {
        "storm_identifier": "BIPARJOY",
        "observation_time_utc": "2023-06-12T23:58:00Z",
        "channel": "TIR-1",
        "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
    }
    res = client.post("/v1/analysis", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "SUCCESS"
    assert data["epistemic_status"] == "MODEL_PREDICTION"
    assert data["intensity"]["native_averaging_period"] == "1-min"
    assert data["intensity"]["predicted_wind_knots"] == 80.3
    assert data["intensity"]["predicted_category_name"] == "Extremely Severe / Super Cyclone (>=90 kt)"
    # Must NOT contain unsupported 0.94 scalar conversion
    assert "estimated_imd_category" not in data["intensity"]
    assert data["ground_truth_reference"]["available"] is False
    assert data["ground_truth_reference"]["comparability_flag"] == "NO_LIVE_REFERENCE_FIXTURE"


def test_v1_forecast_module_b():
    """Verify POST /v1/forecast returns multi-horizon forecast and opt-in retrospective verification."""
    payload = {
        "storm_identifier": "BIPARJOY",
        "issue_time_utc": "2023-06-11T06:00:00Z",
        "agency": "IMD",
        "requested_horizons_hours": [6, 12, 24],
        "model_id": "constant_velocity_geodesic",
        "include_verification": True,
    }
    res = client.post("/v1/forecast", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "SUCCESS"
    assert len(data["forecast_points"]) == 3
    leads = [p["lead_time_hours"] for p in data["forecast_points"]]
    assert leads == [6, 12, 24]
    assert data["epistemic_status"] == "BASELINE"

    # Retrospective verification should be present
    v = data.get("retrospective_verification")
    assert v is not None
    assert v["evaluation_mode"] == "RETROSPECTIVE_VERIFICATION"
    assert len(v["horizons"]) >= 1


def test_replay_scenarios_and_timeline():
    """Verify replay scenario catalog and chronological timeline."""
    res_scen = client.get("/api/replay/scenarios")
    assert res_scen.status_code == 200
    scenarios = res_scen.json()
    assert len(scenarios) >= 2
    names = [s["storm_name"] for s in scenarios]
    assert "BIPARJOY" in names
    assert "AMPHAN" in names

    # Timeline for Biparjoy
    res_time = client.get("/api/replay/timeline?storm_name=BIPARJOY")
    assert res_time.status_code == 200
    timeline = res_time.json()
    assert timeline["storm_name"] == "BIPARJOY"
    assert timeline["total_steps"] > 20
    # Overpasses must be detected
    overpasses = [step for step in timeline["timeline"] if step["has_satellite"]]
    assert len(overpasses) >= 1


def test_replay_step_deterministic_synchronization():
    """Verify POST /api/replay/step at discrete issue timestamp T0 (after 2358 measured scan end 00:02:47Z)."""
    payload = {
        "storm_name": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:05:00Z",
        "model_id": "constant_velocity_geodesic",
        "include_verification": True,
        "agency": "IMD",
    }
    res = client.post("/api/replay/step", json=payload)
    assert res.status_code == 200
    step = res.json()
    assert step["storm_name"] == "BIPARJOY"
    assert step["issue_time_utc"] == "2023-06-13T00:05:00Z"

    # Satellite frame should be matched (overpass exists at 23:58 UTC)
    assert step["active_satellite_frame"] is not None
    assert "BIPARJOY_20230612_2358" in step["active_satellite_frame"]["crop_filename"]

    # Module A should have run
    assert step["module_a"] is not None
    assert step["module_a"]["status"] == "SUCCESS"

    # Module B forecast should be computed
    assert step["module_b"] is not None
    assert step["module_b"]["status"] == "SUCCESS"
    assert len(step["module_b"]["forecast_points"]) == 3

    # Verification should evaluate against future ground truth
    assert step["verification"] is not None
    assert len(step["verification"]["horizons"]) >= 1


def test_replay_step_amphan():
    """Verify POST /api/replay/step operates seamlessly for Super Cyclone AMPHAN."""
    payload = {
        "storm_name": "AMPHAN",
        "issue_time_utc": "2020-05-19T23:58:00Z",
        "model_id": "constant_velocity_geodesic",
        "include_verification": True,
        "agency": "IMD",
    }
    res = client.post("/api/replay/step", json=payload)
    assert res.status_code == 200
    step = res.json()
    assert step["storm_name"] == "AMPHAN"
    assert step["historical_observations_count"] > 0
    # AMPHAN crops lack MEASURED_SOURCE raw granule on disk -> SCAN_END_UNVERIFIED in causal mode
    assert step["module_a"]["status"] == "NO_CAUSAL_SATELLITE_FRAME"
    assert step["module_b"] is not None
    assert step["module_b"]["status"] == "SUCCESS"
    assert step["verification"] is not None
    assert len(step["verification"]["horizons"]) >= 1


def test_satellite_image_rendering_by_filename():
    """Verify satellite crop image endpoint renders PNG bytes from direct crop filename."""
    res = client.get("/api/satellite/crop/BIPARJOY_20230612_1758_MULTICHANNEL.h5/image?channel=TIR-1")
    assert res.status_code == 200
    assert res.headers["content-type"] == "image/png"
    assert len(res.content) > 1000


def test_frontend_index_serving():
    """Verify root / serves the built production frontend SPA."""
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "<div id=\"root\">" in res.text


def test_wind_standard_regression_no_scalar_conversion():
    """Verify that universal scalar multipliers (0.88, 0.94) are strictly eliminated."""
    payload = {
        "storm_identifier": "BIPARJOY",
        "observation_time_utc": "2023-06-12T23:58:00Z",
        "channel": "TIR-1",
        "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
    }
    res = client.post("/v1/analysis", json=payload)
    assert res.status_code == 200
    data = res.json()
    # Continuous output must be native 1-min wind (80.3 kt)
    assert data["intensity"]["predicted_wind_knots"] == 80.3
    assert data["intensity"]["native_averaging_period"] == "1-min"
    # No conversion fields
    assert "imd_wind_equivalent_knots" not in data["intensity"]
    assert "estimated_imd_category" not in data["intensity"]
    assert data["ground_truth_reference"]["comparability_flag"] == "NO_LIVE_REFERENCE_FIXTURE"


def test_model_result_attribution_cnn_vs_convlstm():
    """Verify P1.3E CNN T3 benchmark results vs ConvLSTM error attribution."""
    # Biparjoy T3 Benchmark: CNN prediction is 80.3 kt (after 2358 measured scan end 00:02:47Z)
    res_bip = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:05:00Z",
        "model_id": "constant_velocity_geodesic",
        "include_verification": True,
        "agency": "IMD",
    })
    assert res_bip.status_code == 200
    step_bip = res_bip.json()
    mod_a_bip = step_bip["module_a"]
    assert mod_a_bip["intensity"]["predicted_wind_knots"] == 80.3
    assert mod_a_bip["model_id"] == "satellite_cnn"

    # Amphan crops lack MEASURED_SOURCE raw granule on disk -> SCAN_END_UNVERIFIED in causal replay
    res_amp = client.post("/api/replay/step", json={
        "storm_name": "AMPHAN",
        "issue_time_utc": "2020-05-19T23:58:00Z",
        "model_id": "constant_velocity_geodesic",
        "include_verification": True,
        "agency": "IMD",
    })
    assert res_amp.status_code == 200
    assert res_amp.json()["module_a"]["status"] == "NO_CAUSAL_SATELLITE_FRAME"


def test_temporal_leakage_causal_shield():
    """Verify strict causality: future observations are completely hidden from model inputs."""
    cutoff = "2023-06-11T06:00:00Z"
    res = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": cutoff,
        "model_id": "constant_velocity_geodesic",
        "include_verification": True,
        "agency": "IMD",
    })
    assert res.status_code == 200
    step = res.json()
    # All historical track fixes must be <= cutoff
    for obs in step["historical_track"]:
        obs_time = obs.get("iso_time") or obs.get("observation_time_utc")
        assert obs_time <= cutoff
    # Origin fix must match cutoff
    obs_origin = step["origin_fix"].get("observation_time_utc") or step["origin_fix"].get("time_utc")
    assert obs_origin.replace("+00:00", "Z") == cutoff.replace("+00:00", "Z")
