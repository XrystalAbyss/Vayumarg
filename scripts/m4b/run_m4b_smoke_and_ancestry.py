"""Gate 7: M4B Integration Smoke Tests (Development Storm Only) & MODEL_ANCESTRY.json."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import h5py
import numpy as np
import torch
import torch.nn.functional as F

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scripts.m3.train_m3_model_a import build_backbone, normalize_ir_wv, sha256_file  # noqa: E402
from vayumarg.ml.registry import TRUSTED_CHECKSUMS, compute_file_sha256  # noqa: E402

OUT_DIR = REPO / "reports/evaluation_sprint/M4B"
M3_CKPT = REPO / "models/vayumarg/candidates/m3"


def main() -> None:
    sel = json.loads((OUT_DIR / "SELECTED_CANDIDATES.json").read_text(encoding="utf-8"))
    dev_df = json.loads((OUT_DIR / "DEVELOPMENT_SPLITS.json").read_text(encoding="utf-8"))

    # Use a verified development storm INSAT crop (DITWAH, val storm, never holdout)
    import pandas as pd
    m4a_df = pd.read_csv(REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv")
    dev_row = m4a_df[m4a_df["split"] == "val"].iloc[0]
    with h5py.File(REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5", "r") as hf:
        raw_crop = hf["crops"][int(dev_row["h5_index"])][:, :, [0, 2]]

    norm = normalize_ir_wv(raw_crop[np.newaxis, ...], channels=2)
    x_224 = F.interpolate(torch.from_numpy(norm).permute(0, 3, 1, 2), size=(224, 224), mode="bilinear", align_corners=False)

    smoke_results = {}
    for cid, cinfo in sel["selected"].items():
        s42 = cinfo["finalist_seeds"][0]
        ckpt_p = REPO / s42["checkpoint"]
        ch = int(cinfo["channels"])
        arch = cinfo["arch"]

        dev_preds = {}
        for dev_str in ("cpu", "cuda") if torch.cuda.is_available() else ("cpu",):
            dev = torch.device(dev_str)
            m = build_backbone(arch, ch, dropout=0.25, pretrained=False).to(dev)
            m.load_state_dict(torch.load(ckpt_p, map_location=dev, weights_only=True))
            m.eval()
            t0 = time.perf_counter()
            with torch.no_grad():
                pred = float(m(x_224[:, :ch].to(dev)).squeeze().item())
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            dev_preds[dev_str] = {"predicted_wind_jtwc_1min_kt": round(pred, 2), "latency_ms": lat_ms}

        smoke_results[cid] = {
            "checkpoint": s42["checkpoint"],
            "checkpoint_sha256": sha256_file(ckpt_p),
            "dev_test_storm_id": str(dev_row["storm_id"]),
            "dev_test_storm_name": str(dev_row["storm_name"]),
            "acquisition_time_utc": str(dev_row["acquisition_time_utc"]),
            "scan_end_time_utc": str(dev_row["scan_end_time_utc"]),
            "label_convention": "1-min (JTWC/USA_WIND)",
            "confidence_interval_knots": None,
            "device_runs": dev_preds,
        }

    # Verify production checkpoints untouched
    prod_ok = {
        "satellite_cnn": compute_file_sha256(REPO / "models/vayumarg/vision/satellite_cnn_best.pt") == TRUSTED_CHECKSUMS["satellite_cnn"],
        "convlstm": compute_file_sha256(REPO / "models/vayumarg/vision/convlstm_best.pt") == TRUSTED_CHECKSUMS["convlstm"],
        "track_gru": compute_file_sha256(REPO / "models/vayumarg/track_gru_best.pt") == TRUSTED_CHECKSUMS["track_gru"],
    }

    (OUT_DIR / "INTEGRATION_SMOKE_TESTS.json").write_text(json.dumps({
        "generated_utc": "2026-11-29",
        "holdout_touched": False,
        "production_checkpoints_unchanged": prod_ok,
        "candidate_smoke_runs": smoke_results,
    }, indent=2), encoding="utf-8")

    ancestry = {
        "generated_utc": "2026-11-29",
        "m3_parent_checkpoints": {
            "m3_a1_resnet18_ir1_seed42": sha256_file(M3_CKPT / "m3_a1_resnet18_ir1_seed42.pt"),
            "m3_a2_efficientnet_b0_ir1_seed42": sha256_file(M3_CKPT / "m3_a2_efficientnet_b0_ir1_seed42.pt"),
            "m3_a3_resnet18_ir1_wv_seed42": sha256_file(M3_CKPT / "m3_a3_resnet18_ir1_wv_seed42.pt"),
        },
        "m4b_selected_candidates": {
            cid: {
                "parent_arch": cinfo["arch"],
                "channels": cinfo["channels"],
                "freeze_mode": cinfo["freeze_mode"],
                "seeds": cinfo["finalist_seeds"],
            }
            for cid, cinfo in sel["selected"].items()
        },
    }
    (OUT_DIR / "MODEL_ANCESTRY.json").write_text(json.dumps(ancestry, indent=2), encoding="utf-8")
    print("Gate 7 smoke tests & MODEL_ANCESTRY.json complete.")


if __name__ == "__main__":
    main()
