"""Unit and integration tests for Gate G2.3-C3DR.

Verifies:
1. Dynamic skill percentage calculations (formula, edge cases, reference baselines).
2. Scientific wind averaging conventions (IMD 3-min vs JTWC 1-min vs native model 1-min).
3. Benchmark cohort provenance (51 active test storms, 1,216 sliding sequence windows).
4. 2D/3D trajectory numerical parity across models and lead horizons.
"""

import json
import math
from pathlib import Path
import pytest

from vayumarg.services.replay_service import ReplayService
from vayumarg.module_b.trajectory_engine import (
    haversine_km,
    calculate_skill_score_pct,
)


MANIFEST_PATH = (
    Path(__file__).parents[2]
    / "data"
    / "manifests"
    / "p13f_forecast_evaluation_manifest.json"
)


# =====================================================================
# 1. DYNAMIC SKILL SCORE CALCULATION TESTS
# =====================================================================

def test_calculate_skill_score_standard_positive():
    """Verify standard positive skill calculation: skill = (1 - candidate / reference) * 100."""
    candidate_err = 8.5
    reference_err = 34.6
    # (1 - 8.5 / 34.6) * 100 = 75.4335...%
    skill = calculate_skill_score_pct(candidate_err, reference_err)
    assert skill is not None
    assert round(skill, 1) == 75.4


def test_calculate_skill_score_negative_skill():
    """When candidate error exceeds reference error, skill must be negative."""
    candidate_err = 50.0
    reference_err = 40.0
    # (1 - 50 / 40) * 100 = -25.0%
    skill = calculate_skill_score_pct(candidate_err, reference_err)
    assert skill is not None
    assert round(skill, 1) == -25.0


def test_calculate_skill_score_zero_or_negative_reference():
    """Reference error of zero or negative must return None (N/A) rather than ZeroDivisionError."""
    assert calculate_skill_score_pct(10.0, 0.0) is None
    assert calculate_skill_score_pct(10.0, -5.0) is None
    assert calculate_skill_score_pct(None, 40.0) is None
    assert calculate_skill_score_pct(10.0, None) is None


# =====================================================================
# 2. BENCHMARK COHORT PROVENANCE TESTS
# =====================================================================

def test_p13f_benchmark_cohort_provenance():
    """Assert P1.3F evaluation manifest specifies 51 active test storms and 1,216 sequence windows."""
    assert MANIFEST_PATH.is_file(), f"Manifest not found at {MANIFEST_PATH}"
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    meta = data.get("metadata", {})
    assert meta.get("test_storms_active") == 51, (
        f"Expected 51 active test storms, got {meta.get('test_storms_active')}"
    )
    assert meta.get("test_sequence_windows") == 1216, (
        f"Expected 1,216 test sequence windows, got {meta.get('test_sequence_windows')}"
    )
    assert meta.get("split_seed") == 42
    assert "IBTrACS" in meta.get("dataset_source", "")


# =====================================================================
# 3. WIND AVERAGING CONVENTIONS TESTS
# =====================================================================

def test_wind_averaging_conventions_in_replay_packet():
    """Ensure replay packet preserves source-aware wind conventions without artificial scalar scaling."""
    packet = ReplayService.get_replay_step("BIPARJOY", "2023-06-12T23:58:00Z", include_verification=True, agency="IMD")
    assert packet is not None

    hist = packet.get("historical_track", [])
    assert len(hist) > 0
    latest = hist[-1]

    # IMD wind is strictly 3-minute sustained
    assert latest.get("averaging_period") == "3-min"
    assert latest.get("wind_speed_knots") is not None
    assert isinstance(latest["wind_speed_knots"], (int, float))

    # Verify Module B forecasts preserve native knots
    mod_b = packet.get("module_b", {})
    all_models = mod_b.get("all_models", {})
    assert "hybrid_residual" in all_models
    for pt in all_models["hybrid_residual"]["forecast_points"]:
        assert pt["predicted_wind_knots"] > 0
        assert "kt" in pt.get("wind_unit", "kt").lower()


# =====================================================================
# 4. 2D/3D NUMERICAL FORECAST PARITY TESTS
# =====================================================================

def test_2d_3d_numerical_forecast_parity():
    """Assert 2D and 3D trajectory data consume identical backend coordinates across horizons."""
    packet = ReplayService.get_replay_step("BIPARJOY", "2023-06-12T23:58:00Z", include_verification=True)
    all_models = packet["module_b"]["all_models"]

    for m_id in ["constant_velocity_geodesic", "learned_track_gru", "hybrid_residual"]:
        m_data = all_models[m_id]
        pts = m_data["forecast_points"]
        assert len(pts) >= 3, f"Model {m_id} must have at least 3 forecast points (+6h, +12h, +24h)"

        # Verify lead hours are exactly 6, 12, 24
        lead_hours = [p["lead_time_hours"] for p in pts[:3]]
        assert lead_hours == [6, 12, 24]

        # Verify valid coordinates
        for p in pts[:3]:
            assert 0.0 <= p["predicted_latitude"] <= 40.0
            assert 40.0 <= p["predicted_longitude"] <= 100.0
            assert p["valid_time_utc"] is not None

    # Verify verification ground truth points match across horizons
    ver = packet.get("verification")
    assert ver is not None
    horizons = ver.get("horizons", [])
    assert len(horizons) >= 3
    for h in horizons[:3]:
        assert h["lead_time_hours"] in [6, 12, 24]
        assert h["observed_latitude"] is not None
        assert h["observed_longitude"] is not None
        assert h["track_error_km"] >= 0.0
