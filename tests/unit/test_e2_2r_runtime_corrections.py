"""Phase E2.2R Live Black-Box Regression & Runtime Corrections Test Suite."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from vayumarg.api.server import app
from vayumarg.ml.experimental_e2 import ExperimentalWindRunner, compute_sha256
from vayumarg.services.cyclone_service import CycloneService

REPO_ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)


def test_p0a_replay_scenarios_and_timelines_return_200():
    r_scen = client.get("/api/replay/scenarios")
    assert r_scen.status_code == 200
    scens = r_scen.json()
    assert isinstance(scens, list) and len(scens) >= 2

    for storm in ("BIPARJOY", "REMAL"):
        r_tl = client.get("/api/replay/timeline", params={"storm_name": storm})
        assert r_tl.status_code == 200, r_tl.text
        body = r_tl.json()
        assert body["storm_name"] == storm
        assert isinstance(body["timeline"], list) and len(body["timeline"]) > 10


def test_p0b_unknown_models_rejected():
    r1 = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "nonexistent_track_model",
        },
    )
    assert r1.status_code in (400, 422)

    r2 = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "wind_model_id": "nonexistent_wind_model",
        },
    )
    assert r2.status_code == 422

    r3 = client.post(
        "/v1/forecast",
        json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "nonexistent_track_model",
        },
    )
    assert r3.status_code in (400, 422)


def test_p0b_b3_selected_equals_b3_executed():
    r = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "w0_persistence",
        },
    )
    assert r.status_code == 200, r.text
    mod_b = r.json()["module_b"]
    assert mod_b["requested_model_id"] == "track_hybrid_residual"
    assert mod_b["resolved_model_id"] == "hybrid_residual"
    assert mod_b["executed_model_id"] == "hybrid_residual"
    assert mod_b["checkpoint_sha256"] == "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"


def test_p0b_p0c_wind_model_selection_real_numeric_parity_offline_biparjoy():
    issue_iso = "2023-06-13T00:00:00Z"
    issue_dt = datetime.fromisoformat(issue_iso.replace("Z", "+00:00"))
    storm = CycloneService.get_storm("BIPARJOY")
    imd_obs = [
        o for o in storm["observations"]
        if o.get("source_agency") == "IMD" and o.get("wind_averaging_period") == "3-min"
    ]
    assert len(imd_obs) >= 10
    runner = ExperimentalWindRunner()
    direct_lgbm = runner.predict("imd_lgbm", imd_obs, issue_dt, agency="IMD")
    direct_gru = runner.predict("imd_compact_gru", imd_obs, issue_dt, agency="IMD")
    assert direct_lgbm["status"] == "SUCCESS"
    assert direct_gru["status"] == "SUCCESS"

    # 1. w0_persistence (and legacy b0_persistence boundary mapping)
    for req_w in ("w0_persistence", "b0_persistence"):
        r_w0 = client.post(
            "/api/replay/step",
            json={
                "storm_name": "BIPARJOY",
                "issue_time_utc": issue_iso,
                "model_id": "track_hybrid_residual",
                "wind_model_id": req_w,
            },
        )
        assert r_w0.status_code == 200, r_w0.text
        mb0 = r_w0.json()["module_b"]
        assert mb0["executed_wind_model_id"] == "w0_persistence"
        assert len(mb0["wind_forecast"]) == 3
        origin_w = mb0["origin_fix"]["wind_knots"]
        for h in mb0["wind_forecast"]:
            assert h["executed_wind_model_id"] == "w0_persistence"
            assert h["prediction_source"] == "PERSISTENCE"
            assert h["prediction_kt"] == origin_w

    # 2. imd_lgbm -> primary wind_forecast equals LightGBM.predict() at +6h, +12h, +24h
    r_lgbm = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        },
    )
    assert r_lgbm.status_code == 200, r_lgbm.text
    mb_lgbm = r_lgbm.json()["module_b"]
    assert mb_lgbm["wind_status"] == "SUCCESS"
    assert mb_lgbm["executed_wind_model_id"] == "imd_lgbm"
    assert mb_lgbm["wind_checkpoint_sha256"] == direct_lgbm["checkpoint_sha256"]
    lgbm_vals = [h["prediction_kt"] for h in mb_lgbm["wind_forecast"]]
    direct_lgbm_vals = [h["predicted_wind_knots"] for h in direct_lgbm["horizons"]]
    assert lgbm_vals == direct_lgbm_vals
    assert any(v != mb_lgbm["origin_fix"]["wind_knots"] for v in lgbm_vals)
    for h in mb_lgbm["wind_forecast"]:
        for key in (
            "requested_wind_model_id",
            "executed_wind_model_id",
            "prediction_source",
            "checkpoint_sha256",
            "target_wind_convention",
            "wind_averaging_period",
            "forecast_valid_time_utc",
            "prediction_kt",
            "fallback_reason",
            "scientific_status",
        ):
            assert key in h

    # 3. imd_compact_gru -> primary wind_forecast equals CompactGRU.predict() at +6h, +12h, +24h
    r_gru = client.post(
        "/v1/forecast",
        json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_compact_gru",
        },
    )
    assert r_gru.status_code == 200, r_gru.text
    body_gru = r_gru.json()
    assert body_gru["executed_wind_model_id"] == "imd_compact_gru"
    assert body_gru["wind_status"] == "SUCCESS"
    gru_vals = [h["prediction_kt"] for h in body_gru["wind_forecast"]]
    direct_gru_vals = [h["predicted_wind_knots"] for h in direct_gru["horizons"]]
    assert gru_vals == direct_gru_vals
    assert any(v != body_gru["origin_fix"]["wind_knots"] for v in gru_vals)


def test_p0c_unverifiable_wind_rejected_without_masquerade():
    # FANI in demo_cache is UNVERIFIED relative to IBTrACS NI CSV; JTWC agency also rejected
    r = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
            "agency": "JTWC",
        },
    )
    assert r.status_code == 200, r.text
    mb = r.json()["module_b"]
    assert mb["wind_status"] == "INCOMPATIBLE_AGENCY_CONVENTION"
    assert mb["executed_wind_model_id"] is None
    assert mb["wind_forecast"] == []
    assert mb["wind_model_fallback_reason"]
    assert len(mb["fallback_wind_forecast"]) == 3
    assert mb["fallback_wind_forecast"][0]["prediction_source"] == "FALLBACK_PERSISTENCE"


def test_p1a_satellite_causality_and_standalone_analysis_modes():
    # Replay BIPARJOY at 00:00Z rejects 2358 (FUTURE) and 2058 (SCAN_END_UNVERIFIED); 00:05Z accepts 2358 (00:02:47Z)
    r_bip = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        },
    )
    assert r_bip.status_code == 200
    rej = {c["crop_filename"]: c["rejection_reason"] for c in r_bip.json()["module_a"]["rejected_future_crops"]}
    assert rej.get("BIPARJOY_20230612_2358_MULTICHANNEL.h5") == "FUTURE_OR_INCOMPLETE_SCAN_AT_T0"
    assert rej.get("BIPARJOY_20230612_2058_MULTICHANNEL.h5") == "SCAN_END_UNVERIFIED"

    r_bip_ok = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:05:00Z",
        },
    )
    assert r_bip_ok.status_code == 200
    assert r_bip_ok.json()["active_satellite_frame"]["crop_filename"] == "BIPARJOY_20230612_2358_MULTICHANNEL.h5"

    # Standalone /v1/analysis Mode 1: RETROSPECTIVE_IMAGE_ANALYSIS on 23:58
    r_retro = client.post(
        "/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        },
    )
    assert r_retro.status_code == 200, r_retro.text
    b_retro = r_retro.json()
    assert b_retro["availability_status"] == "RETROSPECTIVE_ARCHIVAL_ANALYSIS"
    assert b_retro["ground_truth_reference"]["available"] is False
    assert b_retro["observation_time_utc"] == b_retro["acquisition_metadata"]["scan_end_time_utc"]

    # Standalone /v1/analysis Mode 2: ISSUANCE_AWARE_ANALYSIS rejects 23:58 at 00:00Z
    r_iss_bad = client.post(
        "/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        },
    )
    assert r_iss_bad.status_code == 422
    assert r_iss_bad.json()["detail"]["causal_status"] == "FUTURE_FRAME_REJECTED"

    # Standalone /v1/analysis Mode 2: 20:58 rejected as SCAN_END_UNVERIFIED; 23:58 at 00:05Z accepted as RETROSPECTIVE_HINDCAST
    r_iss_unv = client.post(
        "/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        },
    )
    assert r_iss_unv.status_code == 422
    assert r_iss_unv.json()["detail"]["status"] == "SCAN_END_UNVERIFIED"

    r_iss_ok = client.post(
        "/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:05:00Z",
        },
    )
    assert r_iss_ok.status_code == 200, r_iss_ok.text
    b_ok = r_iss_ok.json()
    assert b_ok["availability_status"] == "RETROSPECTIVE_HINDCAST"
    assert b_ok["acquisition_metadata"]["ingestion_availability"] == "UNVERIFIED"


def test_p1b_no_harper_claim_and_checkpoints_unchanged():
    from vayumarg.module_a.service import predict_current_intensity
    res = predict_current_intensity({
        "storm_id": "BIPARJOY",
        "observation_timestamp_utc": "2023-06-12T20:58:00Z",
        "asset_reference": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
    })
    assert "HARPER_2010" not in res.imd_mapping_qualification

    reg = json.loads((REPO_ROOT / "reports" / "consolidation" / "U2" / "MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    models_obj = reg.get("models", {})
    entries = models_obj.values() if isinstance(models_obj, dict) else models_obj
    checked = 0
    for entry in entries:
        rel = entry.get("checkpoint_path") or entry.get("relative_path") or entry.get("path")
        expected = entry.get("trusted_sha256") or entry.get("actual_sha256") or entry.get("sha256")
        if rel and expected:
            p = REPO_ROOT / rel
            assert p.is_file(), f"Missing registered checkpoint: {p}"
            assert compute_sha256(p) == expected
            checked += 1
    assert checked >= 3
