"""E3C-R Gates 1-5 Live Acceptance & Direct Frozen-Model Parity Verification."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import requests
import torch
import torch.nn.functional as F

BASE = "http://127.0.0.1:8000"
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scripts.m3.train_m3_model_a import build_backbone, normalize_ir_wv  # noqa: E402

OUT_DIR = REPO / "reports/evaluation_sprint/E3C_R"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def direct_frozen_expc_m4a_row18() -> dict[str, Any]:
    with h5py.File(REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5", "r") as hf:
        raw = hf["crops"][18:19][:, :, :, [0, 2]]  # TIR1 (0), WV (2)
    norm = normalize_ir_wv(raw, channels=2)
    x = F.interpolate(torch.from_numpy(norm).permute(0, 3, 1, 2), size=(224, 224), mode="bilinear", align_corners=False)

    ckpt_dir = REPO / "models/vayumarg/candidates/m4b"
    seeds = {}
    for s in (42, 123, 777):
        m = build_backbone("resnet18", 2, dropout=0.25, pretrained=False)
        m.load_state_dict(torch.load(ckpt_dir / f"m4b_expc_resnet18_ir_wv_boundedfullft_seed{s}.pt", map_location="cpu", weights_only=True))
        m.eval()
        with torch.no_grad():
            seeds[f"seed_{s}"] = round(float(m(x).squeeze().item()), 2)
    mean_kt = round(float(np.mean(list(seeds.values()))), 1)
    return {"seed_predictions_kt": seeds, "ensemble_mean_kt": mean_kt}


def main() -> None:
    # 1. PRODUCT_LINEAGE.json
    lineage = {}
    for fname in [
        "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
        "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
        "REMAL_20240526_1802_MULTICHANNEL.h5",
        "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
    ]:
        fp = REPO / "data/processed/satellite/crops" / fname
        with h5py.File(fp, "r") as f:
            attrs = {k: (v.decode() if isinstance(v, bytes) else (v.tolist() if hasattr(v, "tolist") else v)) for k, v in f.attrs.items()}
        lineage[fname] = {
            "crop_sha256": sha256_file(fp),
            "classification": "C_GENUINE_L1C_SGP" if "L1C_SGP" in str(attrs.get("granule_filename", "")) else "B_REPROJECTED_L1B_DERIVED",
            "attrs": attrs,
        }
    (OUT_DIR / "PRODUCT_LINEAGE.json").write_text(json.dumps(lineage, indent=2), encoding="utf-8")

    # 2. EXPC_INPUT_CONTRACT.json
    (OUT_DIR / "EXPC_INPUT_CONTRACT.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "sensor": "INSAT-3DR / INSAT-3DS Imager",
        "required_product_level": "L1C_SGP",
        "required_projection": "Mercator",
        "pixel_scale_km": 4.0,
        "wv_native_resolution_km": 8.0,
        "crop_grid": [201, 201],
        "extent_km": 804.0,
        "channels": ["TIR1", "WV"],
        "ir1_norm": "(clip(TIR1, 170, 320) - 245) / 35",
        "wv_norm": "(clip(WV, 180, 270) - 235) / 18",
        "resize": [224, 224],
        "interpolation": "bilinear (align_corners=False)",
        "architecture": "ResNet-18 (2-ch IR+WV, 3-seed arithmetic mean: 42, 123, 777)",
    }, indent=2), encoding="utf-8")

    # 3. Live API Tests
    r_h = requests.get(f"{BASE}/v1/health", timeout=30)
    assert r_h.status_code == 200 and r_h.json()["status"] == "OPERATIONAL"

    # (a) Production CNN on L1B_STD demo input
    r_prod = requests.post(f"{BASE}/v1/analysis", json={
        "storm_identifier": "BIPARJOY",
        "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
        "model_id": "satellite_cnn",
        "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
    }, timeout=30)
    assert r_prod.status_code == 200
    prod_j = r_prod.json()
    assert prod_j["executed_model_id"] == "satellite_cnn"

    # (b) ExpC on genuine L1C_SGP development crop (ASANI) + direct frozen parity
    direct_ref = direct_frozen_expc_m4a_row18()
    r_l1c_1 = requests.post(f"{BASE}/v1/analysis", json={
        "storm_identifier": "ASANI",
        "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
        "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
        "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
        "issue_time_utc": "2022-05-08T06:30:00Z",
    }, timeout=30)
    assert r_l1c_1.status_code == 200
    l1c_j = r_l1c_1.json()
    assert l1c_j["requested_model_id"] == "ExpC_ResNet18_IR_WV_BoundedFullFT"
    assert l1c_j["executed_model_id"] == "ExpC_ResNet18_IR_WV_BoundedFullFT"
    assert l1c_j["product_level"] == "L1C_SGP"
    assert abs(l1c_j["prediction_knots"] - direct_ref["ensemble_mean_kt"]) <= 0.1

    # Repeat ASANI call
    r_l1c_2 = requests.post(f"{BASE}/v1/analysis", json={
        "storm_identifier": "ASANI",
        "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
        "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
        "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
    }, timeout=30)
    assert r_l1c_2.status_code == 200
    assert r_l1c_2.json()["prediction_knots"] == l1c_j["prediction_knots"]

    (OUT_DIR / "L1C_LIVE_INFERENCE.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "crop": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
        "split": "train (development)",
        "direct_frozen_expc": direct_ref,
        "live_api_expc": {
            "requested_model_id": l1c_j["requested_model_id"],
            "executed_model_id": l1c_j["executed_model_id"],
            "product_level": l1c_j["product_level"],
            "prediction_knots": l1c_j["prediction_knots"],
            "seed_predictions_knots": l1c_j["seed_predictions_knots"],
            "checkpoint_sha256s": l1c_j["checkpoint_sha256s"],
            "scan_start_time_utc": l1c_j["scan_start_time_utc"],
            "scan_end_time_utc": l1c_j["scan_end_time_utc"],
        },
        "numeric_parity_diff_kt": round(abs(l1c_j["prediction_knots"] - direct_ref["ensemble_mean_kt"]), 3),
    }, indent=2), encoding="utf-8")

    # (c) Incompatible input tests (L1B_STD, unknown model, traversal)
    inc_tests = {}
    for label, payload in [
        ("expc_on_biparjoy_l1b", {
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        }),
        ("expc_on_remal_l1b", {
            "storm_identifier": "REMAL",
            "satellite_asset_ref": "REMAL_20240526_1802_MULTICHANNEL.h5",
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        }),
        ("unknown_model_id", {
            "storm_identifier": "ASANI",
            "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
            "model_id": "nonexistent_model",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        }),
        ("path_traversal", {
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "../pyproject.toml",
            "model_id": "satellite_cnn",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        }),
    ]:
        resp = requests.post(f"{BASE}/v1/analysis", json=payload, timeout=30)
        assert resp.status_code == 422
        inc_tests[label] = {"status_code": resp.status_code, "detail": resp.json()["detail"]}

    (OUT_DIR / "INCOMPATIBLE_INPUT_TESTS.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "tests": inc_tests,
    }, indent=2), encoding="utf-8")

    (OUT_DIR / "API_BROWSER_PARITY.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "production_cnn_biparjoy_2358_kt": prod_j["prediction_knots"],
        "expc_asani_l1c_kt": l1c_j["prediction_knots"],
        "expc_biparjoy_l1b_blocked_422": True,
        "expc_remal_l1b_blocked_422": True,
    }, indent=2), encoding="utf-8")

    print("E3C-R Live API acceptance PASSED.")
    print(f"ASANI L1C_SGP parity: direct={direct_ref['ensemble_mean_kt']} kt, live_api={l1c_j['prediction_knots']} kt")


if __name__ == "__main__":
    main()
