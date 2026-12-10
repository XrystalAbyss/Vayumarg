"""Gate 4: Execute One-Time Frozen-Checkpoint Evaluation on the 50 M5A Test Crops."""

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

M5B_DIR = REPO / "reports/evaluation_sprint/M5B"
M5A_CSV = REPO / "data/processed/datasets_m5a/dataset_a_insat_m5a_splits.csv"
M5A_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m5a.h5"


def main() -> None:
    preflight = json.loads((M5B_DIR / "M5B_PREFLIGHT_VERIFICATION.json").read_text(encoding="utf-8"))
    protocol = json.loads((M5B_DIR / "FROZEN_EVALUATION_PROTOCOL.json").read_text(encoding="utf-8"))
    assert preflight["preflight_passed"] is True

    df = pd.read_csv(M5A_CSV)
    te_df = df[df["split"] == "test"].copy().reset_index(drop=True)
    assert len(te_df) == 50

    with h5py.File(M5A_H5, "r") as hf:
        raw_all = hf["crops"][:]
    # Channel 0 = IMG_TIR1 (K), Channel 2 = IMG_WV (K)
    raw_te = raw_all[te_df["h5_index"].values][:, :, :, [0, 2]]
    norm_te = normalize_ir_wv(raw_te, channels=2)
    x_te = F.interpolate(
        torch.from_numpy(norm_te).permute(0, 3, 1, 2),
        size=(224, 224),
        mode="bilinear",
        align_corners=False,
    )

    h5_sha = preflight["datasets_verified"]["m5a_h5_sha256"]
    prep_hash = protocol["input_processing_hash"]
    storms_meta = preflight["cohort_verified"]["storms"]

    rows: list[dict[str, Any]] = []
    latencies: dict[str, dict[str, float]] = {}

    for key, info in preflight["checkpoints_verified"].items():
        mid = info["model_id"]
        seed = int(info["seed"])
        ckpt_p = REPO / info["path"]
        ckpt_sha = info["actual_sha256"]

        lat_map: dict[str, float] = {}
        preds_final: np.ndarray | None = None
        err_reason = ""
        inf_status = "SUCCESS"

        devices = ("cpu", "cuda") if torch.cuda.is_available() else ("cpu",)
        for dev_str in devices:
            dev = torch.device(dev_str)
            try:
                dropout = 0.25 if mid != "M3_A3_resnet18_ir1_wv_seed42" else 0.2
                m = build_backbone("resnet18", 2, dropout=dropout, pretrained=False).to(dev)
                m.load_state_dict(torch.load(ckpt_p, map_location=dev, weights_only=True))
                m.eval()
                t0 = time.perf_counter()
                with torch.no_grad():
                    out = m(x_te.to(dev)).squeeze(-1).cpu().numpy()
                lat_map[dev_str] = round((time.perf_counter() - t0) * 1000.0 / len(te_df), 3)
                if dev_str == "cpu" or preds_final is None:
                    preds_final = out
            except Exception as exc:
                inf_status = "FAILED"
                err_reason = f"{type(exc).__name__}: {exc}"

        latencies[key] = lat_map
        cpu_ms = lat_map.get("cpu", 0.0)

        for i, r in te_df.iterrows():
            sid = str(r["storm_id"])
            gt = float(r["usa_wind_kt"])
            pred_v = float(preds_final[i]) if (preds_final is not None and np.isfinite(preds_final[i])) else None
            abs_err = round(abs(pred_v - gt), 4) if pred_v is not None else np.nan
            ttype = ",".join(storms_meta[sid]["track_type"])
            rows.append({
                "storm_id": sid,
                "storm_name": str(r["storm_name"]),
                "basin": str(r["basin"]),
                "source_granule": Path(str(r["source_file"])).name,
                "scan_start_time_utc": str(r["scan_start_time_utc"]),
                "scan_end_time_utc": str(r["scan_end_time_utc"]),
                "label_time_utc": str(r["best_track_match_time"]),
                "label_source_column": "USA_WIND",
                "track_type": ttype,
                "iflag": str(r["iflag"]),
                "ground_truth_kt": gt,
                "model_id": mid,
                "seed": seed,
                "checkpoint_sha256": ckpt_sha,
                "source_dataset_sha256": h5_sha,
                "input_processing_hash": prep_hash,
                "prediction_kt": round(pred_v, 4) if pred_v is not None else np.nan,
                "absolute_error_kt": abs_err,
                "inference_status": inf_status if pred_v is not None else "FAILED",
                "error_reason": err_reason if pred_v is None else "",
                "elapsed_ms": cpu_ms,
            })

    out_df = pd.DataFrame(rows)
    assert len(out_df) == 350, f"Expected 350 rows, got {len(out_df)}"
    out_df.to_csv(M5B_DIR / "M5B_PER_SAMPLE_PREDICTIONS.csv", index=False)
    print(f"Gate 4 complete: {len(out_df)} prediction rows written.")
    print("Latencies (ms/crop):", json.dumps(latencies, indent=2))


if __name__ == "__main__":
    main()
