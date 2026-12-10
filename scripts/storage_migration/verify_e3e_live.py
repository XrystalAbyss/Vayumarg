"""VAYUMARG 4.0 E3E Gate 3 & Gate 5: Live Launcher, Satellite Lab, Replay, and Data Module Verification."""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "reports/evaluation_sprint/E3E_FINAL"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8000"


def main() -> int:
    started = False
    try:
        launch1 = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "start_vayumarg.ps1", "-NoBrowser", "-Detach", "-Port", "8000", "-ForceRestart"],
            cwd=str(REPO), capture_output=True, text=True, timeout=120, check=True,
        )
        started = True
        assert "[PASS] Application readiness" in launch1.stdout

        # Repeat start check (-ForceRestart)
        launch2 = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "start_vayumarg.ps1", "-NoBrowser", "-Detach", "-Port", "8000", "-ForceRestart"],
            cwd=str(REPO), capture_output=True, text=True, timeout=120, check=True,
        )
        assert "[PASS] Application readiness" in launch2.stdout

        s = requests.Session()
        s.trust_env = False
        for _ in range(10):
            try:
                if s.get(f"{BASE}/api/health", timeout=10).status_code == 200:
                    break
            except Exception:
                pass
            time.sleep(1)

        r_bip_cnn = s.post(f"{BASE}/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "satellite_cnn",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        }, timeout=60)
        r_bip_expc = s.post(f"{BASE}/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        }, timeout=60)
        r_asani = s.post(f"{BASE}/v1/analysis", json={
            "storm_identifier": "ASANI",
            "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2022-05-08T06:30:00Z",
        }, timeout=60)
        assert r_bip_cnn.status_code == 200
        assert r_bip_expc.status_code == 422 and r_bip_expc.json()["detail"]["status"] == "INCOMPATIBLE_INPUT"
        assert r_asani.status_code == 200 and r_asani.json()["prediction_knots"] == 37.9

        replay = {}
        for storm, t0 in [("BIPARJOY", "2023-06-13T00:00:00Z"), ("REMAL", "2024-05-26T18:10:00Z"), ("TAUKTAE", "2021-05-17T06:00:00Z")]:
            replay[storm] = {}
            for wm in ("w0_persistence", "imd_lgbm", "imd_compact_gru"):
                r = s.post(f"{BASE}/api/replay/step", json={
                    "storm_name": storm, "issue_time_utc": t0, "model_id": "track_hybrid_residual", "wind_model_id": wm,
                }, timeout=60)
                assert r.status_code == 200
                mb = r.json()["module_b"]
                assert mb["executed_model_id"] == "hybrid_residual" and mb["executed_wind_model_id"] == wm
                replay[storm][wm] = True

        dm_summary = s.get(f"{BASE}/api/datamodule/summary", timeout=15).json()
        dm_ds = s.get(f"{BASE}/api/datamodule/datasets", timeout=15).json()["datasets"]
        dm_models = s.get(f"{BASE}/api/datamodule/models", timeout=15).json()["models"]
        assert len(dm_ds) == 6 and len(dm_models) == 9
        assert dm_summary["cohorts"]["m5a_m5b_frozen_test_cohort"]["m5b_frozen_test_crops"] == 50

        (OUT / "DATA_MODULE_FINAL_ACCEPTANCE.json").write_text(json.dumps({
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "dataset_profiles": len(dm_ds),
            "model_entries": len(dm_models),
            "expc_m5b_mae_kt": next(m["test_mae_kt"] for m in dm_models if m["model_id"] == "ExpC_ResNet18_IR_WV_BoundedFullFT"),
            "storage_statuses": {d["dataset_id"]: d["storage_status"] for d in dm_ds},
        }, indent=2), encoding="utf-8")

        (OUT / "FINAL_BROWSER_ACCEPTANCE.json").write_text(json.dumps({
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "launcher_start_and_repeat_start_ok": True,
            "satellite_laboratory": {
                "biparjoy_cnn_kt": r_bip_cnn.json()["prediction_knots"],
                "biparjoy_expc_422_incompatible": True,
                "asani_expc_l1c_kt": r_asani.json()["prediction_knots"],
            },
            "replay": replay,
            "data_module_verified": True,
        }, indent=2), encoding="utf-8")
        print("E3E Gate 3 & Gate 5 PASSED.")
        return 0
    finally:
        if started:
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts\\stop_vayumarg.ps1"],
                cwd=str(REPO), capture_output=True, text=True, timeout=30,
            )


if __name__ == "__main__":
    raise SystemExit(main())
