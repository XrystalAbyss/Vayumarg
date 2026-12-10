"""Gate 2: Execute Frozen Holdout Evaluation Exactly Once on the 21 Locked Crops."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scripts.m3.train_m3_model_a import build_backbone, normalize_ir_wv  # noqa: E402

M4C_DIR = REPO / "reports/evaluation_sprint/M4C"
M4A_CSV = REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv"
M4A_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5"


def main() -> None:
    lock_ver = json.loads((M4C_DIR / "PRE_EVALUATION_LOCK_VERIFICATION.json").read_text(encoding="utf-8"))
    proto = json.loads((M4C_DIR / "FROZEN_EVALUATION_PROTOCOL.json").read_text(encoding="utf-8"))
    assert lock_ver["preflight_passed"] is True

    df = pd.read_csv(M4A_CSV)
    te_df = df[df["split"] == "test"].copy().reset_index(drop=True)
    assert len(te_df) == 21

    with h5py.File(M4A_H5, "r") as hf:
        raw_all = hf["crops"][:]
    raw_te = raw_all[te_df["h5_index"].values][:, :, :, [0, 2]]
    norm_te = normalize_ir_wv(raw_te, channels=2)
    x_te = F.interpolate(torch.from_numpy(norm_te).permute(0, 3, 1, 2), size=(224, 224), mode="bilinear", align_corners=False)

    models_to_run: list[tuple[str, str, str, Path, str]] = []
    for key, info in lock_ver["checkpoints_verified"].items():
        if key.startswith("ExpB_"):
            mid = "ExpB_ResNet18_IR_WV_PartialFT_Bal"
            seed = key.split("_seed")[-1]
        elif key.startswith("ExpC_"):
            mid = "ExpC_ResNet18_IR_WV_BoundedFullFT"
            seed = key.split("_seed")[-1]
        else:
            mid = "M3_A3_resnet18_ir1_wv_seed42"
            seed = "42"
        models_to_run.append((key, mid, seed, REPO / info["path"], info["sha256"]))

    rows: list[dict[str, Any]] = []
    latencies: dict[str, dict[str, float]] = {}

    for key, mid, seed, ckpt_p, ckpt_sha in models_to_run:
        # Measure both CPU and CUDA latency
        lat_map: dict[str, float] = {}
        preds_final: np.ndarray | None = None
        err_reason = None
        inf_status = "SUCCESS"

        for dev_str in (("cpu", "cuda") if torch.cuda.is_available() else ("cpu",)):
            dev = torch.device(dev_str)
            try:
                m = build_backbone("resnet18", 2, dropout=0.25 if mid != "M3_A3_resnet18_ir1_wv_seed42" else 0.2, pretrained=False).to(dev)
                m.load_state_dict(torch.load(ckpt_p, map_location=dev, weights_only=True))
                m.eval()
                t0 = time.perf_counter()
                with torch.no_grad():
                    out = m(x_te.to(dev)).squeeze(-1).cpu().numpy()
                lat_map[dev_str] = round((time.perf_counter() - t0) * 1000.0 / len(te_df), 3)
                preds_final = out
            except Exception as exc:
                inf_status = "FAILED"
                err_reason = f"{type(exc).__name__}: {exc}"

        latencies[key] = lat_map
        for i, r in te_df.iterrows():
            gt = r["usa_wind_kt"]
            has_gt = pd.notna(gt) and np.isfinite(float(gt))
            pred_v = float(preds_final[i]) if (preds_final is not None and np.isfinite(preds_final[i])) else None
            abs_err = round(abs(pred_v - float(gt)), 4) if (pred_v is not None and has_gt) else None
            rows.append({
                "storm_id": str(r["storm_id"]),
                "storm_name": str(r["storm_name"]),
                "granule_id": Path(str(r["source_file"])).name,
                "scan_start_utc": str(r["scan_start_time_utc"]),
                "scan_end_utc": str(r["scan_end_time_utc"]),
                "label_time_utc": str(r["best_track_match_time"]),
                "label_source_column": "USA_WIND" if has_gt else "MISSING",
                "wind_averaging_period": "1-min",
                "ground_truth_kt": float(gt) if has_gt else np.nan,
                "model_id": mid,
                "seed": int(seed),
                "checkpoint_sha256": ckpt_sha,
                "input_processing_hash": proto["input_processing_hash"],
                "predicted_wind_kt": round(pred_v, 4) if pred_v is not None else np.nan,
                "absolute_error_kt": abs_err if abs_err is not None else np.nan,
                "inference_status": inf_status if has_gt else "MISSING_GROUND_TRUTH",
                "error_reason": err_reason if err_reason else (None if has_gt else "missing_usa_wind_kt"),
            })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(M4C_DIR / "HOLDOUT_PER_SAMPLE_PREDICTIONS.csv", index=False)
    (M4C_DIR / "HOLDOUT_LATENCIES.json").write_text(json.dumps(latencies, indent=2), encoding="utf-8")
    print(f"Gate 2 complete: {len(out_df)} prediction rows written.")


if __name__ == "__main__":
    main()
