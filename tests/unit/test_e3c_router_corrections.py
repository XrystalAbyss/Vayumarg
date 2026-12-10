"""E3C Router Correction Tests: Asset Security, No Fabricated Outputs, Causality, and Health Contract."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from vayumarg.api.app import app


def test_gate2_satellite_asset_ref_containment() -> None:
    with TestClient(app) as client:
        for bad_ref in [
            "../models/vayumarg/vision/satellite_cnn_best.pt",
            "..\\..\\pyproject.toml",
            "C:\\Windows\\win.ini",
            "/etc/passwd",
            "subdir/BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "not_an_h5.txt",
        ]:
            r = client.post("/v1/analysis", json={
                "storm_identifier": "BIPARJOY",
                "satellite_asset_ref": bad_ref,
                "model_id": "satellite_cnn",
                "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
            })
            assert r.status_code == 422, f"Expected 422 for {bad_ref}, got {r.status_code}"
            assert r.json()["detail"]["status"] == "INVALID_SATELLITE_ASSET_REF"

        r_missing = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "NONEXISTENT_20230101_0000.h5",
            "model_id": "satellite_cnn",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        })
        assert r_missing.status_code == 404


@pytest.mark.parametrize(
    "bad_pred",
    [
        {},
        {"predicted_max_sustained_wind_knots": float("nan")},
        {"predicted_max_sustained_wind_knots": float("inf")},
        {"predicted_max_sustained_wind_knots": "75.0"},
        {"predicted_max_sustained_wind_knots": True},
        {"predicted_max_sustained_wind_knots": -5.0},
        {"predicted_max_sustained_wind_knots": 250.0},
    ],
)
def test_gate3_rejects_fabricated_or_invalid_model_outputs(bad_pred: dict) -> None:
    with patch("vayumarg.ml.vision.inference.SatelliteInferenceEngine.evaluate_insat_crop", return_value=bad_pred):
        with TestClient(app) as client:
            r = client.post("/v1/analysis", json={
                "storm_identifier": "BIPARJOY",
                "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
                "model_id": "satellite_cnn",
                "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
            })
            assert r.status_code == 502
            assert r.json()["detail"]["status"] == "INVALID_MODEL_OUTPUT"


def test_gate3_absent_category_not_invented() -> None:
    mock_pred = {"predicted_max_sustained_wind_knots": 55.0}
    with patch("vayumarg.ml.vision.inference.SatelliteInferenceEngine.evaluate_insat_crop", return_value=mock_pred):
        with TestClient(app) as client:
            r = client.post("/v1/analysis", json={
                "storm_identifier": "BIPARJOY",
                "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
                "model_id": "satellite_cnn",
                "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
            })
            assert r.status_code == 200
            j = r.json()
            assert j["prediction_knots"] == 55.0
            assert j["intensity"]["predicted_category_name"] is None


def test_gate4_storms_causal_prefix_vs_full_retrospective() -> None:
    with TestClient(app) as client:
        r_full = client.get("/v1/storms/BIPARJOY")
        assert r_full.status_code == 200
        full_j = r_full.json()
        assert full_j["summary_scope"] == "FULL_RETROSPECTIVE_STORM"
        assert full_j["has_authentic_satellite_crops"] is True

        cutoff = "2023-06-08T00:00:00Z"
        r_causal = client.get("/v1/storms/BIPARJOY", params={"up_to_time_utc": cutoff})
        assert r_causal.status_code == 200
        causal_j = r_causal.json()
        assert causal_j["summary_scope"] == "CAUSAL_PREFIX"
        assert causal_j["causal_cutoff_utc"] == "2023-06-08T00:00:00+00:00"
        assert causal_j["observations_count"] < full_j["observations_count"]
        assert causal_j["end_time_utc"] != full_j["end_time_utc"]
        assert causal_j["max_wind_observed_knots"] <= full_j["max_wind_observed_knots"]

        r_tauktae = client.get("/v1/storms/TAUKTAE")
        assert r_tauktae.status_code == 200
        assert r_tauktae.json()["has_authentic_satellite_crops"] is False


def test_gate4_forecast_issuance_mode_hides_verification_by_default() -> None:
    with TestClient(app) as client:
        r_iss = client.post("/v1/forecast", json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        })
        assert r_iss.status_code == 200
        assert r_iss.json()["forecast_mode"] == "ISSUANCE_TIME"
        assert r_iss.json()["retrospective_verification"] is None

        r_ret = client.post("/v1/forecast", json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
            "include_verification": True,
        })
        assert r_ret.status_code == 200
        assert r_ret.json()["forecast_mode"] == "RETROSPECTIVE_VERIFICATION"
        assert r_ret.json()["retrospective_verification"] is not None


def test_gate6_health_and_request_contract_validation() -> None:
    with TestClient(app) as client:
        r_h = client.get("/v1/health")
        assert r_h.status_code == 200
        hj = r_h.json()
        assert hj["status"] == "OPERATIONAL"
        assert hj["modules"]["module_b"]["checkpoints_verified"]["track_gru"] is True
        assert hj["modules"]["module_b"]["checkpoints_verified"]["track_hybrid_residual"] is True

        r_hor = client.post("/v1/forecast", json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "requested_horizons_hours": [48],
            "model_id": "track_hybrid_residual",
        })
        assert r_hor.status_code == 422
        assert r_hor.json()["detail"]["status"] == "INVALID_HORIZONS"

        r_ag = client.post("/v1/forecast", json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "agency": "JTWC",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        })
        assert r_ag.status_code == 422
        assert r_ag.json()["detail"]["status"] == "INCOMPATIBLE_AGENCY_MODEL"
