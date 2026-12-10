"""E3D-R Gate 4 & Gate 5 API Performance, Memory, and Journey Verification."""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests

BASE = "http://127.0.0.1:8000"
REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/E3D_R"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def get_backend_mem() -> dict[str, Any]:
    pid = int(
        subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object -First 1).OwningProcess",
            ],
            text=True,
        ).strip()
    )
    info = subprocess.check_output(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            f"$p = Get-Process -Id {pid}; $cnt = (Get-Process -Name python -ErrorAction SilentlyContinue | Measure-Object).Count; "
            f"\"$($p.ProcessName)|$([math]::Round($p.WorkingSet64/1MB,2))|$([math]::Round($p.PrivateMemorySize64/1MB,2))|$cnt\"",
        ],
        text=True,
    ).strip()
    name, ws, priv, py_cnt = info.split("|")
    vram_out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
        text=True,
    ).strip()
    g_name, g_used, g_total = [x.strip() for x in vram_out.splitlines()[0].split(",")]
    return {
        "backend_pid": pid,
        "process_name": name,
        "working_set_rss_mb": float(ws),
        "private_bytes_mb": float(priv),
        "python_process_count": int(py_cnt),
        "gpu_name": g_name,
        "vram_used_mb": float(g_used),
        "vram_total_mb": float(g_total),
    }


def main() -> None:
    health = requests.get(f"{BASE}/api/health", timeout=15)
    assert health.status_code == 200

    mem_before = get_backend_mem()

    # 1. Cold B3 + w0_persistence
    t0 = time.perf_counter()
    r_cold = requests.post(
        f"{BASE}/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "w0_persistence",
        },
        timeout=120,
    )
    cold_w0_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    assert r_cold.status_code == 200

    # 2. 10 warm B3 + w0_persistence requests for p50/p95
    warm_w0_ms = []
    for _ in range(10):
        t0 = time.perf_counter()
        rw = requests.post(
            f"{BASE}/api/replay/step",
            json={
                "storm_name": "BIPARJOY",
                "issue_time_utc": "2023-06-13T00:00:00Z",
                "model_id": "track_hybrid_residual",
                "wind_model_id": "w0_persistence",
            },
            timeout=120,
        )
        assert rw.status_code == 200
        warm_w0_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))

    # 3. LightGBM & CompactGRU warm requests
    t0 = time.perf_counter()
    r_lgbm = requests.post(
        f"{BASE}/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        },
        timeout=60,
    )
    lgbm_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    assert r_lgbm.status_code == 200 and r_lgbm.json()["module_b"]["executed_wind_model_id"] == "imd_lgbm"

    t0 = time.perf_counter()
    r_gru = requests.post(
        f"{BASE}/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_compact_gru",
        },
        timeout=60,
    )
    gru_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    assert r_gru.status_code == 200 and r_gru.json()["module_b"]["executed_wind_model_id"] == "imd_compact_gru"

    # 4. ExpC cold vs warm on ASANI L1C_SGP
    t0 = time.perf_counter()
    r_expc1 = requests.post(
        f"{BASE}/v1/analysis",
        json={
            "storm_identifier": "ASANI",
            "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2022-05-08T06:30:00Z",
        },
        timeout=60,
    )
    expc_cold_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    assert r_expc1.status_code == 200 and r_expc1.json()["prediction_knots"] == 37.9

    t0 = time.perf_counter()
    r_expc2 = requests.post(
        f"{BASE}/v1/analysis",
        json={
            "storm_identifier": "ASANI",
            "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2022-05-08T06:30:00Z",
        },
        timeout=60,
    )
    expc_warm_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    assert r_expc2.status_code == 200

    # 5. ExpC incompatible L1B_STD on BIPARJOY & default satellite_cnn on BIPARJOY
    r_bip_cnn = requests.post(
        f"{BASE}/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "satellite_cnn",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        },
        timeout=60,
    )
    assert r_bip_cnn.status_code == 200

    r_bip_expc = requests.post(
        f"{BASE}/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        },
        timeout=60,
    )
    assert r_bip_expc.status_code == 422
    assert r_bip_expc.json().get("detail", {}).get("status") == "INCOMPATIBLE_INPUT"

    mem_after = get_backend_mem()

    # 6. Replay REMAL & TAUKTAE + error cases
    for st_name, t0_iso in [("REMAL", "2024-05-26T18:10:00Z"), ("TAUKTAE", "2021-05-17T06:00:00Z")]:
        rs = requests.post(
            f"{BASE}/api/replay/step",
            json={
                "storm_name": st_name,
                "issue_time_utc": t0_iso,
                "model_id": "track_hybrid_residual",
                "wind_model_id": "imd_lgbm",
            },
            timeout=60,
        )
        assert rs.status_code == 200 and rs.json()["module_b"]["executed_model_id"] == "hybrid_residual"

    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "cold_b3_w0_ms": cold_w0_ms,
        "warm_b3_w0_batch_ms": warm_w0_ms,
        "warm_b3_w0_p50_ms": round(float(np.percentile(warm_w0_ms, 50)), 2),
        "warm_b3_w0_p95_ms": round(float(np.percentile(warm_w0_ms, 95)), 2),
        "warm_lgbm_ms": lgbm_ms,
        "warm_compact_gru_ms": gru_ms,
        "expc_cold_ms": expc_cold_ms,
        "expc_warm_ms": expc_warm_ms,
        "biparjoy_cnn_kt": r_bip_cnn.json()["prediction_knots"],
        "biparjoy_expc_error_code": "INCOMPATIBLE_INPUT",
        "asani_expc_kt": r_expc1.json()["prediction_knots"],
        "memory_before": mem_before,
        "memory_after": mem_after,
    }
    (OUT_DIR / "PERFORMANCE_FINAL.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
