"""VAYUMARG Phase V4.2A Scientific API Contract & Replay Integration Tests.

Validates:
1. Complete Scientific Provenance Exposure (storm_id, source_dataset, source_agency,
   observation_time_utc, issue_time_utc, valid_time_utc, target_variable,
   wind_averaging_period, epistemic_status, cross_domain_experimental_flag, model_composition).
2. Decoupled Track and Wind Contracts:
   - Hybrid Residual (B3) is track-only with explicit persistence fallback for wind.
   - Persistence fallback is never attributed to the neural track model.
   - Learned Track GRU (B2) exposes experimental neural wind head in 1-min sustained knots.
3. Module A Experimental Cross-Domain Estimate:
   - Satellite CNN on INSAT Level-1B is explicitly tagged EXPERIMENTAL_CROSS_DOMAIN_ESTIMATE.
   - imd_category_status is NOT_COMPARABLE.
   - Sensor domain shift warning is present.
4. Three Historical Cyclone Replay Scenarios:
   - Scenario 1 (Ordinary Storm): Cyclone REMAL (May 2024, Bay of Bengal).
   - Scenario 2 (Difficult / Recurving Storm): Cyclone BIPARJOY (June 2023, Arabian Sea).
   - Scenario 3 (Missing-Data / Dissipated Fix): Cyclone TAUKTAE / missing overpass & post-dissipation missing observation handling.
5. Strict Ground Truth Leakage Shield (Causality T <= T0).
6. Production Checkpoint Immutability (zero mutation of .pt files).
"""

import json
from pathlib import Path
import sys

_worktree_src = str(Path(__file__).resolve().parent.parent.parent / "src")
if sys.path[0] != _worktree_src:
    sys.path.insert(0, _worktree_src)

from fastapi.testclient import TestClient
import pytest

from vayumarg.api.server import app
from vayumarg.ml.registry import compute_file_sha256

client = TestClient(app)
ROOT_DIR = Path(__file__).resolve().parent.parent.parent


def test_scientific_provenance_exposure():
    """Verify all mandatory scientific provenance fields are exposed across replay endpoints."""
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:05:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()

    # Top-level storm provenance
    assert data["storm_id"] == "2023156N10067"
    assert data["canonical_sid"] == "2023156N10067"
    assert data["issue_time_utc"] == "2023-06-13T00:05:00Z"

    # Origin fix provenance
    orig = data["origin_fix"]
    assert orig["storm_id"] == "2023156N10067"
    assert orig["source_dataset"] == "IBTrACS_v04r01"
    assert orig["source_agency"] == "IMD"
    assert orig["target_variable"] == "max_sustained_surface_wind"
    assert orig["wind_averaging_period"] == "3-min"
    assert orig["epistemic_status"] == "OBSERVED"

    # Active satellite frame provenance
    sat = data["active_satellite_frame"]
    assert sat is not None
    assert sat["storm_id"] == "2023156N10067"
    assert sat["source_dataset"] == "ISRO_MOSDAC_L1B"
    assert sat["source_agency"] == "ISRO"
    assert sat["target_variable"] == "calibrated_top_of_atmosphere_brightness_temperature"
    assert sat["epistemic_status"] == "OBSERVED"

    # Module A provenance
    mod_a = data["module_a"]
    assert mod_a["status"] == "SUCCESS"
    assert mod_a["storm_id"] == "2023156N10067"
    assert mod_a["source_dataset"] == "NASA_TC_IR_RETRAINED"
    assert mod_a["source_agency"] == "VAYUMARG_AI"
    assert mod_a["target_variable"] == "max_sustained_surface_wind"
    assert mod_a["wind_averaging_period"] == "1-min"
    assert mod_a["epistemic_status"] == "EXPERIMENTAL_CROSS_DOMAIN_ESTIMATE"
    assert mod_a["cross_domain_experimental_flag"] is True
    assert mod_a["cross_domain_status"] == "EXPERIMENTAL_CROSS_SENSOR_ESTIMATE"
    assert mod_a["imd_category_status"] == "NOT_COMPARABLE"
    assert "limitations" in mod_a

    # Module B provenance
    mod_b = data["module_b"]
    assert mod_b["status"] == "SUCCESS"
    assert mod_b["storm_id"] == "2023156N10067"
    assert mod_b["model_id"] == "constant_velocity_geodesic"
    assert "model_composition" in mod_b
    assert mod_b["model_composition"]["is_decoupled"] is True

    # Verification provenance
    ver = data["verification"]
    assert ver["evaluation_mode"] == "RETROSPECTIVE_VERIFICATION"
    assert ver["epistemic_status"] == "RETROSPECTIVE_VERIFICATION"
    assert "disclaimer" in ver


