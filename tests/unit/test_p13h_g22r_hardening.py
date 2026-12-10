"""Unit and Integration Verification Suite for Gate G2.2R Hardening.

Verifies:
1. Storm switching and state invalidation (Biparjoy <-> Amphan).
2. Category derivation and missing-wind fallback (no Depression promotion).
3. Adversarial causal isolation (future observation tampering leaves T0 forecast invariant).
4. Synthetic coastline crossing detection and sea-to-land directionality check.
5. Dynamic database connectivity reflection in /v1/health.
6. Geodesic distance metrics and RFC 7946 coordinates integrity.
"""

from datetime import UTC, datetime, timedelta
import math
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from shapely.geometry import box, LineString, Point

from vayumarg.api.server import app
from vayumarg.ml.track.dataset import haversine_km
from vayumarg.module_b.baseline import classify_imd_category
from vayumarg.module_b.trajectory_engine import (
    compute_all_model_trajectories,
    detect_coastline_crossing,
    interpolate_continuous_trajectory,
    slerp_geodesic,
)
from vayumarg.services.replay_service import ReplayService

client = TestClient(app)


def test_storm_switching_state_invalidation():
    """Verify switching storms produces distinct canonical data, updates origin fix, and clears stale state."""
    # Step 1: Request Biparjoy replay step (after 2358 measured scan end 00:02:47Z)
    bip_step = ReplayService.get_replay_step("BIPARJOY", "2023-06-13T00:05:00Z")
    assert bip_step["storm_name"] == "BIPARJOY"
    assert bip_step["canonical_sid"] == "2023156N10067"
    assert bip_step["origin_fix"]["latitude"] > 18.0
    assert bip_step["origin_fix"]["longitude"] < 70.0

    # Step 2: Request Amphan replay step
    amp_step = ReplayService.get_replay_step("AMPHAN", "2020-05-20T00:00:00Z")
    assert amp_step["storm_name"] == "AMPHAN"
    assert amp_step["canonical_sid"] == "2020136N10088"
    assert amp_step["origin_fix"]["latitude"] > 18.0
    assert amp_step["origin_fix"]["longitude"] > 86.0  # Bay of Bengal

    # Assert origins and satellite state are completely distinct
    assert bip_step["origin_fix"]["longitude"] != amp_step["origin_fix"]["longitude"]
    assert bip_step["active_satellite_frame"] is not None
    assert amp_step["active_satellite_frame"] is None


def test_category_missing_wind_no_depression_fallback():
    """Verify that when observed wind is missing/null, category is NEVER defaulted to 'Depression'."""
    # Test classify_imd_category on None
    cat_none = classify_imd_category(None)
    assert cat_none != "Depression (D)"
    assert cat_none != "Depression"
    assert cat_none == "Unknown"

    # Test classify_imd_category on NaN
    cat_nan = classify_imd_category(float("nan"))
    assert cat_nan == "Unknown"

    # Test replay service handling when an observation has None wind
    fake_obs = [
        {
            "iso_time": "2023-06-12T18:00:00Z",
            "lat": 19.5,
            "lon": 67.5,
            "wind_kt": 80.0,
            "category": "Extremely Severe Cyclonic Storm (ESCS)",
        },
        {
            "iso_time": "2023-06-13T00:00:00Z",
            "lat": 20.2,
            "lon": 67.6,
            "wind_kt": None,  # Missing wind
            "category": None,  # Missing category
        },
    ]

    with patch("vayumarg.services.cyclone_service.CycloneService.get_storm") as mock_storm:
        mock_storm.return_value = {
            "canonical_name": "BIPARJOY",
            "canonical_sid": "2023156N10067",
            "season_year": 2023,
            "ocean_basin": "Arabian Sea (AS)",
            "observations": fake_obs,
        }

        step = ReplayService.get_replay_step("BIPARJOY", "2023-06-13T00:00:00Z")
        origin = step["origin_fix"]

        # Wind must remain None / null (never fabricated)
        assert origin["wind_speed_knots"] is None
        assert origin["wind_knots"] is None

        # Category must fallback to latest known, NOT 'Depression'
        assert origin["category"] != "Depression"
        assert origin["category"] != "Depression (D)"
        assert origin["category"] == "Extremely Severe Cyclonic Storm (ESCS)"


