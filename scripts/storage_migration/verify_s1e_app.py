"""Vayumarg S1-E Gate 9: Post-Cleanup Application & 49-Checkpoint Verification."""

from __future__ import annotations

import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[2]
S1E_DIR = REPO / "reports/storage_migration/S1_E"
BASE = "http://127.0.0.1:8000"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    started = False
    try:
        launch = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "start_vayumarg.ps1", "-NoBrowser", "-Detach", "-Port", "8000", "-ForceRestart"],
            cwd=str(REPO),
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )
        started = True
        assert "[PASS] Application readiness" in launch.stdout

        sess = requests.Session()
        sess.trust_env = False
        for _ in range(10):
            try:
                if sess.get(f"{BASE}/api/health", timeout=10).status_code == 200:
                    break
            except Exception:
                pass
            time.sleep(1)

        r_bip_cnn = sess.post(
            f"{BASE}/v1/analysis",
            json={
                "storm_identifier": "BIPARJOY",
                "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
                "model_id": "satellite_cnn",
                "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
            },
            timeout=60,
        )
        assert r_bip_cnn.status_code == 200, r_bip_cnn.text

        r_bip_expc = sess.post(
            f"{BASE}/v1/analysis",
            json={
                "storm_identifier": "BIPARJOY",
                "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
                "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
                "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
            },
            timeout=60,
        )
        assert r_bip_expc.status_code == 422 and r_bip_expc.json()["detail"]["status"] == "INCOMPATIBLE_INPUT", r_bip_expc.text

        r_asani = sess.post(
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
        assert r_asani.status_code == 200 and r_asani.json()["prediction_knots"] == 37.9, f"{r_asani.status_code} {r_asani.text}"

        replay = {}
        for storm, t0 in [
            ("BIPARJOY", "2023-06-13T00:00:00Z"),
            ("REMAL", "2024-05-26T18:10:00Z"),
            ("TAUKTAE", "2021-05-17T06:00:00Z"),
        ]:
            replay[storm] = {}
            for wm in ("w0_persistence", "imd_lgbm", "imd_compact_gru"):
                r = sess.post(
                    f"{BASE}/api/replay/step",
                    json={
                        "storm_name": storm,
                        "issue_time_utc": t0,
                        "model_id": "track_hybrid_residual",
                        "wind_model_id": wm,
                    },
                    timeout=60,
                )
                assert r.status_code == 200, r.text
                mb = r.json()["module_b"]
                assert mb["executed_model_id"] == "hybrid_residual"
                assert mb["executed_wind_model_id"] == wm, f"storm={storm} req={wm} got={mb.get('executed_wind_model_id')} detail={mb}"
                replay[storm][wm] = {"track": mb["executed_model_id"], "wind": mb["executed_wind_model_id"]}

        reg = json.loads((REPO / "reports/consolidation/U2/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
        prod_ok = sum(
            1
            for item in reg["models"].values()
            if _sha256(REPO / item["checkpoint_path"].replace("\\", "/")) == item["trusted_sha256"]
        )
        sel = json.loads((REPO / "reports/evaluation_sprint/M4B/SELECTED_CANDIDATES.json").read_text(encoding="utf-8"))
        m4b_ok = sum(
            1
            for md in sel["selected"].values()
            for x in md["finalist_seeds"]
            if _sha256(REPO / x["checkpoint"]) == x["checkpoint_sha256"]
        )
        anc = json.loads((REPO / "reports/evaluation_sprint/M4B/MODEL_ANCESTRY.json").read_text(encoding="utf-8"))
        m3_ok = (
            _sha256(REPO / "models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt")
            == anc["m3_parent_checkpoints"]["m3_a3_resnet18_ir1_wv_seed42"]
        )
        assert prod_ok == 42 and m4b_ok == 6 and m3_ok

        out = {
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "launcher_ok": True,
            "satellite_laboratory": {
                "biparjoy_cnn_kt": r_bip_cnn.json()["prediction_knots"],
                "biparjoy_expc_422_incompatible_input": True,
                "asani_expc_l1c_kt": r_asani.json()["prediction_knots"],
            },
            "replay": replay,
            "checkpoints_49_verified": {"production_42": prod_ok, "m4b_6": m4b_ok, "m3_1": bool(m3_ok)},
            "database_status": {
                "windows_postgresql_port_5432": "listening (host Windows service)",
                "docker_vayumarg_postgis_port_5433": "stopped (Docker Desktop not running)",
                "full_suite_note": "Prior 739/739 E3D-R baseline preserved as historical evidence; Docker-backed PostGIS tests require port 5433.",
            },
        }
        (S1E_DIR / "POST_CLEANUP_APP_ACCEPTANCE.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(json.dumps(out, indent=2))
        return 0
    finally:
        if started:
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts\\stop_vayumarg.ps1"],
                cwd=str(REPO),
                capture_output=True,
                text=True,
                timeout=30,
            )


if __name__ == "__main__":
    raise SystemExit(main())
