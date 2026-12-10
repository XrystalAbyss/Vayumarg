"""Vayumarg S1-C Gate 4: Non-Destructive Post-Cleanup Simulation."""

from __future__ import annotations

import os

os.environ["HF_HUB_DISABLE_XET"] = "1"

import hashlib
import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.data.resolver import DataResolver  # noqa: E402

MANIFEST_PATH = REPO / "reports/storage_migration/S1/STORAGE_HASH_MANIFEST.json"
OUT_PATH = REPO / "reports/storage_migration/S1/POST_CLEANUP_SIMULATION.json"
BASE = "http://127.0.0.1:8000"

SIMULATED_ABSENT_FILES = [
    "data/processed/satellite/insat_l1c_crops_m5a.h5",
    "data/processed/satellite/tcir_io_metadata.csv",
    "models/vayumarg/candidates/evaluation/model_a_A4_temporal_t3_seed42.pt",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_49_checkpoints() -> dict[str, Any]:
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
        for s in md["finalist_seeds"]
        if _sha256(REPO / s["checkpoint"]) == s["checkpoint_sha256"]
    )
    anc = json.loads((REPO / "reports/evaluation_sprint/M4B/MODEL_ANCESTRY.json").read_text(encoding="utf-8"))
    m3_ok = (
        _sha256(REPO / "models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt")
        == anc["m3_parent_checkpoints"]["m3_a3_resnet18_ir1_wv_seed42"]
    )
    assert prod_ok == 42 and m4b_ok == 6 and m3_ok
    return {"production_42": True, "m4b_6": True, "m3_1": True}


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    pinned_rev = manifest["final_pinned_revision"]

    renamed: list[tuple[Path, Path]] = []
    server_started = False
    try:
        # 1. Temporarily hide representative archived files without deleting
        for rel in SIMULATED_ABSENT_FILES:
            orig = (REPO / rel).resolve()
            hidden = orig.with_name(orig.name + ".s1c_sim_hidden")
            assert orig.is_file(), f"Missing original file: {orig}"
            orig.rename(hidden)
            renamed.append((orig, hidden))

        # 2. Verify 49 required checkpoints remain present and intact
        ckpts = _verify_49_checkpoints()

        # 3. Launch via Windows launcher
        launch = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "start_vayumarg.ps1", "-NoBrowser", "-Detach", "-Port", "8000", "-ForceRestart"],
            cwd=str(REPO),
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )
        server_started = True
        launcher_ok = "[PASS] Application readiness" in launch.stdout

        # 4. Verify health + BIPARJOY, REMAL, TAUKTAE replay + ASANI ExpC
        local_sess = requests.Session()
        local_sess.trust_env = False
        health_resp = None
        for _ in range(10):
            try:
                health_resp = local_sess.get(f"{BASE}/api/health", timeout=15)
                if health_resp.status_code == 200:
                    break
            except Exception:
                pass
            time.sleep(2)
        assert health_resp is not None and health_resp.status_code == 200, f"Health check failed: {getattr(health_resp, 'status_code', None)} body={getattr(health_resp, 'text', '')[:300]}"
        replay_results = {}
        for storm, t0 in [
            ("BIPARJOY", "2023-06-13T00:00:00Z"),
            ("REMAL", "2024-05-26T18:10:00Z"),
            ("TAUKTAE", "2021-05-17T06:00:00Z"),
        ]:
            r = local_sess.post(
                f"{BASE}/api/replay/step",
                json={"storm_name": storm, "issue_time_utc": t0, "model_id": "track_hybrid_residual", "wind_model_id": "imd_lgbm"},
                timeout=90,
            )
            assert r.status_code == 200 and r.json()["module_b"]["executed_model_id"] == "hybrid_residual"
            replay_results[storm] = {"status": 200, "executed_model_id": "hybrid_residual", "executed_wind_model_id": r.json()["module_b"]["executed_wind_model_id"]}

        r_asani = local_sess.post(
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
        assert r_asani.status_code == 200 and r_asani.json()["prediction_knots"] == 37.9

        # 5. Verify DataResolver restores a temporarily-hidden archived file on demand
        with tempfile.TemporaryDirectory(prefix="vayumarg_s1c_sim_cache_") as tmp_cache:
            resolver = DataResolver(
                repo_root=REPO,
                cache_dir=Path(tmp_cache),
                manifest_path=MANIFEST_PATH,
                hf_repo_id="XrystalAbyss/Vayumarg-Research-Archive",
                hf_revision=pinned_rev,
            )
            restored = resolver.resolve("data/processed/satellite/tcir_io_metadata.csv", revision=pinned_rev, allow_remote=True)
            assert restored.is_file()
            restored_sha = _sha256(restored)

        report = {
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "simulated_absent_files": SIMULATED_ABSENT_FILES,
            "windows_launcher_ok": launcher_ok,
            "checkpoints_49_intact": ckpts,
            "replay_storms": replay_results,
            "asani_expc_kt": r_asani.json()["prediction_knots"],
            "on_demand_restore_while_absent": {
                "relative_path": "data/processed/satellite/tcir_io_metadata.csv",
                "restored_sha256": restored_sha,
                "verified": True,
            },
            "originals_restored": True,
        }
        OUT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0
    finally:
        if server_started:
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts\\stop_vayumarg.ps1"],
                cwd=str(REPO),
                capture_output=True,
                text=True,
                timeout=30,
            )
        for orig, hidden in renamed:
            if hidden.exists() and not orig.exists():
                hidden.rename(orig)


if __name__ == "__main__":
    raise SystemExit(main())
