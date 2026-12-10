"""Tests for VAYUMARG 3.0 P1.3H-G2.2: Cyclone Trajectory Projection Studio & Geospatial Forecast Intelligence.

Covers:
1. Geodesic continuous interpolation & endpoint preservation
2. Point type tagging (VISUALIZATION_INTERPOLATION vs MODEL_FORECAST_ENDPOINT)
3. Longitude normalization & coordinate order ([lon, lat] for GeoJSON)
4. Model determinism across B0, B1, B2, B3
5. Strict temporal leakage protection
6. Coastline crossing & landfall detection (Amphan & open ocean)
7. Landfall scientific disclaimer
8. Multi-model payload structure
9. RFC 7946 GeoJSON FeatureCollection validity
10. Retrospective verification scorecard & error comparison
11. Unified V1 /v1/forecast router integration
12. Zero drift on stationary input
"""

from datetime import UTC, datetime, timedelta
import math
from pathlib import Path
import sys

_worktree_src = str(Path(__file__).resolve().parent.parent.parent / "src")
if sys.path[0] != _worktree_src:
    sys.path.insert(0, _worktree_src)

import pytest
from fastapi.testclient import TestClient
from shapely.geometry import shape

from vayumarg.api.server import app
from vayumarg.module_b.trajectory_engine import (
    build_geojson_feature_collection,
    compute_all_model_trajectories,
    detect_coastline_crossing,
    interpolate_continuous_trajectory,
    normalize_lon,
    slerp_geodesic,
)
from vayumarg.services.replay_service import ReplayService


@pytest.fixture
def sample_historical_fixes():
    """Synthetic fixes tracking northward in central Arabian Sea."""
    t0 = datetime(2023, 6, 12, 12, 0, tzinfo=UTC)
    fixes = []
    for i in range(5):
        t = t0 - timedelta(hours=(4 - i) * 3)
        fixes.append(
            {
                "observation_time_utc": t.isoformat(),
                "latitude": 17.0 + i * 0.3,
                "longitude": 67.0 + i * 0.1,
                "wind_speed_knots": 80.0,
                "central_pressure_hpa": 970.0,
                "imd_category": "Very Severe Cyclonic Storm (VSCS)",
            }
        )
    return fixes


# 1. Geodesic continuous interpolation & endpoint preservation
def test_geodesic_interpolation_endpoints(sample_historical_fixes):
    origin = sample_historical_fixes[-1]
    forecast_points = [
        {
            "lead_time_hours": 6,
            "predicted_latitude": 18.8,
            "predicted_longitude": 67.6,
            "predicted_wind_knots": 80.0,
        },
        {
            "lead_time_hours": 12,
            "predicted_latitude": 19.4,
            "predicted_longitude": 67.8,
            "predicted_wind_knots": 80.0,
        },
        {
            "lead_time_hours": 24,
            "predicted_latitude": 20.6,
            "predicted_longitude": 68.2,
            "predicted_wind_knots": 80.0,
        },
    ]

    traj = interpolate_continuous_trajectory(origin, forecast_points, "test_model", interval_hours=1.0)
    assert len(traj) == 25  # 0h to 24h inclusive

    # Check endpoints match exactly
    endpoints = {p["lead_time_hours"]: p for p in traj if p["point_type"] == "MODEL_FORECAST_ENDPOINT"}
    assert 6 in endpoints
    assert 12 in endpoints
    assert 24 in endpoints

    assert endpoints[6]["latitude"] == 18.8
    assert endpoints[6]["longitude"] == 67.6
    assert endpoints[12]["latitude"] == 19.4
    assert endpoints[12]["longitude"] == 67.8
    assert endpoints[24]["latitude"] == 20.6
    assert endpoints[24]["longitude"] == 68.2


# 2. Point type tagging
def test_interpolation_point_tagging(sample_historical_fixes):
    origin = sample_historical_fixes[-1]
    forecast_points = [
        {"lead_time_hours": 6, "predicted_latitude": 19.0, "predicted_longitude": 68.0},
        {"lead_time_hours": 12, "predicted_latitude": 20.0, "predicted_longitude": 68.5},
        {"lead_time_hours": 24, "predicted_latitude": 21.5, "predicted_longitude": 69.0},
    ]

    traj = interpolate_continuous_trajectory(origin, forecast_points, "test_model", interval_hours=1.0)
    assert traj[0]["point_type"] == "ORIGIN_FIX"
    assert traj[0]["lead_time_hours"] == 0.0

    interpolated = [p for p in traj if p["point_type"] == "VISUALIZATION_INTERPOLATION"]
    assert len(interpolated) == 21  # 5 between 0-6, 5 between 6-12, 11 between 12-24

    official_endpoints = [p for p in traj if p["point_type"] == "MODEL_FORECAST_ENDPOINT"]
    assert len(official_endpoints) == 3


# 3. Longitude normalization
def test_longitude_normalization():
    assert normalize_lon(185.0) == -175.0
    assert normalize_lon(-190.0) == 170.0
    assert normalize_lon(72.0) == 72.0
    assert normalize_lon(180.0) == -180.0 or normalize_lon(180.0) == 180.0


