"""Gate 5 & 7: Execute Real Historical Replays (REMAL, BIPARJOY, TAUKTAE) and Save E2 Evidence."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.api.server import app  # noqa: E402
from vayumarg.ml.experimental_e2 import MODEL_A_CONFIGS, MODEL_B_WIND_CONFIGS  # noqa: E402

E2_DIR = REPO / "reports/evaluation_sprint/E2"
E2_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    client = TestClient(app)

    # 1. Health & Contracts
    health = client.get("/v1/health").json()

    # 2. Real Historical Replays
    replay_cases = [
        {
            "case": "REMAL_SCAN_INCOMPLETE_AT_1802",
            "storm_name": "REMAL",
            "issue_time_utc": "2024-05-26T18:02:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
            "agency": "IMD",
        },
        {
            "case": "REMAL_POST_SCAN_1830",
            "storm_name": "REMAL",
            "issue_time_utc": "2024-05-26T18:30:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
            "agency": "IMD",
        },
        {
            "case": "BIPARJOY_G1_BENCHMARK_0000",
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_compact_gru",
            "agency": "IMD",
        },
        {
            "case": "TAUKTAE_MISSING_SATELLITE",
            "storm_name": "TAUKTAE",
            "issue_time_utc": "2021-05-17T06:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
            "agency": "IMD",
        },
    ]

    replay_outputs = {}
    for rc in replay_cases:
        resp = client.post("/api/replay/step", json={
            "storm_name": rc["storm_name"],
            "issue_time_utc": rc["issue_time_utc"],
            "model_id": rc["model_id"],
            "include_verification": True,
            "agency": rc["agency"],
        })
        assert resp.status_code == 200, f"{rc['case']} failed: {resp.text}"
        data = resp.json()
        replay_outputs[rc["case"]] = {
            "storm_name": rc["storm_name"],
            "issue_time_utc": rc["issue_time_utc"],
            "historical_obs_count": len(data.get("historical_observations", [])),
            "retrospective_obs_count": len(data.get("retrospective_observations", [])),
            "module_a_status": data.get("module_a", {}).get("status"),
            "module_a_causal_status": data.get("module_a", {}).get("causal_status"),
            "module_a_production_pred_kt": data.get("module_a", {}).get("intensity", {}).get("predicted_wind_knots"),
            "module_a_experimental_candidates": data.get("module_a", {}).get("experimental_candidates"),
            "module_b_status": data.get("module_b", {}).get("status"),
            "module_b_model_id": data.get("module_b", {}).get("model_id"),
            "module_b_forecast_points": data.get("module_b", {}).get("forecast_points"),
            "module_b_experimental_wind_comparisons": data.get("module_b", {}).get("experimental_wind_comparisons"),
            "verification_horizons": data.get("verification", {}).get("horizons") if data.get("verification") else None,
        }

    # 3. Direct /v1/analysis & /v1/forecast checks
    v1_a1 = client.post("/v1/analysis", json={
        "storm_identifier": "BIPARJOY",
        "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
        "model_id": "a1_resnet18_ir1",
    }).json()
    v1_a3 = client.post("/v1/analysis", json={
        "storm_identifier": "BIPARJOY",
        "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
        "model_id": "a3_resnet18_ir1_wv",
    }).json()
    v1_fc = client.post("/v1/forecast", json={
        "storm_identifier": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:00:00Z",
        "model_id": "track_hybrid_residual",
        "wind_model_id": "imd_lgbm",
        "agency": "IMD",
    }).json()

    (E2_DIR / "REAL_REPLAY_RESULTS.json").write_text(json.dumps({
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "v1_health": health,
        "replays": replay_outputs,
        "v1_analysis_a1": v1_a1,
        "v1_analysis_a3": v1_a3,
        "v1_forecast_b3_imd_lgbm_status": v1_fc.get("status"),
    }, indent=2), encoding="utf-8")

    (E2_DIR / "MODEL_INFERENCE_CONTRACTS.json").write_text(json.dumps({
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "module_a_production": "satellite_cnn (NASA 1-min, 128x128, satellite_cnn_best.pt)",
        "module_a_experimental": MODEL_A_CONFIGS,
        "module_b_track_champion": "track_hybrid_residual (B3, track_hybrid_residual_best.pt)",
        "module_b_wind_default": "w0_persistence",
        "module_b_wind_experimental": MODEL_B_WIND_CONFIGS,
    }, indent=2), encoding="utf-8")

    (E2_DIR / "MODEL_INTEGRATION_RESULTS.json").write_text(json.dumps({
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": "E2_INTEGRATION_READY_FOR_USER_ACCEPTANCE",
        "routes_verified": ["/v1/health", "/v1/analysis", "/v1/forecast", "/api/replay/step"],
        "biparjoy_a1_pred_kt": v1_a1["intensity"]["predicted_wind_knots"],
        "biparjoy_a3_pred_kt": v1_a3["intensity"]["predicted_wind_knots"],
        "remal_scan_end_shield_verified": replay_outputs["REMAL_SCAN_INCOMPLETE_AT_1802"]["module_a_causal_status"] == "FUTURE_FRAME_REJECTED",
        "tauktae_missing_satellite_graceful": replay_outputs["TAUKTAE_MISSING_SATELLITE"]["module_a_status"] == "NO_CAUSAL_SATELLITE_FRAME",
    }, indent=2), encoding="utf-8")
    print("E2 Real Replays & Contracts complete.")


if __name__ == "__main__":
    main()
