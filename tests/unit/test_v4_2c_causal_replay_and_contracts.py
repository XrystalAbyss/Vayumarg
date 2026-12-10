"""Unit and Regression Tests for Phase V4.2C:
Causal Replay Repair, Strict Satellite Time-Leakage Shield, Wind Contract Closure,
and Unified Four-Route API Verification.
"""

from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient

from vayumarg.api.server import app as server_app
from vayumarg.api.app import app as app_app
from vayumarg.module_b.trajectory_engine import compute_all_model_trajectories


@pytest.fixture
def client():
    return TestClient(server_app)


def test_gate1_test_a_remal_1800_rejects_1802_future_frame(client):
    """Test A: REMAL issuance at 18:00:00Z must NOT use the 18:02:00Z frame."""
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "REMAL",
            "issue_time_utc": "2024-05-26T18:00:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["active_satellite_frame"] is None
    assert data["module_a"]["status"] == "NO_CAUSAL_SATELLITE_FRAME"
    assert data["module_a"]["causal_status"] == "FUTURE_FRAME_REJECTED"
    assert len(data["module_a"]["rejected_future_crops"]) > 0
    rejected = data["module_a"]["rejected_future_crops"][0]
    assert rejected["crop_filename"] == "REMAL_20240526_1802_MULTICHANNEL.h5"
    # Measured scan end is 18:07:16Z -> 436.0 seconds ahead of 18:00:00Z
    assert rejected["seconds_ahead_of_t0"] == 436.0
    assert data["module_a"]["operational_ingest_status"] == "RETROSPECTIVE_ARCHIVAL_ANALYSIS"


def test_gate1_test_b_remal_1802_accepts_1802_frame(client):
    """Test B (E3C-R2): REMAL 18:02 crop ends at 18:07:16Z, so rejected at 18:02Z and accepted at 18:10Z."""
    res_early = client.post(
        "/api/replay/step",
        json={
            "storm_name": "REMAL",
            "issue_time_utc": "2024-05-26T18:02:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": False,
            "agency": "IMD",
        },
    )
    assert res_early.status_code == 200
    assert res_early.json()["active_satellite_frame"] is None
    assert res_early.json()["module_a"]["causal_status"] == "FUTURE_FRAME_REJECTED"

    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "REMAL",
            "issue_time_utc": "2024-05-26T18:10:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": False,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["active_satellite_frame"] is not None
    assert data["active_satellite_frame"]["crop_filename"] == "REMAL_20240526_1802_MULTICHANNEL.h5"
    assert data["module_a"]["status"] in ["SUCCESS", "AVAILABLE_HISTORICAL_FRAME"]
    assert data["module_a"]["causal_status"] == "AVAILABLE_HISTORICAL_FRAME"


def test_gate1_test_c_biparjoy_2300_rejects_2358_selects_2058(client):
    """Test C (E3C-R2): BIPARJOY at 23:00Z rejects 2358 (FUTURE) and 2058 (SCAN_END_UNVERIFIED)."""
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-12T23:00:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    rej = {c["crop_filename"]: c["rejection_reason"] for c in data["module_a"]["rejected_future_crops"]}
    assert rej.get("BIPARJOY_20230612_2358_MULTICHANNEL.h5") == "FUTURE_OR_INCOMPLETE_SCAN_AT_T0"
    assert rej.get("BIPARJOY_20230612_2058_MULTICHANNEL.h5") == "SCAN_END_UNVERIFIED"
    assert data["active_satellite_frame"] is None


def test_gate1_test_d_missing_satellite_frame_zero_synthesis(client):
    """Test D: Replay step with no eligible historical frame yields NO_CAUSAL_SATELLITE_FRAME."""
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-11T00:00:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": False,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["active_satellite_frame"] is None
    assert data["module_a"]["status"] == "NO_CAUSAL_SATELLITE_FRAME"
    assert data["module_a"]["epistemic_status"] == "UNAVAILABLE"