# 4. Coordinate ordering ([lon, lat] for RFC 7946 GeoJSON)
def test_coordinate_ordering(sample_historical_fixes):
    origin = sample_historical_fixes[-1]
    dt = datetime(2023, 6, 12, 12, 0, tzinfo=UTC)
    all_models = compute_all_model_trajectories(sample_historical_fixes, dt, origin)
    fc = build_geojson_feature_collection(all_models, "constant_velocity_geodesic")

    for feat in fc["features"]:
        geom = feat["geometry"]
        if geom["type"] == "Point":
            coords = geom["coordinates"]
            assert len(coords) == 2
            # Longitude in NIO is approx 40 to 110, Latitude 0 to 35
            assert 40.0 <= coords[0] <= 110.0, f"Expected longitude in [40, 110], got {coords[0]}"
            assert 0.0 <= coords[1] <= 40.0, f"Expected latitude in [0, 40], got {coords[1]}"
        elif geom["type"] == "LineString":
            for coords in geom["coordinates"]:
                assert 40.0 <= coords[0] <= 110.0
                assert 0.0 <= coords[1] <= 40.0


# 5. Model determinism across B0 (Stationary Persistence)
def test_model_determinism_b0_stationary(sample_historical_fixes):
    origin = sample_historical_fixes[-1]
    dt = datetime(2023, 6, 12, 12, 0, tzinfo=UTC)
    all_models = compute_all_model_trajectories(sample_historical_fixes, dt, origin)
    b0 = all_models["persistence_stationary"]

    assert b0["epistemic_status"] == "BASELINE"
    for pt in b0["forecast_points"]:
        assert pt["predicted_latitude"] == round(origin["latitude"], 4)
        assert pt["predicted_longitude"] == round(origin["longitude"], 4)
        assert pt["predicted_wind_knots"] == origin["wind_speed_knots"]


# 6. Model determinism across B1 (Geodesic Baseline)
def test_model_determinism_b1_geodesic(sample_historical_fixes):
    origin = sample_historical_fixes[-1]
    dt = datetime(2023, 6, 12, 12, 0, tzinfo=UTC)
    all_models = compute_all_model_trajectories(sample_historical_fixes, dt, origin)
    b1 = all_models["constant_velocity_geodesic"]

    assert b1["epistemic_status"] == "BASELINE"
    assert len(b1["forecast_points"]) == 3
    # Cyclone moves north: latitudes at 6h, 12h, 24h should increase monotonically
    lats = [pt["predicted_latitude"] for pt in b1["forecast_points"]]
    assert lats[0] < lats[1] < lats[2]


# 7. Model determinism across B2 (Track GRU)
def test_model_determinism_b2_gru(sample_historical_fixes):
    origin = sample_historical_fixes[-1]
    dt = datetime(2023, 6, 12, 12, 0, tzinfo=UTC)
    all_models = compute_all_model_trajectories(sample_historical_fixes, dt, origin)
    b2 = all_models["learned_track_gru"]

    assert b2["epistemic_status"] == "MODEL_PREDICTION"
    assert len(b2["forecast_points"]) == 3
    for pt in b2["forecast_points"]:
        assert pt["lead_time_hours"] in (6, 12, 24)
        assert pt["predicted_latitude"] is not None
        assert pt["predicted_longitude"] is not None


# 8. Model determinism across B3 (Hybrid Residual Model)
def test_model_determinism_b3_hybrid(sample_historical_fixes):
    origin = sample_historical_fixes[-1]
    dt = datetime(2023, 6, 12, 12, 0, tzinfo=UTC)
    all_models = compute_all_model_trajectories(sample_historical_fixes, dt, origin)
    b3 = all_models["hybrid_residual"]

    assert b3["epistemic_status"] == "MODEL_PREDICTION"
    assert len(b3["forecast_points"]) == 3
    # Check that wind uses persistence wind (80.0 kt)
    for pt in b3["forecast_points"]:
        assert pt["predicted_wind_knots"] == origin["wind_speed_knots"]


# 9. Strict temporal leakage protection
def test_no_ground_truth_leakage():
    # Calling get_replay_step at 2023-06-13T00:00:00Z should have origin_fix at or before that time
    step = ReplayService.get_replay_step("BIPARJOY", "2023-06-13T00:00:00Z", "constant_velocity_geodesic")
    cutoff = datetime(2023, 6, 13, 0, 0, tzinfo=UTC)

    for obs in step["historical_track"]:
        obs_dt = datetime.fromisoformat(obs["observation_time_utc"].replace("Z", "+00:00"))
        assert obs_dt <= cutoff, f"Observation timestamp {obs_dt} exceeds issue cutoff {cutoff}"


