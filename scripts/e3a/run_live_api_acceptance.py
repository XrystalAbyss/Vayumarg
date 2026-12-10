"""E3A Live HTTP API Acceptance & Performance Test against running http://127.0.0.1:8000."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import requests

BASE = "http://127.0.0.1:8000"
REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/E3A"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def timed_get(path: str, params: dict[str, Any] | None = None) -> tuple[int, Any, float]:
    t0 = time.perf_counter()
    r = requests.get(f"{BASE}{path}", params=params, timeout=60)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text, ms


def timed_post(path: str, payload: dict[str, Any]) -> tuple[int, Any, float]:
    t0 = time.perf_counter()
    r = requests.post(f"{BASE}{path}", json=payload, timeout=120)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text, ms


def main() -> None:
    st_h, health, ms_h = timed_get("/v1/health")
    st_sc, scens, ms_sc = timed_get("/api/replay/scenarios")

    cases = [
        {"storm": "BIPARJOY", "issue_time_utc": "2023-06-13T00:00:00Z", "crop": "BIPARJOY_20230612_2058_MULTICHANNEL.h5"},
        {"storm": "REMAL", "issue_time_utc": "2024-05-26T18:10:00Z", "crop": "REMAL_20240526_1802_MULTICHANNEL.h5"},
        {"storm": "TAUKTAE", "issue_time_utc": "2021-05-17T06:00:00Z", "crop": None},
    ]

    case_results: dict[str, Any] = {}
    attribution_checks: dict[str, Any] = {}
    perf_rows: list[dict[str, Any]] = [
        {"endpoint": "GET /v1/health", "latency_ms": ms_h, "status": st_h},
        {"endpoint": "GET /api/replay/scenarios", "latency_ms": ms_sc, "status": st_sc},
    ]

    for c in cases:
        s = c["storm"]
        t0_iso = c["issue_time_utc"]
        st_tl, tl, ms_tl = timed_get("/api/replay/timeline", {"storm_name": s})
        perf_rows.append({"endpoint": f"GET /api/replay/timeline ({s})", "latency_ms": ms_tl, "status": st_tl})

        wind_runs = {}
        for w_id in ("w0_persistence", "imd_lgbm", "imd_compact_gru"):
            st_r, step, ms_r = timed_post("/api/replay/step", {
                "storm_name": s,
                "issue_time_utc": t0_iso,
                "model_id": "track_hybrid_residual",
                "wind_model_id": w_id,
            })
            perf_rows.append({"endpoint": f"POST /api/replay/step ({s}, {w_id})", "latency_ms": ms_r, "status": st_r})
            mb = step.get("module_b", {}) if isinstance(step, dict) else {}
            wind_runs[w_id] = {
                "status_code": st_r,
                "executed_model_id": mb.get("executed_model_id"),
                "track_checkpoint_sha256": mb.get("checkpoint_sha256"),
                "executed_wind_model_id": mb.get("executed_wind_model_id"),
                "wind_status": mb.get("wind_status"),
                "wind_checkpoint_sha256": mb.get("wind_checkpoint_sha256"),
                "wind_predictions_kt": [h.get("prediction_kt") for h in mb.get("wind_forecast", [])],
                "active_satellite": (step.get("active_satellite_frame") or {}).get("crop_filename") if isinstance(step, dict) else None,
            }

        # Module A standalone check when crop exists
        mod_a_res = None
        if c["crop"]:
            st_a, an, ms_a = timed_post("/v1/analysis", {
                "storm_identifier": s,
                "satellite_asset_ref": c["crop"],
                "model_id": "a3_resnet18_ir1_wv",
                "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
                "issue_time_utc": t0_iso,
            })
            perf_rows.append({"endpoint": f"POST /v1/analysis ({s})", "latency_ms": ms_a, "status": st_a})
            mod_a_res = {
                "status_code": st_a,
                "availability_status": an.get("availability_status"),
                "model_id": an.get("model", {}).get("model_id"),
                "predicted_wind_knots": an.get("intensity", {}).get("predicted_wind_knots"),
                "native_averaging_period": an.get("intensity", {}).get("native_averaging_period"),
                "scan_end_time_utc": an.get("acquisition_metadata", {}).get("scan_end_time_utc"),
            }

        # /v1/forecast check
        st_f, fc, ms_f = timed_post("/v1/forecast", {
            "storm_identifier": s,
            "issue_time_utc": t0_iso,
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        })
        perf_rows.append({"endpoint": f"POST /v1/forecast ({s}, imd_lgbm)", "latency_ms": ms_f, "status": st_f})

        case_results[s] = {
            "timeline_status": st_tl,
            "timeline_len": len(tl.get("timeline", [])) if isinstance(tl, dict) else 0,
            "replay_wind_runs": wind_runs,
            "module_a_issuance_aware": mod_a_res,
            "v1_forecast_lgbm": {
                "status_code": st_f,
                "executed_model_id": fc.get("executed_model_id") if isinstance(fc, dict) else None,
                "executed_wind_model_id": fc.get("executed_wind_model_id") if isinstance(fc, dict) else None,
                "wind_predictions_kt": [h.get("prediction_kt") for h in fc.get("wind_forecast", [])] if isinstance(fc, dict) else [],
            },
        }
        attribution_checks[s] = {
            "b3_executed": wind_runs["w0_persistence"]["executed_model_id"] == "hybrid_residual",
            "w0_executed": wind_runs["w0_persistence"]["executed_wind_model_id"] == "w0_persistence",
            "lgbm_executed": wind_runs["imd_lgbm"]["executed_wind_model_id"] == "imd_lgbm",
            "gru_executed": wind_runs["imd_compact_gru"]["executed_wind_model_id"] == "imd_compact_gru",
        }

    (OUT_DIR / "LIVE_API_ACCEPTANCE.json").write_text(json.dumps({
        "generated_utc": "2026-11-30",
        "health": {"status_code": st_h, "status": health.get("status"), "db": health.get("database_backend")},
        "scenarios_count": len(scens) if isinstance(scens, list) else 0,
    }, indent=2), encoding="utf-8")
    (OUT_DIR / "HISTORICAL_CASE_STUDIES.json").write_text(json.dumps(case_results, indent=2), encoding="utf-8")
    (OUT_DIR / "MODEL_ATTRIBUTION_CHECKS.json").write_text(json.dumps(attribution_checks, indent=2), encoding="utf-8")
    (OUT_DIR / "PERFORMANCE_MEASUREMENTS.json").write_text(json.dumps({"measurements": perf_rows}, indent=2), encoding="utf-8")
    print("Live HTTP API acceptance complete:", json.dumps(attribution_checks, indent=2))


if __name__ == "__main__":
    main()