def test_decoupled_track_and_wind_contract():
    """Verify B3 and B1 decouple track forecasting from future wind intensity."""
    # Test B3 (Hybrid Residual)
    res_b3 = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-12T23:58:00Z",
            "model_id": "hybrid_residual",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res_b3.status_code == 200
    b3_data = res_b3.json()["module_b"]

    # Check model composition
    comp = b3_data["model_composition"]
    assert comp["is_decoupled"] is True
    assert comp["track_model_id"] == "hybrid_residual"
    assert comp["wind_model_id"] == "w0_persistence"
    assert comp["wind_model_source"] == "PERSISTENCE"
    assert "persistence fallback is never attributed" in comp["attribution_statement"].lower()

    # Check decoupled arrays
    assert "track_forecast" in b3_data
    assert len(b3_data["track_forecast"]) == 3
    assert b3_data["track_forecast"][0]["track_model_id"] == "hybrid_residual"

    assert "wind_forecast" in b3_data
    assert len(b3_data["wind_forecast"]) == 3
    assert b3_data["wind_forecast"][0]["wind_model_source"] == "PERSISTENCE"
    assert b3_data["wind_forecast"][0]["wind_model_id"] == "w0_persistence"

    # Test B2 (Learned Track GRU)
    res_b2 = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-12T23:58:00Z",
            "model_id": "learned_track_gru",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res_b2.status_code == 200
    b2_data = res_b2.json()["module_b"]
    comp_b2 = b2_data["model_composition"]
    assert comp_b2["track_model_id"] == "learned_track_gru"
    assert comp_b2["wind_model_id"] == "b2_learned_gru"
    assert comp_b2["wind_model_source"] == "NEURAL_GRU"
    assert comp_b2["wind_averaging_period"] == "1-min"


def test_scenario_1_ordinary_storm_remal():
    """Verify Scenario 1: Cyclone REMAL (May 2024, Bay of Bengal, after 18:07:16Z scan end)."""
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "REMAL",
            "issue_time_utc": "2024-05-26T18:10:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["storm_name"] == "REMAL"
    assert data["season_year"] == 2024

    # Authentic single-frame crop present
    sat = data["active_satellite_frame"]
    assert sat is not None
    assert "REMAL_20240526_1802_MULTICHANNEL.h5" in sat["crop_filename"]

    # Module A evaluated
    assert data["module_a"]["status"] == "SUCCESS"
    assert data["module_a"]["intensity"]["native_averaging_period"] == "1-min"

    # Module B forward trajectory toward Bangladesh landfall
    assert data["module_b"]["status"] == "SUCCESS"
    assert len(data["module_b"]["forecast_points"]) == 3

    # Retrospective verification evaluated against subsequent fixes
    ver = data["verification"]
    assert ver is not None
    assert len(ver["horizons"]) >= 1


