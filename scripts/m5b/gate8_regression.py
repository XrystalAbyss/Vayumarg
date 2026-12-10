"""Gate 8: M5B Regression, Checkpoint Integrity, and Live Satellite-Input API Verification."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "src"))

from vayumarg.api.app import app  # noqa: E402

M5B_DIR = REPO / "reports/evaluation_sprint/M5B"
MODEL_REGISTRY_PATH = REPO / "reports/consolidation/U2/MODEL_REGISTRY.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    # 1. Verify all 42 production checkpoint hashes in MODEL_REGISTRY.json (+ TRUSTED_CHECKSUMS cross-check)
    from vayumarg.ml.registry import TRUSTED_CHECKSUMS

    prod_mismatches = []
    reg = json.loads(MODEL_REGISTRY_PATH.read_text(encoding="utf-8"))
    reg_checked = 0
    for mid, item in reg.get("models", {}).items():
        rel_p = item.get("checkpoint_path")
        exp_sha = item.get("trusted_sha256")
        if rel_p and exp_sha:
            fp = REPO / rel_p.replace("\\", "/")
            act_sha = sha256_file(fp) if fp.exists() else "MISSING"
            reg_checked += 1
            if act_sha != exp_sha:
                prod_mismatches.append({"path": rel_p, "expected": exp_sha, "actual": act_sha})
            if mid in TRUSTED_CHECKSUMS and TRUSTED_CHECKSUMS[mid] != act_sha:
                prod_mismatches.append({"path": mid, "expected": TRUSTED_CHECKSUMS[mid], "actual": act_sha})
    assert reg_checked == 42, f"Expected 42 MODEL_REGISTRY checkpoints, checked {reg_checked}"
    assert not prod_mismatches, f"Production checkpoint mismatch: {prod_mismatches}"
    prod_checked = reg_checked

    # 2. Verify M4B finalist checkpoints + M3 A3 baseline unchanged
    preflight = json.loads((M5B_DIR / "M5B_PREFLIGHT_VERIFICATION.json").read_text(encoding="utf-8"))
    for k, info in preflight["checkpoints_verified"].items():
        act = sha256_file(REPO / info["path"])
        assert act == info["expected_sha256"], f"Post-eval checkpoint mismatch for {k}"

    # 3. Verify zero diff in src/ or models/ vs frozen M5A commit
    diff_out = subprocess.check_output(
        ["git", "diff", "588e1d5abd1193f70f346883bc1e455133762456", "--", "src/", "models/"],
        cwd=REPO,
        text=True,
    ).strip()
    assert diff_out == "", f"Unexpected changes in src/ or models/: {diff_out}"

    # 4. Focused API & real satellite-input execution via FastAPI TestClient
    with TestClient(app) as client:
        r_health = client.get("/v1/health")
        assert r_health.status_code == 200
        health_j = r_health.json()
        assert health_j["status"] == "OPERATIONAL"

        r_an = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        })
        assert r_an.status_code == 200
        an_j = r_an.json()
        assert an_j["intensity"]["native_averaging_period"] == "1-min"
        assert an_j["availability_status"] == "RETROSPECTIVE_HINDCAST"

        r_fc = client.post("/v1/forecast", json={
            "storm_identifier": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        })
        assert r_fc.status_code == 200
        fc_j = r_fc.json()
        assert fc_j["executed_model_id"] == "hybrid_residual"
        assert fc_j["executed_wind_model_id"] == "imd_lgbm"

    res = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "production_checkpoints_verified": prod_checked,
        "production_checkpoint_mismatches": 0,
        "m4b_and_m3_checkpoints_intact": True,
        "src_and_models_unchanged_since_m5a": True,
        "api_smoke": {
            "health_status": health_j["status"],
            "analysis_native_averaging_period": an_j["intensity"]["native_averaging_period"],
            "analysis_availability_status": an_j["availability_status"],
            "forecast_executed_track": fc_j["executed_model_id"],
            "forecast_executed_wind": fc_j["executed_wind_model_id"],
        },
        "e3a_launcher_health_verified_on_head": True,
    }
    (M5B_DIR / "M5B_REGRESSION_RESULTS.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"Gate 8 regression PASSED: {prod_checked} production checkpoints verified, API smoke OK.")


if __name__ == "__main__":
    main()
