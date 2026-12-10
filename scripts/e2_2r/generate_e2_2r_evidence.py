"""Generate Phase E2.2R black-box verification evidence JSONs from real FastAPI TestClient calls."""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from vayumarg.api.server import app
from vayumarg.ml.experimental_e2 import ExperimentalWindRunner, compute_sha256
from vayumarg.services.cyclone_service import CycloneService

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "reports" / "evaluation_sprint" / "E2_2R"
OUT_DIR.mkdir(parents=True, exist_ok=True)

client = TestClient(app)


def run_all() -> dict[str, Any]:
    # 1. TIMELINE_ENDPOINT_TEST.json
    r_scen = client.get("/api/replay/scenarios")
    r_bip_tl = client.get("/api/replay/timeline", params={"storm_name": "BIPARJOY"})
    r_rem_tl = client.get("/api/replay/timeline", params={"storm_name": "REMAL"})
    timeline_report = {
        "scenarios_status_code": r_scen.status_code,
        "scenarios_count": len(r_scen.json()) if r_scen.status_code == 200 else 0,
        "biparjoy_timeline": {
            "status_code": r_bip_tl.status_code,
            "storm_name": r_bip_tl.json().get("storm_name") if r_bip_tl.status_code == 200 else None,
            "timeline_length": len(r_bip_tl.json().get("timeline", [])) if r_bip_tl.status_code == 200 else 0,
        },
        "remal_timeline": {
            "status_code": r_rem_tl.status_code,
            "storm_name": r_rem_tl.json().get("storm_name") if r_rem_tl.status_code == 200 else None,
            "timeline_length": len(r_rem_tl.json().get("timeline", [])) if r_rem_tl.status_code == 200 else 0,
        },
    }
    (OUT_DIR / "TIMELINE_ENDPOINT_TEST.json").write_text(json.dumps(timeline_report, indent=2), encoding="utf-8")

    # 2. WIND_MODEL_EXECUTION_PROOF.json
    issue_iso = "2023-06-13T00:00:00Z"
    issue_dt = datetime.fromisoformat(issue_iso.replace("Z", "+00:00"))
    bip_storm = CycloneService.get_storm("BIPARJOY")
    imd_obs = [
        o for o in bip_storm["observations"]
        if o.get("source_agency") == "IMD" and o.get("wind_averaging_period") == "3-min"
    ]
    runner = ExperimentalWindRunner()
    direct_lgbm = runner.predict("imd_lgbm", imd_obs, issue_dt, agency="IMD")
    direct_gru = runner.predict("imd_compact_gru", imd_obs, issue_dt, agency="IMD")

    t0 = time.perf_counter()
    r_w0 = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "w0_persistence",
        },
    )
    cold_replay_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    r_lgbm = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        },
    )
    r_gru = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_compact_gru",
        },
    )
    r_jtwc_fail = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
            "agency": "JTWC",
        },
    )
    r_unk_wind = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "wind_model_id": "unknown_wind_x",
        },
    )

    mb_w0 = r_w0.json()["module_b"]
    mb_lgbm = r_lgbm.json()["module_b"]
    mb_gru = r_gru.json()["module_b"]
    mb_fail = r_jtwc_fail.json()["module_b"]

    wind_proof = {
        "storm": "BIPARJOY",
        "issue_time_utc": issue_iso,
        "track_model_verification": {
            "requested_model_id": mb_w0["requested_model_id"],
            "resolved_model_id": mb_w0["resolved_model_id"],
            "executed_model_id": mb_w0["executed_model_id"],
            "checkpoint_sha256": mb_w0["checkpoint_sha256"],
        },
        "w0_persistence": {
            "executed_wind_model_id": mb_w0["executed_wind_model_id"],
            "predictions_kt": [h["prediction_kt"] for h in mb_w0["wind_forecast"]],
        },
        "imd_lgbm": {
            "executed_wind_model_id": mb_lgbm["executed_wind_model_id"],
            "checkpoint_sha256": mb_lgbm["wind_checkpoint_sha256"],
            "api_predictions_kt": [h["prediction_kt"] for h in mb_lgbm["wind_forecast"]],
            "direct_checkpoint_kt": [h["predicted_wind_knots"] for h in direct_lgbm["horizons"]],
            "exact_numeric_match": [h["prediction_kt"] for h in mb_lgbm["wind_forecast"]] == [h["predicted_wind_knots"] for h in direct_lgbm["horizons"]],
        },
        "imd_compact_gru": {
            "executed_wind_model_id": mb_gru["executed_wind_model_id"],
            "checkpoint_sha256": mb_gru["wind_checkpoint_sha256"],
            "api_predictions_kt": [h["prediction_kt"] for h in mb_gru["wind_forecast"]],
            "direct_checkpoint_kt": [h["predicted_wind_knots"] for h in direct_gru["horizons"]],
            "exact_numeric_match": [h["prediction_kt"] for h in mb_gru["wind_forecast"]] == [h["predicted_wind_knots"] for h in direct_gru["horizons"]],
        },
        "incompatible_agency_rejection": {
            "wind_status": mb_fail["wind_status"],
            "executed_wind_model_id": mb_fail["executed_wind_model_id"],
            "primary_wind_forecast_len": len(mb_fail["wind_forecast"]),
            "fallback_wind_forecast_len": len(mb_fail.get("fallback_wind_forecast", [])),
            "fallback_reason": mb_fail.get("wind_model_fallback_reason"),
        },
        "unknown_wind_model_status_code": r_unk_wind.status_code,
    }
    (OUT_DIR / "WIND_MODEL_EXECUTION_PROOF.json").write_text(json.dumps(wind_proof, indent=2), encoding="utf-8")

    # 3. OFFLINE_IMD_PROVENANCE_TEST.json
    sample_imd = imd_obs[-1]
    off_prov = {
        "storm": "BIPARJOY",
        "total_observations": len(bip_storm["observations"]),
        "verified_imd_observations": len(imd_obs),
        "sample_verified_observation": {
            "observation_time_utc": sample_imd.get("observation_time_utc"),
            "source_dataset": sample_imd.get("source_dataset"),
            "source_column": sample_imd.get("source_column"),
            "source_agency": sample_imd.get("source_agency"),
            "wind_averaging_period": sample_imd.get("wind_averaging_period"),
            "track_type": sample_imd.get("track_type"),
            "interpolation_status": sample_imd.get("interpolation_status"),
            "subbasin": sample_imd.get("subbasin"),
            "wind_speed_knots": sample_imd.get("wind_speed_knots"),
            "source_sha256": sample_imd.get("source_sha256"),
        },
        "unverified_fani_sample_status": CycloneService.get_storm("FANI")["observations"][0].get("provenance_status"),
    }
    (OUT_DIR / "OFFLINE_IMD_PROVENANCE_TEST.json").write_text(json.dumps(off_prov, indent=2, default=str), encoding="utf-8")

    # 4. SATELLITE_ANALYSIS_CONTRACT.json
    r_retro = client.post(
        "/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        },
    )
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
    r_iss_ok = client.post(
        "/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        },
    )
    sat_contract = {
        "retrospective_2358": {
            "status_code": r_retro.status_code,
            "availability_status": r_retro.json().get("availability_status"),
            "observation_time_utc": r_retro.json().get("observation_time_utc"),
            "predicted_wind_knots": r_retro.json().get("intensity", {}).get("predicted_wind_knots"),
            "ground_truth_available": r_retro.json().get("ground_truth_reference", {}).get("available"),
        },
        "issuance_aware_2358_rejected": {
            "status_code": r_iss_bad.status_code,
            "detail": r_iss_bad.json().get("detail"),
        },
        "issuance_aware_2058_accepted": {
            "status_code": r_iss_ok.status_code,
            "availability_status": r_iss_ok.json().get("availability_status"),
            "ingestion_availability": r_iss_ok.json().get("acquisition_metadata", {}).get("ingestion_availability"),
            "predicted_wind_knots": r_iss_ok.json().get("intensity", {}).get("predicted_wind_knots"),
        },
    }
    (OUT_DIR / "SATELLITE_ANALYSIS_CONTRACT.json").write_text(json.dumps(sat_contract, indent=2), encoding="utf-8")

    # 5. LIVE_API_ACCEPTANCE.json
    r_v1_fc = client.post(
        "/v1/forecast",
        json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": issue_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        },
    )
    r_v1_health = client.get("/v1/health")
    live_acc = {
        "v1_health_status_code": r_v1_health.status_code,
        "v1_health_status": r_v1_health.json().get("status"),
        "cold_replay_step_ms": cold_replay_ms,
        "v1_forecast_lgbm": {
            "status_code": r_v1_fc.status_code,
            "executed_model_id": r_v1_fc.json().get("executed_model_id"),
            "executed_wind_model_id": r_v1_fc.json().get("executed_wind_model_id"),
            "wind_predictions_kt": [h["prediction_kt"] for h in r_v1_fc.json().get("wind_forecast", [])],
        },
    }
    (OUT_DIR / "LIVE_API_ACCEPTANCE.json").write_text(json.dumps(live_acc, indent=2), encoding="utf-8")
    return {"timeline": timeline_report, "wind_proof": wind_proof, "live_acc": live_acc}


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=2))