# 10. Coastline crossing detection (Amphan approaching Sundarbans/Bengal coast)
def test_coastline_crossing_detection_amphan():
    step = ReplayService.get_replay_step("AMPHAN", "2020-05-20T00:00:00Z", "constant_velocity_geodesic")
    landfall = step["module_b"]["landfall_candidate"]

    assert landfall["has_crossing"] is True
    assert landfall["status"] == "EXPERIMENTAL_CENTRELINE_CROSSING"
    assert landfall["crossing_latitude"] is not None
    assert landfall["crossing_longitude"] is not None
    assert landfall["intercepted_territory"] in ("India", "Bangladesh")
    assert 10.0 <= landfall["lead_time_hours"] <= 24.0


# 11. Open ocean no-crossing status with valid distance to coast
def test_open_ocean_no_crossing_status():
    step = ReplayService.get_replay_step("BIPARJOY", "2023-06-11T06:00:00Z", "constant_velocity_geodesic")
    landfall = step["module_b"]["landfall_candidate"]

    assert landfall["has_crossing"] is False
    assert landfall["status"] == "NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON"
    dists = landfall["distance_to_coast_km"]
    assert "6h" in dists and dists["6h"] is not None
    assert "12h" in dists and dists["12h"] is not None
    assert "24h" in dists and dists["24h"] is not None
    assert dists["6h"] > 100.0  # Open ocean Arabian Sea


# 12. Landfall scientific disclaimer
def test_landfall_disclaimer_presence():
    step = ReplayService.get_replay_step("AMPHAN", "2020-05-20T00:00:00Z", "constant_velocity_geodesic")
    landfall = step["module_b"]["landfall_candidate"]

    assert "Experimental centreline projection only" in landfall["disclaimer"]
    assert "Does not represent official IMD landfall warning" in landfall["disclaimer"]


# 13. Multi-model trajectories payload
def test_multi_model_trajectories_payload():
    step = ReplayService.get_replay_step("BIPARJOY", "2023-06-13T00:00:00Z", "constant_velocity_geodesic")
    all_models = step["module_b"]["all_models"]

    expected_models = {
        "constant_velocity_geodesic",
        "learned_track_gru",
        "hybrid_residual",
        "persistence_stationary",
    }
    assert set(all_models.keys()) == expected_models

    for m_id, m_dict in all_models.items():
        assert "model_name" in m_dict
        assert "forecast_points" in m_dict
        assert "continuous_trajectory" in m_dict
        assert "landfall" in m_dict


# 14. RFC 7946 GeoJSON FeatureCollection validity
def test_geojson_feature_collection_validity():
    step = ReplayService.get_replay_step("BIPARJOY", "2023-06-13T00:00:00Z", "constant_velocity_geodesic")
    fc = step["module_b"]["geojson_trajectories"]

    assert fc["type"] == "FeatureCollection"
    assert "features" in fc
    assert len(fc["features"]) >= 16

    line_features = [f for f in fc["features"] if f["geometry"]["type"] == "LineString"]
    assert len(line_features) == 4  # One line per model


# 15. Retrospective verification scorecard & error comparison
def test_retrospective_verification_scorecard():
    step = ReplayService.get_replay_step("BIPARJOY", "2023-06-13T00:00:00Z", "constant_velocity_geodesic")
    ver = step["verification"]

    assert ver is not None
    assert "horizons" in ver
    assert len(ver["horizons"]) == 3

    for h in ver["horizons"]:
        assert "model_comparison" in h
        comp = h["model_comparison"]
        assert "constant_velocity_geodesic" in comp
        assert "learned_track_gru" in comp
        assert "hybrid_residual" in comp
        assert "persistence_stationary" in comp
        assert h["best_model"] is not None

    assert ver["best_overall_model"] is not None
    assert ver["model_summary"] is not None


# 16. Unified V1 /v1/forecast router integration
def test_v1_forecast_router_contract():
    client = TestClient(app)
    resp = client.post(
        "/v1/forecast",
        json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "constant_velocity_geodesic",
            "agency": "IMD",
            "requested_horizons_hours": [6, 12, 24],
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["status"] == "SUCCESS"
    assert "forecast_points" in data
    assert len(data["forecast_points"]) == 3
    assert "continuous_trajectory" in data
    assert "landfall_candidate" in data
    assert "geojson_trajectories" in data
    assert "all_models" in data
    assert "retrospective_verification" in data


# 17. Zero drift on stationary input
def test_zero_drift_on_stationary():
    # Two identical fixes (velocity = 0)
    t0 = datetime(2023, 6, 12, 12, 0, tzinfo=UTC)
    fixes = [
        {
            "observation_time_utc": (t0 - timedelta(hours=3)).isoformat(),
            "latitude": 20.0,
            "longitude": 68.0,
            "wind_speed_knots": 70.0,
        },
        {
            "observation_time_utc": t0.isoformat(),
            "latitude": 20.0,
            "longitude": 68.0,
            "wind_speed_knots": 70.0,
        },
    ]

    all_models = compute_all_model_trajectories(fixes, t0, fixes[-1])
    b1_pts = all_models["constant_velocity_geodesic"]["forecast_points"]

    for pt in b1_pts:
        assert pt["predicted_latitude"] == 20.0
        assert pt["predicted_longitude"] == 68.0
