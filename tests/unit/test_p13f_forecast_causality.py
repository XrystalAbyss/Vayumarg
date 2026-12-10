"""P1.3F Automated Unit Tests: Forecast-Time Causality, Geodesic Baselines & Adapter Integrity.

Tests:
1. Strict Anti-Leakage Shield: Future observations (> issued_at) are completely ignored.
2. Geodesic Extrapolation & Antimeridian Longitude Wrapping.
3. Baseline B0 (Persistence) Invariant: Stationary track, constant intensity.
4. Baseline B1 (Constant-Motion Extrapolation): Forward spherical kinematics.
5. Baseline B2 (Track GRU) Multi-Horizon Displacement & Intensity.
6. Hybrid Forecaster (Geodesic + Bounded Residual).
7. Unsupported Horizon Graceful Rejection: e.g. +48h explicitly rejected, never fabricated.
8. Native Wind Convention Preservation: IMD 3-min vs JTWC 1-min.
9. Ground-Truth Hindsight Segregation: Forecast items contain zero ground truth data.
"""

from datetime import UTC, datetime, timedelta

import pytest

from vayumarg.module_b.contracts import ForecastStatus
from vayumarg.module_b.forecast_adapter import (
    ForecastAdapter,
    ModelChoice,
)
from vayumarg.module_b.forecast_engine import (
    calculate_bearing_deg,
    calculate_great_circle_distance_km,
    extrapolate_geodesic,
    normalize_longitude,
    validate_and_clean_observations,
)


@pytest.fixture
def adapter():
    return ForecastAdapter()


def test_anti_leakage_strict_filtering():
    """Verify that observations occurring after issue_time_utc are completely shielded."""
    t0 = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    t1 = datetime(2023, 6, 10, 3, 0, tzinfo=UTC)
    t_issue = datetime(2023, 6, 10, 3, 0, tzinfo=UTC)
    t_leak1 = datetime(2023, 6, 10, 6, 0, tzinfo=UTC)
    t_leak2 = datetime(2023, 6, 10, 12, 0, tzinfo=UTC)

    contaminated_obs = [
        {"observation_time_utc": t0, "latitude": 12.0, "longitude": 68.0, "wind_speed_knots": 45.0},
        {"observation_time_utc": t1, "latitude": 12.5, "longitude": 68.0, "wind_speed_knots": 50.0},
        {"observation_time_utc": t_leak1, "latitude": 89.0, "longitude": 10.0, "wind_speed_knots": 150.0},
        {"observation_time_utc": t_leak2, "latitude": 89.5, "longitude": 10.0, "wind_speed_knots": 200.0},
    ]

    clean = validate_and_clean_observations(contaminated_obs, t_issue)
    assert len(clean) == 2
    assert clean[0].observation_time_utc == t0
    assert clean[1].observation_time_utc == t1
    assert clean[1].latitude == 12.5


def test_antimeridian_longitude_wrapping():
    """Verify spherical distance and forward extrapolation across the 180° antimeridian."""
    # From +179.0° to -179.0° along Equator is 2.0° eastward (~222.39 km)
    dist = calculate_great_circle_distance_km(0.0, 179.0, 0.0, -179.0)
    assert pytest.approx(dist, rel=1e-3) == 222.39

    bearing = calculate_bearing_deg(0.0, 179.0, 0.0, -179.0)
    assert pytest.approx(bearing, abs=1e-2) == 90.0

    # Project eastward across 180°
    lat_dest, lon_dest = extrapolate_geodesic(0.0, 179.0, 90.0, 222.39)
    assert pytest.approx(lat_dest, abs=0.1) == 0.0
    assert pytest.approx(lon_dest, abs=0.1) == -179.0