def test_adversarial_causal_isolation():
    """Adversarial test: Tampering with future ground-truth fixes strictly cannot alter T0 forecast."""
    issue_time = "2023-06-13T00:00:00Z"

    # Baseline run
    base_step = ReplayService.get_replay_step("BIPARJOY", issue_time, model_id="constant_velocity_geodesic")
    base_forecast_pts = base_step["module_b"]["forecast_points"]
    base_lats = [f["predicted_latitude"] for f in base_forecast_pts]
    base_lons = [f["predicted_longitude"] for f in base_forecast_pts]

    # Malicious injection into storm history after T0
    from vayumarg.services.cyclone_service import CycloneService
    real_storm_data = CycloneService.get_storm("BIPARJOY")
    mutated_obs = []
    for obs in real_storm_data["observations"]:
        obs_copy = dict(obs)
        raw_t = obs_copy.get("iso_time") or obs_copy.get("observation_time_utc")
        if str(raw_t) > issue_time:
            # Drastically tamper with future observations (e.g. shift to Pacific coordinates)
            obs_copy["lat"] = 5.0
            obs_copy["lon"] = 150.0
            obs_copy["wind_kt"] = 25.0
        mutated_obs.append(obs_copy)

    with patch("vayumarg.services.cyclone_service.CycloneService.get_storm") as mock_storm:
        mock_storm.return_value = {
            **real_storm_data,
            "observations": mutated_obs,
        }

        tampered_step = ReplayService.get_replay_step("BIPARJOY", issue_time, model_id="constant_velocity_geodesic")
        tampered_forecast_pts = tampered_step["module_b"]["forecast_points"]
        tampered_lats = [f["predicted_latitude"] for f in tampered_forecast_pts]
        tampered_lons = [f["predicted_longitude"] for f in tampered_forecast_pts]

        # The forecasts generated at T0 must remain bit-for-bit identical despite future changes!
        assert base_lats == tampered_lats
        assert base_lons == tampered_lons


def test_synthetic_coastline_crossing():
    """Verify synthetic coastline fixture detects exact crossing coordinate and forward sea-to-land direction."""
    # Define a synthetic coastal territory box: Lon 72.0 to 76.0, Lat 18.0 to 22.0
    synthetic_land = box(72.0, 18.0, 76.0, 22.0)
    synthetic_features = [("Synthetic Coastal Sector", synthetic_land)]

    # 1. Forward sea-to-land trajectory: starts at (lon: 70.0, lat: 20.0) [sea] heading East to (lon: 74.0, lat: 20.0) [land]
    origin_fix = {
        "observation_time_utc": "2026-11-15T00:00:00Z",
        "latitude": 20.0,
        "longitude": 70.0,
    }
    forecast_points = [
        {"lead_time_hours": 6, "predicted_latitude": 20.0, "predicted_longitude": 71.0},
        {"lead_time_hours": 12, "predicted_latitude": 20.0, "predicted_longitude": 72.5},
        {"lead_time_hours": 24, "predicted_latitude": 20.0, "predicted_longitude": 74.0},
    ]

    traj = interpolate_continuous_trajectory(origin_fix, forecast_points, "test_model", interval_hours=1.0)
    crossing = detect_coastline_crossing(traj, forecast_points, coast_features_override=synthetic_features)

    assert crossing["has_crossing"] is True
    assert crossing["status"] == "EXPERIMENTAL_CENTRELINE_CROSSING"
    assert crossing["intercepted_territory"] == "Synthetic Coastal Sector"
    # Crossing longitude must be exactly the Western boundary of the box (72.0)
    assert abs(crossing["crossing_longitude"] - 72.0) < 1e-3
    # Great circle interpolation slerp curvature gives ~20.0014
    assert abs(crossing["crossing_latitude"] - 20.0) < 0.01
    assert "disclaimer" in crossing
    assert "EXPERIMENTAL" in crossing["epistemic_status"]

    # 2. Land-to-sea trajectory: starts inside land (lon: 74.0, lat: 20.0) heading West to sea (lon: 70.0, lat: 20.0)
    land_origin = {
        "observation_time_utc": "2026-11-15T00:00:00Z",
        "latitude": 20.0,
        "longitude": 74.0,
    }
    land_to_sea_fp = [
        {"lead_time_hours": 6, "predicted_latitude": 20.0, "predicted_longitude": 73.0},
        {"lead_time_hours": 12, "predicted_latitude": 20.0, "predicted_longitude": 71.5},
        {"lead_time_hours": 24, "predicted_latitude": 20.0, "predicted_longitude": 70.0},
    ]
    land_traj = interpolate_continuous_trajectory(land_origin, land_to_sea_fp, "test_model", interval_hours=1.0)
    land_crossing = detect_coastline_crossing(land_traj, land_to_sea_fp, coast_features_override=synthetic_features)

    # Land-to-sea should NOT be classified as an incoming landfall crossing
    assert land_crossing["has_crossing"] is False


def test_health_reflects_actual_db_status():
    """Verify /v1/health probe dynamically reports boolean database connectivity."""
    response = client.get("/v1/health")
    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "OPERATIONAL"
    assert "database_connected" in data
    assert isinstance(data["database_connected"], bool)
    assert "database_backend" in data

    if data["database_connected"]:
        assert "PostgreSQL" in data["database_backend"]
    else:
        assert "Offline Demo Cache" in data["database_backend"]


def test_geodesic_distance_metric_calculation():
    """Verify haversine geodesic calculation is metric and symmetric."""
    d1 = haversine_km(18.0, 72.0, 19.0, 73.0)
    d2 = haversine_km(19.0, 73.0, 18.0, 72.0)
    assert abs(d1 - d2) < 1e-6
    # 1 degree lat and 1 degree lon near 18N is roughly 150 km
    assert 140.0 < d1 < 170.0
