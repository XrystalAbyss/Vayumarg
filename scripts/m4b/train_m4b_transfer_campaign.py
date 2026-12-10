"""Gates 2-6: M4B Controlled Satellite Transfer Optimization (Development Cohort Only).

Strictly uses ONLY the 19 legitimate development storms (180 samples) in 3-fold
storm-grouped cross-validation. NEVER loads D0 test or M4A protected holdout crops.
Saves full epoch-by-epoch curves, HPO trials, OOF predictions, candidate checkpoints,
and HOLDOUT_LOCK.json.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, Dataset
from torchvision import models

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scripts.m3.train_m3_model_a import (  # noqa: E402
    DEVICE,
    RAMSatelliteDataset,
    build_backbone,
    normalize_ir_wv,
    rotate_batch_gpu,
    set_seed,
    sha256_file,
)

D0_H5 = REPO / "data/processed/satellite/insat_l1c_crops_d0.h5"
M4A_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5"
DEV_CSV = REPO / "data/processed/datasets_m4a/m4b_dev_3fold_assignments.csv"
M3_CKPT = REPO / "models/vayumarg/candidates/m3"
M4B_CKPT = REPO / "models/vayumarg/candidates/m4b"
M4B_CKPT.mkdir(parents=True, exist_ok=True)
OUT_DIR = REPO / "reports/evaluation_sprint/M4B"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def query_vram_mb() -> float:
    return round(torch.cuda.max_memory_allocated() / 1024**2, 1) if DEVICE.type == "cuda" else 0.0


def load_dev_only() -> tuple[torch.Tensor, np.ndarray, pd.DataFrame]:
    dev_df = pd.read_csv(DEV_CSV)
    with h5py.File(D0_H5, "r") as hf:
        d0_all = hf["crops"][:][:, :, :, [0, 2]]
    with h5py.File(M4A_H5, "r") as hf:
        m4a_all = hf["crops"][:][:, :, :, [0, 2]]

    raw_list = []
    tab_feats = []
    for r in dev_df.itertuples(index=False):
        arr = d0_all[int(r.h5_index)] if r.source_corpus == "D0" else m4a_all[int(r.h5_index)]
        raw_list.append(arr)
        ir1, wv = arr[:, :, 0], arr[:, :, 1]
        tab_feats.append([
            float(np.nanmin(ir1)),
            float(np.nanmean(ir1)),
            float(np.nanpercentile(ir1, 10)),
            float(np.nanmin(wv)),
            float(np.nanmean(wv)),
        ])

    raw_stack = np.stack(raw_list, axis=0)
    norm = normalize_ir_wv(raw_stack, channels=2)
    x_224 = F.interpolate(torch.from_numpy(norm).permute(0, 3, 1, 2), size=(224, 224), mode="bilinear", align_corners=False)
    return x_224, np.array(tab_feats, dtype=np.float32), dev_df


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, storm_ids: np.ndarray) -> dict[str, Any]:
    err = y_pred - y_true
    abs_err = np.abs(err)
    df = pd.DataFrame({"storm_id": storm_ids, "y_true": y_true, "abs_err": abs_err})
    storm_means = df.groupby("storm_id")["abs_err"].mean()
    hi_mask = y_true >= 64.0
    lo_mask = y_true < 34.0
    return {
        "n_samples": int(len(y_true)),
        "n_storms": int(len(storm_means)),
        "sample_mae_kt": round(float(np.mean(abs_err)), 3),
        "storm_equal_mae_kt": round(float(storm_means.mean()), 3),
        "storm_mae_std_kt": round(float(storm_means.std()), 3),
        "rmse_kt": round(float(np.sqrt(np.mean(err ** 2))), 3),
        "bias_kt": round(float(np.mean(err)), 3),
        "high_intensity_ge_64kt_mae_kt": round(float(np.mean(abs_err[hi_mask])), 3) if hi_mask.any() else None,
        "low_intensity_lt_34kt_mae_kt": round(float(np.mean(abs_err[lo_mask])), 3) if lo_mask.any() else None,
    }


def apply_freeze_mode(model: nn.Module, arch: str, mode: str) -> str:
    if mode == "frozen_head":
        for n, p in model.named_parameters():
            p.requires_grad = n.startswith("fc.") or n.startswith("classifier.")
        return "fc/classifier_only"
    if mode == "partial_last":
        for n, p in model.named_parameters():
            if arch == "resnet18":
                p.requires_grad = n.startswith("layer4.") or n.startswith("fc.")
            else:
                p.requires_grad = n.startswith("features.7.") or n.startswith("features.8.") or n.startswith("classifier.")
        return "layer4+fc" if arch == "resnet18" else "features.7+8+classifier"
    for p in model.parameters():
        p.requires_grad = True
    return "all_layers_bounded"


class WeightedDevDataset(Dataset):
    def __init__(self, x: torch.Tensor, y: np.ndarray, w: np.ndarray):
        self.x = x
        self.y = torch.tensor(y, dtype=torch.float32)
        self.w = torch.tensor(w, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.y)

    def __getitem__(self, idx: int):
        return self.x[idx], self.y[idx], self.w[idx]


def run_fold(
    trial_id: str,
    fold: int,
    arch: str,
    ch: int,
    base_ckpt: Path,
    freeze_mode: str,
    lr: float,
    wd: float,
    loss_type: str,
    seed: int,
    x_224: torch.Tensor,
    dev_df: pd.DataFrame,
    epochs: int = 24,
    patience: int = 6,
    save_ckpt: Path | None = None,
) -> tuple[np.ndarray, dict[str, Any], list[dict[str, Any]]]:
    set_seed(seed)
    folds = dev_df["dev_fold"].values
    y_all = dev_df["usa_wind_kt"].values.astype(np.float32)
    storms_all = dev_df["storm_id"].astype(str).values

    va_m = folds == fold
    tr_m = ~va_m

    # Storm-balanced + severity weights for training
    tr_storms = storms_all[tr_m]
    counts = pd.Series(tr_storms).value_counts().to_dict()
    w_tr = np.array([1.0 / math.sqrt(counts[s]) for s in tr_storms], dtype=np.float32)
    if loss_type == "storm_balanced_huber":
        sev = 1.0 + np.clip((y_all[tr_m] - 34.0) / 60.0, 0.0, 1.0)
        w_tr = w_tr * sev
    w_tr = w_tr / np.mean(w_tr)

    model = build_backbone(arch, ch, dropout=0.25, pretrained=False).to(DEVICE)
    model.load_state_dict(torch.load(base_ckpt, map_location=DEVICE, weights_only=True))
    unfrozen_desc = apply_freeze_mode(model, arch, freeze_mode)

    tr_loader = DataLoader(WeightedDevDataset(x_224[tr_m, :ch], y_all[tr_m], w_tr), batch_size=16, shuffle=True)
    opt = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr, weight_decay=wd)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(DEVICE.type == "cuda"))

    if DEVICE.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    best_score = float("inf")
    best_ep = 0
    best_state = None
    best_vp = None
    no_imp = 0
    stop_reason = "max_epochs"
    curves = []
    t0 = time.time()

    for ep in range(1, epochs + 1):
        model.train()
        tr_loss = 0.0
        for bx, by, bw in tr_loader:
            bx, by, bw = bx.to(DEVICE), by.to(DEVICE), bw.to(DEVICE)
            bx = rotate_batch_gpu(bx, 20.0)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                pred = model(bx).squeeze(-1)
                per_s = F.smooth_l1_loss(pred, by, beta=5.0, reduction="none")
                loss = torch.mean(per_s * bw) if loss_type == "storm_balanced_huber" else torch.mean(per_s)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tr_loss += float(loss.item()) * len(bx)
        sched.step()

        model.eval()
        with torch.no_grad():
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                vp = model(x_224[va_m, :ch].to(DEVICE)).squeeze(-1).cpu().numpy()
        vm = compute_metrics(y_all[va_m], vp, storms_all[va_m])
        curves.append({
            "trial_id": trial_id,
            "fold": fold,
            "arch": arch,
            "unfrozen": unfrozen_desc,
            "seed": seed,
            "lr": lr,
            "wd": wd,
            "epoch": ep,
            "train_loss": round(tr_loss / tr_m.sum(), 4),
            "val_mae": vm["sample_mae_kt"],
            "val_storm_equal_mae": vm["storm_equal_mae_kt"],
            "val_rmse": vm["rmse_kt"],
        })

        # Select best checkpoint on storm-equal MAE (primary metric)
        if vm["storm_equal_mae_kt"] < best_score:
            best_score = vm["storm_equal_mae_kt"]
            best_ep = ep
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            best_vp = vp.copy()
            no_imp = 0
        else:
            no_imp += 1
            if no_imp >= patience:
                stop_reason = f"early_stopping_patience_{patience}"
                break

    elapsed = round(time.time() - t0, 2)
    peak_vram = query_vram_mb()
    ckpt_sha = None
    if save_ckpt is not None and best_state is not None:
        torch.save(best_state, save_ckpt)
        ckpt_sha = sha256_file(save_ckpt)

    assert best_vp is not None
    trial_meta = {
        "trial_id": trial_id,
        "fold": fold,
        "arch": arch,
        "channels": ch,
        "unfrozen_layers": unfrozen_desc,
        "seed": seed,
        "lr": lr,
        "weight_decay": wd,
        "loss_type": loss_type,
        "best_epoch": best_ep,
        "early_stopping_reason": stop_reason,
        "gpu_elapsed_sec": elapsed,
        "peak_vram_mb": peak_vram,
        "checkpoint_sha256": ckpt_sha,
    }
    return best_vp, trial_meta, curves


def main() -> None:
    t_all = time.time()
    x_224, tab_feats, dev_df = load_dev_only()
    y_all = dev_df["usa_wind_kt"].values.astype(np.float32)
    storms_all = dev_df["storm_id"].astype(str).values
    folds = dev_df["dev_fold"].values

    oof_df = dev_df[["source_corpus", "storm_id", "storm_name", "dev_fold", "usa_wind_kt"]].copy()
    comparisons: dict[str, Any] = {}
    hpo_rows: list[dict[str, Any]] = []
    curve_rows: list[dict[str, Any]] = []

    # Gate 2: Zero-shot M3 baselines + simple Ridge tabular baseline
    for bname, arch, ch, ckpt_name in (
        ("Gate2_ZS_M3_EffNetB0_IR1", "efficientnet_b0", 1, "m3_a2_efficientnet_b0_ir1_seed42.pt"),
        ("Gate2_ZS_M3_ResNet18_IR1", "resnet18", 1, "m3_a1_resnet18_ir1_seed42.pt"),
        ("Gate2_ZS_M3_ResNet18_IR1_WV", "resnet18", 2, "m3_a3_resnet18_ir1_wv_seed42.pt"),
    ):
        ckpt_p = M3_CKPT / ckpt_name
        m = build_backbone(arch, ch, dropout=0.2, pretrained=False).to(DEVICE)
        m.load_state_dict(torch.load(ckpt_p, map_location=DEVICE, weights_only=True))
        m.eval()
        with torch.no_grad():
            preds = m(x_224[:, :ch].to(DEVICE)).squeeze(-1).cpu().numpy()
        oof_df[bname] = preds
        comparisons[bname] = {"type": "zero_shot_m3", "base_ckpt": ckpt_name, "oof_metrics": compute_metrics(y_all, preds, storms_all)}

    # Simple Ridge head baseline on IR1/WV summary stats
    ridge_oof = np.zeros(len(y_all), dtype=np.float32)
    for f in (0, 1, 2):
        va_m = folds == f
        tr_m = ~va_m
        sc = StandardScaler().fit(tab_feats[tr_m])
        reg = Ridge(alpha=10.0).fit(sc.transform(tab_feats[tr_m]), y_all[tr_m])
        ridge_oof[va_m] = reg.predict(sc.transform(tab_feats[va_m]))
    oof_df["Gate2_Ridge_Summary_IR_WV"] = ridge_oof
    comparisons["Gate2_Ridge_Summary_IR_WV"] = {"type": "tabular_baseline", "oof_metrics": compute_metrics(y_all, ridge_oof, storms_all)}

    # Gate 3 & 4: Controlled 3-fold experiments
    exps = [
        ("ExpA_EffNetB0_IR1_FrozenHead", "efficientnet_b0", 1, M3_CKPT / "m3_a2_efficientnet_b0_ir1_seed42.pt", "frozen_head", 5e-4, 1e-3, "smooth_l1"),
        ("ExpA_ResNet18_IR_WV_FrozenHead", "resnet18", 2, M3_CKPT / "m3_a3_resnet18_ir1_wv_seed42.pt", "frozen_head", 5e-4, 1e-3, "smooth_l1"),
        ("ExpB_EffNetB0_IR1_PartialFT_L1", "efficientnet_b0", 1, M3_CKPT / "m3_a2_efficientnet_b0_ir1_seed42.pt", "partial_last", 1.5e-4, 5e-4, "smooth_l1"),
        ("ExpB_EffNetB0_IR1_PartialFT_Bal", "efficientnet_b0", 1, M3_CKPT / "m3_a2_efficientnet_b0_ir1_seed42.pt", "partial_last", 1.5e-4, 5e-4, "storm_balanced_huber"),
        ("ExpB_ResNet18_IR1_PartialFT_L1", "resnet18", 1, M3_CKPT / "m3_a1_resnet18_ir1_seed42.pt", "partial_last", 1.5e-4, 5e-4, "smooth_l1"),
        ("ExpB_ResNet18_IR_WV_PartialFT_L1", "resnet18", 2, M3_CKPT / "m3_a3_resnet18_ir1_wv_seed42.pt", "partial_last", 1.5e-4, 5e-4, "smooth_l1"),
        ("ExpB_ResNet18_IR_WV_PartialFT_Bal", "resnet18", 2, M3_CKPT / "m3_a3_resnet18_ir1_wv_seed42.pt", "partial_last", 1.5e-4, 5e-4, "storm_balanced_huber"),
        ("ExpC_EffNetB0_IR1_BoundedFullFT", "efficientnet_b0", 1, M3_CKPT / "m3_a2_efficientnet_b0_ir1_seed42.pt", "full_bounded", 3e-5, 1e-3, "smooth_l1"),
        ("ExpC_ResNet18_IR_WV_BoundedFullFT", "resnet18", 2, M3_CKPT / "m3_a3_resnet18_ir1_wv_seed42.pt", "full_bounded", 3e-5, 1e-3, "smooth_l1"),
    ]

    for exp_id, arch, ch, base_ckpt, fmode, lr, wd, ltype in exps:
        oof_p = np.zeros(len(y_all), dtype=np.float32)
        fold_scores = []
        for f in (0, 1, 2):
            vp, tmeta, curves = run_fold(exp_id, f, arch, ch, base_ckpt, fmode, lr, wd, ltype, 42, x_224, dev_df)
            oof_p[folds == f] = vp
            fold_m = compute_metrics(y_all[folds == f], vp, storms_all[folds == f])
            fold_scores.append(fold_m["storm_equal_mae_kt"])
            hpo_rows.append({**tmeta, "fold_val_storm_equal_mae": fold_m["storm_equal_mae_kt"], "fold_val_sample_mae": fold_m["sample_mae_kt"]})
            curve_rows.extend(curves)
        oof_df[exp_id] = oof_p
        comparisons[exp_id] = {
            "type": fmode,
            "arch": arch,
            "channels": ch,
            "loss_type": ltype,
            "fold_storm_equal_maes": fold_scores,
            "oof_metrics": compute_metrics(y_all, oof_p, storms_all),
        }

    # Gate 5: Select top 2 candidates by 3-fold OOF storm_equal_mae_kt and train 3 finalist seeds on fold_0 val split
    ranked = sorted(
        [(k, v) for k, v in comparisons.items() if k.startswith("Exp")],
        key=lambda kv: kv[1]["oof_metrics"]["storm_equal_mae_kt"],
    )
    top2_ids = [ranked[0][0], ranked[1][0]]
    exp_map = {e[0]: e for e in exps}

    selected_candidates: dict[str, Any] = {}
    for cid in top2_ids:
        _, arch, ch, base_ckpt, fmode, lr, wd, ltype = exp_map[cid]
        seed_entries = []
        for seed in (42, 123, 777):
            ckpt_out = M4B_CKPT / f"m4b_{cid.lower()}_seed{seed}.pt"
            t_inf0 = time.perf_counter()
            vp, tmeta, curves = run_fold(f"Finalist_{cid}", 0, arch, ch, base_ckpt, fmode, lr, wd, ltype, seed, x_224, dev_df, save_ckpt=ckpt_out)
            hpo_rows.append({**tmeta, "fold_val_storm_equal_mae": compute_metrics(y_all[folds == 0], vp, storms_all[folds == 0])["storm_equal_mae_kt"]})
            curve_rows.extend(curves)
            seed_entries.append({
                "seed": seed,
                "checkpoint": str(ckpt_out.relative_to(REPO)),
                "checkpoint_sha256": tmeta["checkpoint_sha256"],
                "size_mb": round(ckpt_out.stat().st_size / 1024**2, 2),
                "best_epoch": tmeta["best_epoch"],
                "fold0_val_storm_equal_mae": compute_metrics(y_all[folds == 0], vp, storms_all[folds == 0])["storm_equal_mae_kt"],
            })
        selected_candidates[cid] = {
            "arch": arch,
            "channels": ch,
            "freeze_mode": fmode,
            "loss_type": ltype,
            "oof_3fold_metrics": comparisons[cid]["oof_metrics"],
            "finalist_seeds": seed_entries,
        }

    oof_df.to_csv(OUT_DIR / "DEVELOPMENT_VALIDATION_PREDICTIONS.csv", index=False)
    pd.DataFrame(hpo_rows).to_csv(OUT_DIR / "HPO_TRIALS.csv", index=False)
    pd.DataFrame(curve_rows).to_csv(OUT_DIR / "EPOCH_TRAINING_CURVES.csv", index=False)
    (OUT_DIR / "MODEL_COMPARISON.json").write_text(json.dumps({
        "generated_utc": "2026-11-29",
        "elapsed_seconds": round(time.time() - t_all, 2),
        "ranked_experiments_by_storm_equal_mae": [{"id": k, "storm_equal_mae_kt": v["oof_metrics"]["storm_equal_mae_kt"], "sample_mae_kt": v["oof_metrics"]["sample_mae_kt"]} for k, v in ranked],
        "comparisons": comparisons,
    }, indent=2), encoding="utf-8")
    (OUT_DIR / "SELECTED_CANDIDATES.json").write_text(json.dumps({
        "generated_utc": "2026-11-29",
        "selection_rule": "Top 2 configurations by 3-fold storm-grouped OOF storm_equal_mae_kt on 19 legitimate development storms.",
        "selected": selected_candidates,
    }, indent=2), encoding="utf-8")

    # Gate 6: Holdout Lock Manifest (NEVER evaluated in M4B)
    prereg = json.loads((REPO / "reports/evaluation_sprint/M4A/PRE_REGISTERED_SPLITS.json").read_text(encoding="utf-8"))
    holdout_lock = {
        "generated_utc": "2026-11-29",
        "holdout_evaluated": False,
        "protected_holdout_storms": prereg["protected_holdout_storms"],
        "scope": "UNSEEN_SATELLITE_MODULE_A_HOLDOUT (these storms appeared in Model B IBTrACS sequences)",
        "selected_model_ids": list(selected_candidates.keys()),
        "locked_checkpoints": {
            cid: [s["checkpoint_sha256"] for s in v["finalist_seeds"]]
            for cid, v in selected_candidates.items()
        },
        "preprocessing_contract": {
            "grid_size": [224, 224],
            "ir1_norm": "(clip(TIR1, 170, 320) - 245) / 35",
            "wv_norm": "(clip(WV, 180, 270) - 235) / 18",
            "label_convention": "USA_WIND (JTWC 1-min sustained wind, kt)",
        },
        "primary_metric": "storm_equal_mae_kt",
        "secondary_metrics": ["sample_mae_kt", "rmse_kt", "bias_kt", "high_intensity_ge_64kt_mae_kt"],
        "known_limitations": "Only 1 high-intensity (>=64 kt) sample in new M4A cohort; n=3 holdout storms limits cluster bootstrap power.",
    }
    (OUT_DIR / "HOLDOUT_LOCK.json").write_text(json.dumps(holdout_lock, indent=2), encoding="utf-8")

    print(f"M4B Gates 2-6 complete in {round(time.time() - t_all, 2)}s. Top 2: {top2_ids}")


if __name__ == "__main__":
    main()