def test_adapter_b0_persistence(adapter):
    """Verify Baseline B0: Position and wind remain identical to latest known state."""
    t0 = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    t1 = datetime(2023, 6, 10, 3, 0, tzinfo=UTC)

    history = [
        {"time": t0, "lat": 15.0, "lon": 65.0, "wind_kt": 55.0},
        {"time": t1, "lat": 15.5, "lon": 65.2, "wind_kt": 60.0},
    ]

    resp = adapter.forecast(
        storm_id="test_b0",
        issued_at=t1,
        historical_fixes=history,
        horizons_hours=[6, 12, 24],
        model_choice=ModelChoice.B0_PERSISTENCE,
        source_agency="IMD",
    )

    assert resp.execution_status == ForecastStatus.SUCCESS
    assert resp.usable_history_count == 2
    assert len(resp.horizons) == 3

    for item in resp.horizons:
        assert item.forecast_latitude == 15.5
        assert item.forecast_longitude == 65.2
        assert item.forecast_wind_knots == 60.0
        assert item.predicted_imd_category == "Severe Cyclonic Storm (SCS)"
        assert item.is_supported is True
        assert item.status == "VALID"


def test_adapter_b1_constant_motion(adapter):
    """Verify Baseline B1: Forward linear extrapolation along geodesic trajectory."""
    t0 = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    t1 = datetime(2023, 6, 10, 3, 0, tzinfo=UTC)

    # 0.5 deg North over 3 hours ~ 55.6 km / 3h ~ 18.5 km/h
    history = [
        {"time": t0, "lat": 10.0, "lon": 70.0, "wind_kt": 40.0},
        {"time": t1, "lat": 10.5, "lon": 70.0, "wind_kt": 45.0},
    ]

    resp = adapter.forecast(
        storm_id="test_b1",
        issued_at=t1,
        historical_fixes=history,
        horizons_hours=[6, 12, 24],
        model_choice=ModelChoice.B1_CONSTANT_MOTION,
        source_agency="IMD",
    )

    assert resp.execution_status == ForecastStatus.SUCCESS
    # At +6h: should advance ~1.0 degree North -> lat ~ 11.5
    h6 = resp.horizons[0]
    assert h6.horizon_hours == 6
    assert pytest.approx(h6.forecast_latitude, abs=0.05) == 11.5
    assert pytest.approx(h6.forecast_longitude, abs=0.05) == 70.0
    assert h6.forecast_wind_knots == 45.0  # persistence intensity

    # At +24h: should advance ~4.0 degrees North -> lat ~ 14.5
    h24 = resp.horizons[2]
    assert h24.horizon_hours == 24
    assert pytest.approx(h24.forecast_latitude, abs=0.1) == 14.5


def test_adapter_b2_learned_gru(adapter):
    """Verify Baseline B2: Deep learning GRU displacement and intensity output."""
    t_base = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    # Generate 8 historical fixes
    history = [
        {"time": t_base + timedelta(hours=3 * i), "lat": 12.0 + 0.1 * i, "lon": 65.0 + 0.05 * i, "wind_kt": 40.0 + 2.0 * i}
        for i in range(8)
    ]
    t_issue = history[-1]["time"]

    resp = adapter.forecast(
        storm_id="test_b2",
        issued_at=t_issue,
        historical_fixes=history,
        horizons_hours=[6, 12, 24],
        model_choice=ModelChoice.B2_LEARNED_GRU,
        source_agency="IMD",
    )

    assert resp.execution_status == ForecastStatus.SUCCESS
    assert len(resp.horizons) == 3
    for item in resp.horizons:
        assert item.forecast_latitude is not None
        assert item.forecast_longitude is not None
        assert item.forecast_wind_knots is not None
        assert 10.0 <= item.forecast_latitude <= 25.0
        assert 60.0 <= item.forecast_longitude <= 80.0
        assert 20.0 <= item.forecast_wind_knots <= 200.0


def test_adapter_hybrid_residual(adapter):
    """Verify Hybrid Model: Geodesic baseline plus neural residual correction."""
    t_base = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    history = [
        {"time": t_base + timedelta(hours=3 * i), "lat": 14.0 + 0.1 * i, "lon": 66.0 + 0.05 * i, "wind_kt": 50.0}
        for i in range(8)
    ]
    t_issue = history[-1]["time"]

    resp = adapter.forecast(
        storm_id="test_hybrid",
        issued_at=t_issue,
        historical_fixes=history,
        horizons_hours=[6, 12, 24],
        model_choice=ModelChoice.TRACK_HYBRID_RESIDUAL,
        source_agency="IMD",
    )

    assert resp.execution_status == ForecastStatus.SUCCESS
    assert len(resp.horizons) == 3
    for item in resp.horizons:
        assert item.forecast_latitude is not None
        assert item.forecast_longitude is not None
        # Wind defaults to persistence
        assert item.forecast_wind_knots == 50.0