def test_scenario_2_recurving_storm_biparjoy():
    """Verify Scenario 2: Cyclone BIPARJOY (June 2023, Arabian Sea, after 2358 scan end 00:02:47Z)."""
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:05:00Z",
            "model_id": "hybrid_residual",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["storm_name"] == "BIPARJOY"
    assert data["module_a"]["status"] == "SUCCESS"
    assert data["module_b"]["status"] == "SUCCESS"

    # Multi-horizon verification
    ver = data["verification"]
    assert len(ver["horizons"]) == 3
    leads = [h["lead_time_hours"] for h in ver["horizons"]]
    assert leads == [6, 12, 24]
    for h in ver["horizons"]:
        assert h["observed_status"] == "OBSERVED"
        assert h["track_error_km"] is not None
        assert h["track_error_km"] >= 0.0


def test_scenario_3_missing_data_zero_synthesis():
    """Verify Scenario 3: Clean handling of missing overpasses and missing observations without synthesis."""
    # 1. Storm with no satellite overpass at genesis
    res_tau = client.post(
        "/api/replay/step",
        json={
            "storm_name": "TAUKTAE",
            "issue_time_utc": "2021-05-17T12:00:00Z",
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res_tau.status_code == 200
    data_tau = res_tau.json()
    assert data_tau["active_satellite_frame"] is None
    assert data_tau["module_a"]["status"] in ["NO_CAUSAL_SATELLITE_FRAME", "NO_SATELLITE_OVERPASS"]
    assert data_tau["module_a"]["epistemic_status"] == "UNAVAILABLE"

    # 2. Replay step at the final fix of a storm where future observations are MISSING
    timeline_res = client.get("/api/replay/timeline?storm_name=REMAL")
    assert timeline_res.status_code == 200
    timeline = timeline_res.json()["timeline"]
    last_fix_time = timeline[-1]["time_utc"]

    res_last = client.post(
        "/api/replay/step",
        json={
            "storm_name": "REMAL",
            "issue_time_utc": last_fix_time,
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res_last.status_code == 200
    data_last = res_last.json()
    ver_last = data_last["verification"]
    assert ver_last is not None
    # All future horizons must be explicitly tagged MISSING, zero synthesized ground truth
    assert len(ver_last["horizons"]) == 3
    for h in ver_last["horizons"]:
        assert h["observed_status"] == "MISSING"
        assert h["observed_latitude"] is None
        assert h["observed_longitude"] is None
        assert h["track_error_km"] is None
        assert h["wind_error_knots"] is None
        assert h["epistemic_status"] == "RETROSPECTIVE_VERIFICATION_UNAVAILABLE"


def test_strict_temporal_leakage_shield():
    """Verify that all historical track points strictly satisfy observation_time <= issue_time."""
    issue_t = "2023-06-12T00:00:00Z"
    res = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_t,
            "model_id": "constant_velocity_geodesic",
            "include_verification": True,
            "agency": "IMD",
        },
    )
    assert res.status_code == 200
    data = res.json()
    for fix in data["historical_track"]:
        t = fix["observation_time_utc"]
        assert t <= issue_t, f"Temporal leakage detected: fix {t} > issue time {issue_t}"


def test_production_checkpoint_immutability():
    """Verify that all production checkpoints in models/vayumarg/ remain completely unmodified."""
    registry_file = ROOT_DIR / "reports" / "consolidation" / "U2" / "MODEL_REGISTRY.json"
    assert registry_file.is_file(), "MODEL_REGISTRY.json not found."

    with open(registry_file, "r", encoding="utf-8") as f:
        registry = json.load(f)

    # Check top production checkpoints
    models = registry.get("models", {})
    verified_count = 0
    for m_id, meta in models.items():
        ckpt_rel_path = meta.get("checkpoint_path")
        if ckpt_rel_path:
            ckpt_path = ROOT_DIR / ckpt_rel_path
            assert ckpt_path.is_file(), f"Expected checkpoint file {ckpt_path} missing!"
            actual_sha = compute_file_sha256(ckpt_path)
            expected_sha = meta.get("trusted_sha256")
            assert actual_sha == expected_sha, f"Checkpoint mutation detected in {ckpt_rel_path}!"
            verified_count += 1

    assert verified_count >= 3, f"Expected at least 3 verified checkpoints, found {verified_count}"