def test_gate1_test_e_all_input_timestamps_le_t0(client):
    """Test E: All selected input track fixes and satellite frames have timestamps <= T0."""
    issue_time_str = "2023-06-12T18:00:00Z"
    issue_dt = datetime.fromisoformat(issue_time_str.replace("Z", "+00:00"))

    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_time_str,
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()

    # Track inputs
    for fix in data["historical_track"]:
        fix_dt = datetime.fromisoformat(fix["observation_time_utc"].replace("Z", "+00:00"))
        assert fix_dt <= issue_dt, f"Input fix {fix['observation_time_utc']} is in the future!"

    # Satellite frame
    if data["active_satellite_frame"]:
        crop_dt = datetime.fromisoformat(data["active_satellite_frame"]["acquisition_time_utc"].replace("Z", "+00:00"))
        assert crop_dt <= issue_dt, f"Satellite crop {crop_dt} is in the future!"


def test_gate1_test_f_future_verification_isolated_from_prediction(client):
    """Test F: Verification observations exist only in hindsight block and are not leaked."""
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-12T18:00:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "verification" in data
    assert data["verification"]["evaluation_mode"] == "RETROSPECTIVE_VERIFICATION"
    # Verify that prediction block has no reference to future truth
    for pt in data["module_b"]["track_forecast"]:
        assert "ground_truth_lat" not in pt
        assert "observed_latitude" not in pt


def test_gate4_test_g_four_routes_mounted_and_synchronized():
    """Test G: All four API routes are present on both server_app and app_app."""
    for test_app in [server_app, app_app]:
        c = TestClient(test_app)
        # 1. GET /api/replay/timeline
        res_tl = c.get("/api/replay/timeline?storm_name=REMAL")
        assert res_tl.status_code == 200
        assert "timeline" in res_tl.json()

        # 2. POST /api/replay/step
        res_step = c.post(
            "/api/replay/step",
            json={
                "storm_name": "REMAL",
                "issue_time_utc": "2024-05-26T18:02:00Z",
                "model_id": "constant_velocity_geodesic",
            },
        )
        assert res_step.status_code == 200
        assert "module_b" in res_step.json()

        # 3. POST /v1/forecast
        res_fc = c.post(
            "/v1/forecast",
            json={
                "storm_identifier": "BIPARJOY",
                "issue_time_utc": "2023-06-11T06:00:00Z",
                "agency": "IMD",
                "requested_horizons_hours": [6, 12, 24],
                "model_id": "constant_velocity_geodesic",
            },
        )
        assert res_fc.status_code == 200
        assert "forecast_points" in res_fc.json()

        # 4. POST /v1/analysis
        res_an = c.post(
            "/v1/analysis",
            json={
                "storm_identifier": "BIPARJOY",
                "observation_time_utc": "2023-06-12T23:58:00Z",
                "channel": "TIR-1",
                "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            },
        )
        assert res_an.status_code == 200
        assert "intensity" in res_an.json()


def test_gate3_test_h_b2_wind_marked_unverified_and_not_comparable():
    """Test H: B2 model trajectory wind is explicitly marked UNVERIFIED_MIXED_AGENCY and NOT_COMPARABLE."""
    track_history = [
        {"observation_time_utc": "2024-05-26T00:00:00Z", "latitude": 16.0, "longitude": 87.0, "wind_speed_knots": 40.0, "agency": "IMD"},
        {"observation_time_utc": "2024-05-26T06:00:00Z", "latitude": 17.0, "longitude": 87.5, "wind_speed_knots": 45.0, "agency": "IMD"},
        {"observation_time_utc": "2024-05-26T12:00:00Z", "latitude": 18.0, "longitude": 88.0, "wind_speed_knots": 50.0, "agency": "IMD"},
        {"observation_time_utc": "2024-05-26T18:00:00Z", "latitude": 19.0, "longitude": 88.5, "wind_speed_knots": 55.0, "agency": "IMD"},
    ]
    issue_dt = datetime(2024, 5, 26, 18, 0, 0, tzinfo=timezone.utc)
    origin_fix = track_history[-1]
    trajectories = compute_all_model_trajectories(track_history, issue_dt, origin_fix)
    assert "learned_track_gru" in trajectories or "b2_mlp" in trajectories
    key = "learned_track_gru" if "learned_track_gru" in trajectories else "b2_mlp"
    b2_points = trajectories[key]["forecast_points"]
    assert len(b2_points) > 0
    for pt in b2_points:
        assert pt["wind_averaging_period"] == "UNVERIFIED_MIXED_AGENCY"
        assert pt["wind_convention_status"] == "LEGACY_MIXED_AGENCY_UNVERIFIED"
        assert pt["predicted_imd_category"] == "NOT_COMPARABLE"
        assert pt["category_status"] == "NOT_COMPARABLE"