def test_adapter_unsupported_horizon_rejection(adapter):
    """Verify that unsupported horizons (e.g. 48h, 72h) are explicitly rejected, never fabricated."""
    t0 = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    t1 = datetime(2023, 6, 10, 3, 0, tzinfo=UTC)
    history = [
        {"time": t0, "lat": 15.0, "lon": 65.0, "wind_kt": 50.0},
        {"time": t1, "lat": 15.3, "lon": 65.1, "wind_kt": 50.0},
    ]

    resp = adapter.forecast(
        storm_id="test_unsupported",
        issued_at=t1,
        historical_fixes=history,
        horizons_hours=[6, 12, 24, 48, 72],
        model_choice=ModelChoice.B2_LEARNED_GRU,
    )

    assert resp.execution_status == ForecastStatus.SUCCESS
    assert 48 in resp.unsupported_horizons_requested
    assert 72 in resp.unsupported_horizons_requested

    # Supported items
    for item in resp.horizons[:3]:
        assert item.is_supported is True
        assert item.status == "VALID"
        assert item.forecast_latitude is not None

    # Unsupported items
    for item in resp.horizons[3:]:
        assert item.is_supported is False
        assert item.status == "UNSUPPORTED_HORIZON"
        assert item.forecast_latitude is None
        assert item.forecast_longitude is None
        assert "not supported" in (item.notes or "")


def test_hindsight_ground_truth_segregation(adapter):
    """Verify that ground truth comparisons are cleanly segregated from forecast outputs."""
    t0 = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    t1 = datetime(2023, 6, 10, 3, 0, tzinfo=UTC)
    t_f6 = datetime(2023, 6, 10, 9, 0, tzinfo=UTC)

    history = [
        {"time": t0, "lat": 15.0, "lon": 65.0, "wind_kt": 50.0},
        {"time": t1, "lat": 15.5, "lon": 65.0, "wind_kt": 55.0},
    ]
    future = [
        {"time": t_f6, "lat": 16.5, "lon": 65.0, "wind_kt": 60.0},
    ]

    resp = adapter.forecast(
        storm_id="test_segregation",
        issued_at=t1,
        historical_fixes=history,
        horizons_hours=[6, 12, 24],
        model_choice=ModelChoice.B0_PERSISTENCE,
        future_fixes=future,
    )

    # Forecast items must be unaffected by future fixes
    assert resp.horizons[0].forecast_latitude == 15.5
    assert resp.horizons[0].forecast_wind_knots == 55.0

    # Segregated verification
    assert resp.ground_truth_comparison is not None
    assert len(resp.ground_truth_comparison) == 3
    v6 = resp.ground_truth_comparison[0]
    assert v6.verification_status == "VERIFIED"
    assert v6.actual_latitude == 16.5
    assert v6.actual_wind_knots == 60.0
    assert v6.track_error_km is not None
    assert v6.wind_error_knots == 5.0  # |55.0 - 60.0|


def test_native_wind_convention_preservation(adapter):
    """Verify that IMD 3-min and JTWC 1-min wind standards are explicitly reported."""
    t0 = datetime(2023, 6, 10, 0, 0, tzinfo=UTC)
    t1 = datetime(2023, 6, 10, 3, 0, tzinfo=UTC)
    history = [
        {"time": t0, "lat": 10.0, "lon": 70.0, "wind_kt": 40.0},
        {"time": t1, "lat": 10.2, "lon": 70.1, "wind_kt": 45.0},
    ]

    resp_imd = adapter.forecast(
        storm_id="test_imd",
        issued_at=t1,
        historical_fixes=history,
        horizons_hours=[6],
        model_choice=ModelChoice.B1_CONSTANT_MOTION,
        source_agency="IMD",
    )
    assert "3-minute sustained" in resp_imd.native_wind_convention

    resp_jtwc = adapter.forecast(
        storm_id="test_jtwc",
        issued_at=t1,
        historical_fixes=history,
        horizons_hours=[6],
        model_choice=ModelChoice.B1_CONSTANT_MOTION,
        source_agency="JTWC",
    )
    assert "1-minute sustained" in resp_jtwc.native_wind_convention
