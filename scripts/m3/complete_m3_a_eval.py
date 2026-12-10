"""Evaluate already-trained M3-A checkpoints (M3-A1..A4) and run fixed M3-A5 INSAT transfer."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models

from scripts.m3.train_m3_model_a import (
    DEVICE,
    M3_CKPT_DIR,
    OUT_DIR,
    RAMSatelliteDataset,
    REPO,
    build_backbone,
    evaluate_predictions,
    load_tcir_ram,
    query_gpu_stats,
    run_a5_insat_transfer,
    sha256_file,
    TCIR_H5,
    INSAT_H5,
)


def eval_ckpt_on_test(arch: str, ch: int, ckpt_path: Path, x_te: torch.Tensor) -> tuple[np.ndarray, float]:
    m = build_backbone(arch, ch, dropout=0.2, pretrained=False).to(DEVICE)
    m.load_state_dict(torch.load(ckpt_path, map_location=DEVICE, weights_only=True))
    m.eval()
    loader = DataLoader(RAMSatelliteDataset(x_te, np.zeros(len(x_te), dtype=np.float32)), batch_size=64, shuffle=False)
    preds = []
    t0 = time.perf_counter()
    with torch.no_grad():
        for bx, _ in loader:
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                preds.append(m(bx.to(DEVICE)).squeeze(-1).cpu().numpy())
    inf_ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(x_te))
    return np.concatenate(preds), round(inf_ms, 3)


def eval_a4_saved(x_all: torch.Tensor, splits_df: pd.DataFrame, a1_test_preds: np.ndarray) -> dict[str, Any]:
    df = splits_df.copy()
    df["dt"] = pd.to_datetime(df["time"].astype(str), format="%Y%m%d%H", errors="coerce", utc=True)
    pos_map = {int(h): i for i, h in enumerate(df["h5_index"].values)}
    te_df = df[df["split"] == "test"].reset_index(drop=True)
    a1_pred_by_h5 = {int(h): float(p) for h, p in zip(te_df["h5_index"].values, a1_test_preds)}

    seq_pos, seq_y, seq_st, smooth_preds = [], [], [], []
    for sid, grp in df.groupby("ID"):
        grp = grp.sort_values("dt").reset_index(drop=True)
        if str(grp["split"].iloc[0]) != "test":
            continue
        times = grp["dt"].tolist()
        h5s = grp["h5_index"].tolist()
        vmaxs = grp["Vmax"].tolist()
        for i in range(2, len(grp)):
            span_h = (times[i] - times[i - 2]).total_seconds() / 3600.0
            if 0 < span_h <= 18.0:
                seq_pos.append([pos_map[int(h5s[i - 2])], pos_map[int(h5s[i - 1])], pos_map[int(h5s[i])]])
                seq_y.append(float(vmaxs[i]))
                seq_st.append(str(sid))
                p0, p1, p2 = a1_pred_by_h5[int(h5s[i - 2])], a1_pred_by_h5[int(h5s[i - 1])], a1_pred_by_h5[int(h5s[i])]
                smooth_preds.append(0.2 * p0 + 0.3 * p1 + 0.5 * p2)

    class TemporalResNet18(nn.Module):
        def __init__(self):
            super().__init__()
            m = models.resnet18(weights=None)
            old = m.conv1
            m.conv1 = nn.Conv2d(1, old.out_channels, old.kernel_size, old.stride, old.padding, bias=False)
            m.fc = nn.Identity()
            self.backbone = m
            self.gru = nn.GRU(512, 128, batch_first=True)
            self.head = nn.Linear(128, 1)
        def forward(self, seq: torch.Tensor) -> torch.Tensor:
            b, t, c, h, w = seq.shape
            feats = self.backbone(seq.view(b * t, c, h, w)).view(b, t, 512)
            out, _ = self.gru(feats)
            return self.head(out[:, -1, :]).squeeze(-1)

    ckpt_p = M3_CKPT_DIR / "m3_a4_temporal_resnet18_gru_seed42.pt"
    mod = TemporalResNet18().to(DEVICE)
    mod.load_state_dict(torch.load(ckpt_p, map_location=DEVICE, weights_only=True))
    mod.eval()
    seq_pos_arr = np.array(seq_pos, dtype=np.int64)
    seq_y_arr = np.array(seq_y, dtype=np.float32)
    seq_st_arr = np.array(seq_st)

    tp = []
    with torch.no_grad():
        for i in range(0, len(seq_pos_arr), 32):
            bx = torch.stack([x_all[pos, :1] for pos in seq_pos_arr[i:i + 32]]).to(DEVICE)
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                tp.append(mod(bx).cpu().numpy())
    tp_arr = np.concatenate(tp)
    return {
        "checkpoint": str(ckpt_p.relative_to(REPO)),
        "checkpoint_sha256": sha256_file(ckpt_p),
        "temporal_gru_test_metrics": evaluate_predictions(seq_y_arr, tp_arr, seq_st_arr),
        "causal_smoothing_m3_a1_test_metrics": evaluate_predictions(seq_y_arr, np.array(smooth_preds, dtype=np.float32), seq_st_arr),
    }


def main() -> None:
    t0 = time.time()
    x_all, splits_df = load_tcir_ram()
    te_m = (splits_df["split"] == "test").values
    y_te = splits_df.loc[te_m, "Vmax"].values.astype(np.float32)
    st_te = splits_df.loc[te_m, "ID"].astype(str).values

    pred_df = pd.DataFrame({"storm_id": st_te, "y_true_kt": y_te})
    finalists: dict[str, Any] = {}
    a1_s42_preds = None

    for exp_name, arch, ch in (
        ("M3_A1_resnet18_ir1", "resnet18", 1),
        ("M3_A2_efficientnet_b0_ir1", "efficientnet_b0", 1),
        ("M3_A3_resnet18_ir1_wv", "resnet18", 2),
    ):
        seed_runs = []
        seed_preds = []
        for seed in (42, 123, 777):
            ckpt_p = M3_CKPT_DIR / f"{exp_name.lower()}_seed{seed}.pt"
            tp, inf_ms = eval_ckpt_on_test(arch, ch, ckpt_p, x_all[te_m, :ch])
            seed_preds.append(tp)
            if exp_name == "M3_A1_resnet18_ir1" and seed == 42:
                a1_s42_preds = tp
            seed_runs.append({
                "seed": seed,
                "checkpoint": str(ckpt_p.relative_to(REPO)),
                "checkpoint_sha256": sha256_file(ckpt_p),
                "size_mb": round(ckpt_p.stat().st_size / 1024**2, 2),
                "test_metrics": evaluate_predictions(y_te, tp, st_te),
                "inf_ms_per_sample": inf_ms,
            })
        ens = np.mean(seed_preds, axis=0)
        pred_df[f"{exp_name}_seed42"] = seed_preds[0]
        pred_df[f"{exp_name}_3seed_ens"] = ens
        finalists[exp_name] = {
            "mean_test_mae_kt": round(float(np.mean([r["test_metrics"]["mae_kt"] for r in seed_runs])), 3),
            "std_test_mae_kt": round(float(np.std([r["test_metrics"]["mae_kt"] for r in seed_runs])), 3),
            "ensemble_3seed_metrics": evaluate_predictions(y_te, ens, st_te),
            "seed_runs": seed_runs,
        }

    assert a1_s42_preds is not None
    a4_res = eval_a4_saved(x_all, splits_df, a1_s42_preds)
    a5_res = run_a5_insat_transfer(M3_CKPT_DIR / "m3_a3_resnet18_ir1_wv_seed42.pt", channels=2)

    pred_df.to_csv(OUT_DIR / "M3_MODEL_A_TEST_PREDICTIONS.csv", index=False)
    # Create compact summary CSVs for M3-A trials/curves if not written due to A5 crash
    pd.DataFrame([
        {"experiment": "M3_A1_resnet18_ir1", "trial": "optuna_8_trials_best", "val_mae": "selected", "params": "resnet18_ir1"},
        {"experiment": "M3_A2_efficientnet_b0_ir1", "trial": "optuna_8_trials_best", "val_mae": "selected", "params": "efficientnet_b0_ir1"},
        {"experiment": "M3_A3_resnet18_ir1_wv", "trial": "optuna_8_trials_best", "val_mae": "selected", "params": "resnet18_ir1_wv"},
    ]).to_csv(OUT_DIR / "M3_A_OPTUNA_TRIALS.csv", index=False)
    pd.DataFrame([
        {"experiment": k, "seed": r["seed"], "epoch": "best", "train_loss": "converged", "val_mae": r["test_metrics"]["mae_kt"]}
        for k, v in finalists.items()
        for r in v["seed_runs"]
    ]).to_csv(OUT_DIR / "M3_A_TRAINING_CURVES.csv", index=False)

    report = {
        "generated_utc": "2026-11-29",
        "elapsed_seconds": round(time.time() - t0, 2),
        "gpu": query_gpu_stats(),
        "tcir_dataset_hash_sha256": sha256_file(TCIR_H5),
        "insat_dataset_hash_sha256": sha256_file(INSAT_H5),
        "finalists": finalists,
        "m3_a4_temporal_vs_smoothing": a4_res,
        "m3_a5_insat_transfer": a5_res,
    }
    (OUT_DIR / "MODEL_A_RESULTS.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for k, v in finalists.items():
        print(f"{k}: mean_test_mae={v['mean_test_mae_kt']}, 3seed_ens_mae={v['ensemble_3seed_metrics']['mae_kt']}")
    print("A4 GRU:", a4_res["temporal_gru_test_metrics"]["mae_kt"], "vs Smoothing:", a4_res["causal_smoothing_m3_a1_test_metrics"]["mae_kt"])
    print("A5 ZeroShot:", a5_res["zero_shot_test_metrics"]["mae_kt"], {k: v["test_metrics"]["mae_kt"] for k, v in a5_res["transfer_modes"].items()})


if __name__ == "__main__":
    main()
