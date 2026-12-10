"""E3B Live HTTP API & Experimental ExpC Acceptance Script against http://127.0.0.1:8000."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE = "http://127.0.0.1:8000"
REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/E3B"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def timed_get(path: str, params: dict[str, Any] | None = None) -> tuple[int, Any, float]:
    t0 = time.perf_counter()
    r = requests.get(f"{BASE}{path}", params=params, timeout=60)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text
    return r.status_code, body, ms


def timed_post(path: str, payload: dict[str, Any]) -> tuple[int, Any, float]:
    t0 = time.perf_counter()
    r = requests.post(f"{BASE}{path}", json=payload, timeout=120)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text
    return r.status_code, body, ms


def main() -> None:
    perf: list[dict[str, Any]] = []
    st_h, health, ms_h = timed_get("/v1/health")
    perf.append({"endpoint": "GET /v1/health", "status": st_h, "latency_ms": ms_h})
    assert st_h == 200 and health["version"] == "4.0.0", health
    assert health["satellite_crops_scope"] == "DEMO_AND_REPLAY_SHOWCASE_INVENTORY"

    # 1. Test ExpC, satellite_cnn, and unknown model rejection on BIPARJOY & REMAL
    expc_cases: dict[str, Any] = {}
    for storm, crop, t0_iso in [
        ("BIPARJOY", "BIPARJOY_20230612_2058_MULTICHANNEL.h5", "2023-06-13T00:00:00Z"),
        ("REMAL", "REMAL_20240526_1802_MULTICHANNEL.h5", "2024-05-26T18:10:00Z"),
    ]:
        st_p, prod_r, ms_p = timed_post("/v1/analysis", {
            "storm_identifier": storm,
            "satellite_asset_ref": crop,
            "model_id": "satellite_cnn",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": t0_iso,
        })
        perf.append({"endpoint": f"POST /v1/analysis ({storm}, satellite_cnn)", "status": st_p, "latency_ms": ms_p})
        assert st_p == 200 and prod_r["executed_model_id"] == "satellite_cnn"

        st_e, expc_r, ms_e = timed_post("/v1/analysis", {
            "storm_identifier": storm,
            "satellite_asset_ref": crop,
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": t0_iso,
        })
        perf.append({"endpoint": f"POST /v1/analysis ({storm}, ExpC)", "status": st_e, "latency_ms": ms_e})
        assert st_e == 200
        assert expc_r["requested_model_id"] == "ExpC_ResNet18_IR_WV_BoundedFullFT"
        assert expc_r["executed_model_id"] == "ExpC_ResNet18_IR_WV_BoundedFullFT"
        assert expc_r["model_status"] == "EXPERIMENTAL_CANDIDATE"
        assert expc_r["wind_convention"] == "JTWC_1min"
        assert expc_r["ensemble_method"] == "arithmetic_mean_3_seeds"
        assert len(expc_r["checkpoint_sha256s"]) == 3
        assert expc_r["confidence_interval_status"] == "UNAVAILABLE_UNCALIBRATED"
        assert prod_r["prediction_knots"] != expc_r["prediction_knots"]

        expc_cases[storm] = {
            "production_baseline": {
                "executed_model_id": prod_r["executed_model_id"],
                "prediction_knots": prod_r["prediction_knots"],
                "wind_convention": prod_r["wind_convention"],
                "latency_ms": ms_p,
            },
            "expc_candidate": {
                "requested_model_id": expc_r["requested_model_id"],
                "executed_model_id": expc_r["executed_model_id"],
                "model_status": expc_r["model_status"],
                "ensemble_method": expc_r["ensemble_method"],
                "checkpoint_sha256s": expc_r["checkpoint_sha256s"],
                "seed_predictions_knots": expc_r["seed_predictions_knots"],
                "prediction_knots": expc_r["prediction_knots"],
                "wind_convention": expc_r["wind_convention"],
                "availability_status": expc_r["availability_status"],
                "scan_start_time_utc": expc_r["scan_start_time_utc"],
                "scan_end_time_utc": expc_r["scan_end_time_utc"],
                "confidence_interval_status": expc_r["confidence_interval_status"],
                "latency_ms": ms_e,
            },
        }

    # Unknown model rejection check (no silent fallback)
    st_unk, unk_r, ms_unk = timed_post("/v1/analysis", {
        "storm_identifier": "BIPARJOY",
        "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
        "model_id": "nonexistent_model_xyz",
        "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
    })
    perf.append({"endpoint": "POST /v1/analysis (unknown_model_rejection)", "status": st_unk, "latency_ms": ms_unk})
    assert st_unk == 422

    # 2. Historical Replay & Module B workflows across BIPARJOY, REMAL, TAUKTAE
    journey: dict[str, Any] = {}
    attribution: dict[str, Any] = {}
    for storm, t0_iso in [
        ("BIPARJOY", "2023-06-13T00:00:00Z"),
        ("REMAL", "2024-05-26T18:10:00Z"),
        ("TAUKTAE", "2021-05-17T06:00:00Z"),
    ]:
        st_tl, tl, ms_tl = timed_get("/api/replay/timeline", {"storm_name": storm})
        perf.append({"endpoint": f"GET /api/replay/timeline ({storm})", "status": st_tl, "latency_ms": ms_tl})
        assert st_tl == 200
        wind_runs = {}
        for wid in ("w0_persistence", "imd_lgbm", "imd_compact_gru"):
            st_s, step, ms_s = timed_post("/api/replay/step", {
                "storm_name": storm,
                "issue_time_utc": t0_iso,
                "model_id": "track_hybrid_residual",
                "wind_model_id": wid,
            })
            perf.append({"endpoint": f"POST /api/replay/step ({storm}, {wid})", "status": st_s, "latency_ms": ms_s})
            assert st_s == 200
            mb = step["module_b"]
            wind_runs[wid] = {
                "executed_track_model": mb["executed_model_id"],
                "executed_wind_model": mb["executed_wind_model_id"],
                "wind_predictions_kt": [h["prediction_kt"] for h in mb["wind_forecast"]],
            }
        journey[storm] = {"timeline_fixes": len(tl.get("observations", [])), "wind_runs": wind_runs}
        attribution[storm] = {
            "b3_track_executed": all(v["executed_track_model"] == "hybrid_residual" for v in wind_runs.values()),
            "w0_executed": wind_runs["w0_persistence"]["executed_wind_model"] == "w0_persistence",
            "lgbm_executed": wind_runs["imd_lgbm"]["executed_wind_model"] == "imd_lgbm",
            "gru_executed": wind_runs["imd_compact_gru"]["executed_wind_model"] == "imd_compact_gru",
        }

    (OUT_DIR / "EXPC_MODEL_REGISTRATION.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
        "model_status": "EXPERIMENTAL_CANDIDATE",
        "purpose": "RETROSPECTIVE_SATELLITE_INTENSITY_ESTIMATION",
        "wind_convention": "JTWC_1min",
        "ensemble_method": "arithmetic_mean_3_seeds",
        "production_default_unchanged": "satellite_cnn",
        "checkpoints": expc_cases["BIPARJOY"]["expc_candidate"]["checkpoint_sha256s"],
    }, indent=2), encoding="utf-8")

    (OUT_DIR / "LIVE_EXPERIMENTAL_INFERENCE.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "health": health,
        "cases": expc_cases,
        "unknown_model_rejection": {"status_code": st_unk, "detail": unk_r.get("detail")},
    }, indent=2), encoding="utf-8")

    (OUT_DIR / "MODEL_ATTRIBUTION_VERIFICATION.json").write_text(json.dumps(attribution, indent=2), encoding="utf-8")
    (OUT_DIR / "APPLICATION_USER_JOURNEY.json").write_text(json.dumps(journey, indent=2), encoding="utf-8")
    (OUT_DIR / "PERFORMANCE_MEASUREMENTS.json").write_text(json.dumps({"measurements": perf}, indent=2), encoding="utf-8")
    (OUT_DIR / "SCIENTIFIC_UI_CONTRACT.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "default_module_a_model": "satellite_cnn",
        "opt_in_experimental_model": "ExpC_ResNet18_IR_WV_BoundedFullFT",
        "m5b_disclosure_shown": {
            "storm_equal_mae_kt": 16.18,
            "ge_64kt_mae_kt": 23.28,
            "n_storms": 5,
            "n_observations": 50,
            "arnab_provisional": True,
            "retrospective_only": True,
            "mae_not_confidence_interval": True,
        },
        "health_version": health["version"],
        "available_satellite_crops": health["available_satellite_crops"],
        "satellite_crops_scope": health["satellite_crops_scope"],
    }, indent=2), encoding="utf-8")
    print("Live E3B API acceptance PASSED.")


if __name__ == "__main__":
    main()
