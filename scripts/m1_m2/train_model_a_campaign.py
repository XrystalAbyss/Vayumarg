"""Phase M1/M2 — Model A (Satellite Intensity) Optuna HPO, Multi-Seed Finalists, A4 Temporal & A5 INSAT Transfer.

Experiments:
- A0: Existing NIO baseline & climatology mean reference
- A1: ResNet-18 (IR1-only, 224x224)
- A2: EfficientNet-B0 / ConvNeXt-Tiny (IR1-only, 224x224)
- A3: Controlled IR1+WV 2-channel fusion
- A4: Past-only T=3 temporal sequence feature aggregation
- A5: Calibrated INSAT-3DR L1C_SGP zero-shot & storm-disjoint fine-tuning

Hardware: RTX 4050 6GB VRAM with AMP, pinned memory, RAM-cached NIO arrays.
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
import optuna
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.stats import pearsonr
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import models

optuna.logging.set_verbosity(optuna.logging.WARNING)

REPO = Path(__file__).resolve().parents[2]
TCIR_H5 = REPO / "data/processed/satellite/tcir_io_clean.h5"
TCIR_SPLITS = REPO / "data/processed/datasets_d0/dataset_a_tcir_splits.csv"
INSAT_H5 = REPO / "data/processed/satellite/insat_l1c_crops_d0.h5"
INSAT_SPLITS = REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv"

CKPT_DIR = REPO / "models/vayumarg/candidates/evaluation"
CKPT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = REPO / "reports/evaluation_sprint/M1_M2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def set_seed(seed: int) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def query_gpu_stats() -> dict[str, Any]:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,temperature.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
            text=True,
        ).strip()
        parts = [p.strip() for p in out.split(",")]
        return {"gpu_name": parts[0], "temp_c": float(parts[1]), "mem_used_mb": float(parts[2]), "mem_total_mb": float(parts[3])}
    except Exception:
        return {}


def normalize_ir_wv(arr: np.ndarray, channels: int = 2) -> np.ndarray:
    """Physically normalize IR1 (and WV) in Kelvin without losing thermodynamic scale."""
    out = np.zeros((arr.shape[0], arr.shape[1], arr.shape[2], channels), dtype=np.float32)
    ir1 = np.nan_to_num(arr[:, :, :, 0], nan=245.0)
    ir1 = np.clip(ir1, 170.0, 320.0)
    out[:, :, :, 0] = (ir1 - 245.0) / 35.0
    if channels == 2:
        wv = np.nan_to_num(arr[:, :, :, 1], nan=235.0)
        wv = np.clip(wv, 180.0, 270.0)
        out[:, :, :, 1] = (wv - 235.0) / 18.0
    return out


class RAMSatelliteDataset(Dataset):
    """RAM-cached pre-resized 224x224 satellite dataset."""

    def __init__(self, images_nchw: torch.Tensor, targets: np.ndarray):
        self.images = images_nchw
        self.targets = torch.tensor(targets, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.targets)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        return self.images[idx], self.targets[idx]


def rotate_batch_gpu(x: torch.Tensor, aug_rot_deg: float) -> torch.Tensor:
    """Chirality-preserving 2D rotation on GPU batch (no flips)."""
    if aug_rot_deg <= 0:
        return x
    b = x.shape[0]
    angles = (torch.rand(b, device=x.device) * 2.0 - 1.0) * (aug_rot_deg * math.pi / 180.0)
    cos_a = torch.cos(angles)
    sin_a = torch.sin(angles)
    theta = torch.zeros((b, 2, 3), device=x.device, dtype=x.dtype)
    theta[:, 0, 0] = cos_a
    theta[:, 0, 1] = -sin_a
    theta[:, 1, 0] = sin_a
    theta[:, 1, 1] = cos_a
    grid = F.affine_grid(theta, x.size(), align_corners=False)
    return F.grid_sample(x, grid, mode="bilinear", padding_mode="border", align_corners=False)


def build_backbone(arch: str, in_channels: int, pretrained: bool = True) -> nn.Module:
    """Build ResNet-18, EfficientNet-B0, or ConvNeXt-Tiny adapted to 1 or 2 IR/WV channels."""
    if arch == "resnet18":
        weights = models.ResNet18_Weights.DEFAULT if pretrained else None
        m = models.resnet18(weights=weights)
        old_conv = m.conv1
        new_conv = nn.Conv2d(in_channels, old_conv.out_channels, kernel_size=old_conv.kernel_size, stride=old_conv.stride, padding=old_conv.padding, bias=False)
        with torch.no_grad():
            w = old_conv.weight.mean(dim=1, keepdim=True)
            new_conv.weight.copy_(w.repeat(1, in_channels, 1, 1))
        m.conv1 = new_conv
        m.fc = nn.Sequential(nn.Dropout(0.2), nn.Linear(m.fc.in_features, 1))
        return m
    elif arch == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
        m = models.efficientnet_b0(weights=weights)
        old_conv = m.features[0][0]
        new_conv = nn.Conv2d(in_channels, old_conv.out_channels, kernel_size=old_conv.kernel_size, stride=old_conv.stride, padding=old_conv.padding, bias=False)
        with torch.no_grad():
            w = old_conv.weight.mean(dim=1, keepdim=True)
            new_conv.weight.copy_(w.repeat(1, in_channels, 1, 1))
        m.features[0][0] = new_conv
        in_f = m.classifier[1].in_features
        m.classifier = nn.Sequential(nn.Dropout(0.25), nn.Linear(in_f, 1))
        return m
    elif arch == "convnext_tiny":
        weights = models.ConvNeXt_Tiny_Weights.DEFAULT if pretrained else None
        m = models.convnext_tiny(weights=weights)
        old_conv = m.features[0][0]
        new_conv = nn.Conv2d(in_channels, old_conv.out_channels, kernel_size=old_conv.kernel_size, stride=old_conv.stride, padding=old_conv.padding, bias=True)
        with torch.no_grad():
            w = old_conv.weight.mean(dim=1, keepdim=True)
            new_conv.weight.copy_(w.repeat(1, in_channels, 1, 1))
            if old_conv.bias is not None:
                new_conv.bias.copy_(old_conv.bias)
        m.features[0][0] = new_conv
        in_f = m.classifier[2].in_features
        m.classifier[2] = nn.Linear(in_f, 1)
        return m
    else:
        raise ValueError(f"Unknown arch: {arch}")


def compute_loss(pred: torch.Tensor, target: torch.Tensor, loss_type: str) -> torch.Tensor:
    if loss_type == "mae":
        return F.l1_loss(pred, target)
    elif loss_type == "smooth_l1":
        return F.smooth_l1_loss(pred, target, beta=5.0)
    elif loss_type == "severity_weighted_huber":
        # Upweight >= 64 kt hurricane/SCS+ samples smoothly (up to 2.0x)
        weights = 1.0 + torch.clamp((target - 34.0) / 60.0, min=0.0, max=1.0)
        per_sample = F.smooth_l1_loss(pred, target, beta=5.0, reduction="none")
        return torch.mean(per_sample * weights)
    raise ValueError(loss_type)


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray, storm_ids: np.ndarray) -> dict[str, Any]:
    err = y_pred - y_true
    abs_err = np.abs(err)
    mae = float(np.mean(abs_err))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    bias = float(np.mean(err))
    r = float(pearsonr(y_true, y_pred)[0]) if len(y_true) > 2 else 0.0

    # Storm-macro MAE
    df = pd.DataFrame({"storm_id": storm_ids, "y_true": y_true, "y_pred": y_pred, "abs_err": abs_err, "err": err})
    storm_means = df.groupby("storm_id")["abs_err"].mean()
    storm_macro_mae = float(storm_means.mean())

    # Paired storm-cluster bootstrap 95% CI for MAE
    rng = np.random.default_rng(42)
    unique_storms = storm_means.index.to_numpy()
    boot_maes = []
    storm_groups = {s: df[df["storm_id"] == s]["abs_err"].to_numpy() for s in unique_storms}
    for _ in range(1000):
        sampled = rng.choice(unique_storms, size=len(unique_storms), replace=True)
        vals = np.concatenate([storm_groups[s] for s in sampled])
        boot_maes.append(float(np.mean(vals)))
    ci_low, ci_high = float(np.percentile(boot_maes, 2.5)), float(np.percentile(boot_maes, 97.5))

    # Regime errors
    regimes = {}
    for name, mask in [
        ("lt_34kt", y_true < 34.0),
        ("34_to_63kt", (y_true >= 34.0) & (y_true < 64.0)),
        ("ge_64kt", y_true >= 64.0),
    ]:
        if np.any(mask):
            regimes[name] = {
                "count": int(mask.sum()),
                "mae_kt": round(float(np.mean(abs_err[mask])), 3),
                "bias_kt": round(float(np.mean(err[mask])), 3),
            }
        else:
            regimes[name] = {"count": 0}

    per_storm = {
        str(s): {
            "count": int(len(g)),
            "peak_true_kt": round(float(g["y_true"].max()), 1),
            "mae_kt": round(float(g["abs_err"].mean()), 3),
            "bias_kt": round(float(g["err"].mean()), 3),
        }
        for s, g in df.groupby("storm_id")
    }

    return {
        "n_samples": int(len(y_true)),
        "n_storms": int(len(unique_storms)),
        "mae_kt": round(mae, 3),
        "rmse_kt": round(rmse, 3),
        "bias_kt": round(bias, 3),
        "pearson_r": round(r, 4),
        "storm_macro_mae_kt": round(storm_macro_mae, 3),
        "mae_95ci_cluster_bootstrap": [round(ci_low, 3), round(ci_high, 3)],
        "regime_errors": regimes,
        "per_storm": per_storm,
    }


@torch.no_grad()
def predict_loader(model: nn.Module, loader: DataLoader) -> tuple[np.ndarray, float]:
    model.eval()
    preds = []
    t0 = time.perf_counter()
    n = 0
    for x, _y in loader:
        x = x.to(DEVICE, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
            out = model(x).squeeze(-1)
        preds.append(out.float().cpu().numpy())
        n += x.shape[0]
    if DEVICE.type == "cuda":
        torch.cuda.synchronize()
    latency_ms = (time.perf_counter() - t0) * 1000.0 / max(n, 1)
    return np.concatenate(preds, axis=0), round(latency_ms, 3)


def train_single_run(
    arch: str,
    in_channels: int,
    x_train: torch.Tensor,
    y_train: np.ndarray,
    x_val: torch.Tensor,
    y_val: np.ndarray,
    val_storms: np.ndarray,
    params: dict[str, Any],
    epochs: int,
    patience: int,
    seed: int,
    ckpt_path: Path | None = None,
    trial: optuna.Trial | None = None,
    run_id: str = "",
    curves_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    set_seed(seed)
    bs = int(params["batch_size"])
    rot = float(params["aug_rot_deg"])
    alpha = float(params["severity_alpha"])

    train_ds = RAMSatelliteDataset(x_train[:, :in_channels], y_train)
    val_ds = RAMSatelliteDataset(x_val[:, :in_channels], y_val)

    if alpha > 0:
        weights = 1.0 + alpha * np.clip((y_train - 34.0) / 60.0, 0.0, 1.0)
        sampler = WeightedRandomSampler(weights=torch.tensor(weights, dtype=torch.double), num_samples=len(y_train), replacement=True)
        train_loader = DataLoader(train_ds, batch_size=bs, sampler=sampler, num_workers=0, pin_memory=True)
    else:
        train_loader = DataLoader(train_ds, batch_size=bs, shuffle=True, num_workers=0, pin_memory=True)
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False, num_workers=0, pin_memory=True)

    model = build_backbone(arch, in_channels, pretrained=True).to(DEVICE)
    if params["optimizer"] == "adamw":
        opt = torch.optim.AdamW(model.parameters(), lr=float(params["lr"]), weight_decay=float(params["weight_decay"]))
    else:
        opt = torch.optim.SGD(model.parameters(), lr=float(params["lr"]), momentum=0.9, weight_decay=float(params["weight_decay"]))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(DEVICE.type == "cuda"))

    best_val_mae = float("inf")
    best_epoch = 0
    best_state = None
    no_improve = 0
    if DEVICE.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    t_start = time.time()
    for ep in range(1, epochs + 1):
        model.train()
        tr_loss = 0.0
        n_tr = 0
        for x, y in train_loader:
            x = rotate_batch_gpu(x.to(DEVICE, non_blocking=True), rot)
            y = y.to(DEVICE, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                pred = model(x).squeeze(-1)
                loss = compute_loss(pred, y, params["loss_type"])
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tr_loss += float(loss.item()) * x.shape[0]
            n_tr += x.shape[0]
        sched.step()

        val_preds, _ = predict_loader(model, val_loader)
        val_mae = float(np.mean(np.abs(val_preds - y_val)))
        if curves_rows is not None:
            curves_rows.append({
                "run_id": run_id,
                "epoch": ep,
                "train_loss": round(tr_loss / max(n_tr, 1), 4),
                "val_mae_kt": round(val_mae, 4),
            })

        if val_mae < best_val_mae:
            best_val_mae = val_mae
            best_epoch = ep
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            no_improve = 0
        else:
            no_improve += 1

        if trial is not None:
            trial.report(val_mae, ep)
            if trial.should_prune():
                raise optuna.TrialPruned()

        if no_improve >= patience:
            break

    elapsed = round(time.time() - t_start, 2)
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 ** 2), 1) if DEVICE.type == "cuda" else 0.0

    if best_state is not None:
        model.load_state_dict(best_state)
    if ckpt_path is not None and best_state is not None:
        torch.save(best_state, ckpt_path)

    val_preds, val_lat = predict_loader(model, val_loader)
    val_metrics = evaluate_predictions(y_val, val_preds, val_storms)
    return {
        "best_val_mae_kt": round(best_val_mae, 3),
        "best_epoch": best_epoch,
        "epochs_ran": ep,
        "elapsed_sec": elapsed,
        "peak_vram_mb": peak_vram_mb,
        "val_metrics": val_metrics,
        "model": model,
    }


def main() -> None:
    t_campaign = time.time()
    print(f"Model A Campaign on {DEVICE} | GPU: {query_gpu_stats()}")

    splits_df = pd.read_csv(TCIR_SPLITS)
    with h5py.File(TCIR_H5, "r") as f:
        raw_mat = f["matrix"][:]  # (3205, 201, 201, 4)
    idx_all = splits_df["h5_index"].values
    norm_all = normalize_ir_wv(raw_mat[idx_all], channels=2)  # (3204, 201, 201, 2)
    x_all = F.interpolate(torch.from_numpy(norm_all.transpose(0, 3, 1, 2)), size=(224, 224), mode="bilinear", align_corners=False)  # (N, 2, 224, 224)

    tr_m = (splits_df["split"] == "train").values
    va_m = (splits_df["split"] == "val").values
    te_m = (splits_df["split"] == "test").values

    x_tr, y_tr = x_all[tr_m], splits_df.loc[tr_m, "Vmax"].values.astype(np.float32)
    x_va, y_va, s_va = x_all[va_m], splits_df.loc[va_m, "Vmax"].values.astype(np.float32), splits_df.loc[va_m, "ID"].astype(str).values
    x_te, y_te, s_te = x_all[te_m], splits_df.loc[te_m, "Vmax"].values.astype(np.float32), splits_df.loc[te_m, "ID"].astype(str).values

    # A0: Climatology mean baseline on TCIR NIO
    clim_pred = np.full_like(y_te, float(np.mean(y_tr)))
    a0_clim = evaluate_predictions(y_te, clim_pred, s_te)

    trial_records: list[dict[str, Any]] = []
    curves_rows: list[dict[str, Any]] = []

    def run_optuna_family(family_name: str, arch: str, in_ch: int, n_trials: int = 8) -> tuple[dict[str, Any], float]:
        def objective(trial: optuna.Trial) -> float:
            params = {
                "lr": trial.suggest_float("lr", 8e-5, 1.5e-3, log=True),
                "weight_decay": trial.suggest_float("weight_decay", 1e-5, 1e-2, log=True),
                "optimizer": trial.suggest_categorical("optimizer", ["adamw", "sgd"]),
                "batch_size": trial.suggest_categorical("batch_size", [32, 64]),
                "loss_type": trial.suggest_categorical("loss_type", ["smooth_l1", "mae", "severity_weighted_huber"]),
                "severity_alpha": trial.suggest_categorical("severity_alpha", [0.0, 0.5, 1.0]),
                "aug_rot_deg": trial.suggest_categorical("aug_rot_deg", [0.0, 15.0, 180.0]),
            }
            res = train_single_run(
                arch=arch,
                in_channels=in_ch,
                x_train=x_tr,
                y_train=y_tr,
                x_val=x_va,
                y_val=y_va,
                val_storms=s_va,
                params=params,
                epochs=18,
                patience=6,
                seed=42,
                trial=trial,
            )
            trial_records.append({
                "task": "MODEL_A_TCIR",
                "family": family_name,
                "trial": trial.number,
                "status": "COMPLETE",
                "val_mae_kt": res["best_val_mae_kt"],
                "best_epoch": res["best_epoch"],
                "elapsed_sec": res["elapsed_sec"],
                **params,
            })
            return res["best_val_mae_kt"]

        study = optuna.create_study(
            direction="minimize",
            sampler=optuna.samplers.TPESampler(seed=42),
            pruner=optuna.pruners.MedianPruner(n_startup_trials=3, n_warmup_steps=5),
        )
        study.optimize(objective, n_trials=n_trials)
        print(f"Optuna [{family_name}] best val MAE = {study.best_value:.3f} kt | params = {study.best_params}")
        return study.best_params, float(study.best_value)

    # Run Optuna HPO for A1 (ResNet18 IR1), A2 (ConvNeXt-Tiny IR1 & EfficientNet-B0 IR1), A3 (ResNet18 IR1+WV)
    best_a1_params, best_a1_val = run_optuna_family("A1_resnet18_ir1", "resnet18", 1, n_trials=8)
    best_a2_eff_params, best_a2_eff_val = run_optuna_family("A2_efficientnet_b0_ir1", "efficientnet_b0", 1, n_trials=8)
    best_a2_cnx_params, best_a2_cnx_val = run_optuna_family("A2_convnext_tiny_ir1", "convnext_tiny", 1, n_trials=8)
    best_a3_params, best_a3_val = run_optuna_family("A3_resnet18_ir1_wv", "resnet18", 2, n_trials=8)

    # Select top 2 finalists based on validation MAE
    candidates = [
        ("A1_resnet18_ir1", "resnet18", 1, best_a1_params, best_a1_val),
        ("A2_efficientnet_b0_ir1", "efficientnet_b0", 1, best_a2_eff_params, best_a2_eff_val),
        ("A2_convnext_tiny_ir1", "convnext_tiny", 1, best_a2_cnx_params, best_a2_cnx_val),
        ("A3_resnet18_ir1_wv", "resnet18", 2, best_a3_params, best_a3_val),
    ]
    candidates.sort(key=lambda x: x[4])
    finalists = candidates[:2]
    print("Selected Model A Finalists:", [(f[0], f[4]) for f in finalists])

    # Train 3 seeds for each of the 2 finalists (epochs=35, patience=8)
    test_ds_1ch = RAMSatelliteDataset(x_te[:, :1], y_te)
    test_ds_2ch = RAMSatelliteDataset(x_te[:, :2], y_te)
    test_loader_1ch = DataLoader(test_ds_1ch, batch_size=64, shuffle=False, num_workers=0, pin_memory=True)
    test_loader_2ch = DataLoader(test_ds_2ch, batch_size=64, shuffle=False, num_workers=0, pin_memory=True)

    finalist_results: dict[str, Any] = {}
    best_overall_model = None
    best_overall_ch = 1
    best_overall_val = float("inf")
    best_overall_name = ""

    for fname, arch, in_ch, params, _ in finalists:
        seed_runs = []
        t_loader = test_loader_1ch if in_ch == 1 else test_loader_2ch
        for seed in (42, 123, 777):
            ckpt_path = CKPT_DIR / f"model_a_{fname}_seed{seed}.pt"
            res = train_single_run(
                arch=arch,
                in_channels=in_ch,
                x_train=x_tr,
                y_train=y_tr,
                x_val=x_va,
                y_val=y_va,
                val_storms=s_va,
                params=params,
                epochs=35,
                patience=8,
                seed=seed,
                ckpt_path=ckpt_path,
                run_id=f"{fname}_seed{seed}",
                curves_rows=curves_rows,
            )
            te_preds, te_lat = predict_loader(res["model"], t_loader)
            te_metrics = evaluate_predictions(y_te, te_preds, s_te)
            seed_runs.append({
                "seed": seed,
                "checkpoint": str(ckpt_path.relative_to(REPO).as_posix()),
                "sha256": sha256_file(ckpt_path),
                "size_mb": round(ckpt_path.stat().st_size / (1024 ** 2), 2),
                "best_epoch": res["best_epoch"],
                "epochs_ran": res["epochs_ran"],
                "elapsed_sec": res["elapsed_sec"],
                "peak_vram_mb": res["peak_vram_mb"],
                "latency_ms_per_frame": te_lat,
                "val_mae_kt": res["best_val_mae_kt"],
                "test_metrics": te_metrics,
            })
            if res["best_val_mae_kt"] < best_overall_val:
                best_overall_val = res["best_val_mae_kt"]
                best_overall_model = res["model"]
                best_overall_ch = in_ch
                best_overall_name = f"{fname}_seed{seed}"

        finalist_results[fname] = {
            "arch": arch,
            "in_channels": in_ch,
            "best_params": params,
            "mean_val_mae_kt": round(float(np.mean([r["val_mae_kt"] for r in seed_runs])), 3),
            "mean_test_mae_kt": round(float(np.mean([r["test_metrics"]["mae_kt"] for r in seed_runs])), 3),
            "std_test_mae_kt": round(float(np.std([r["test_metrics"]["mae_kt"] for r in seed_runs])), 3),
            "mean_test_rmse_kt": round(float(np.mean([r["test_metrics"]["rmse_kt"] for r in seed_runs])), 3),
            "mean_test_pearson_r": round(float(np.mean([r["test_metrics"]["pearson_r"] for r in seed_runs])), 4),
            "seed_runs": seed_runs,
        }

    # A4: Past-only T=3 Temporal Feature Aggregation (genuine chronological sequences <= 18h lookback)
    print("Evaluating A4 Past-Only T=3 Temporal Aggregation...")
    a4_results = evaluate_a4_temporal(splits_df, x_all, best_a1_params, curves_rows)

    # A5: Calibrated INSAT-3DR L1C_SGP Zero-Shot & Storm-Disjoint Fine-Tuning
    print("Evaluating A5 INSAT-3DR L1C_SGP Transfer...")
    a5_results = evaluate_a5_insat(best_overall_model, best_overall_ch, best_overall_name)

    pd.DataFrame(trial_records).to_csv(OUT_DIR / "HYPERPARAMETER_TRIALS.csv", index=False)
    pd.DataFrame(curves_rows).to_csv(OUT_DIR / "TRAINING_CURVES.csv", index=False)

    model_a_report = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "gpu": query_gpu_stats(),
        "a0_baselines": {
            "p14c_t0_ir1_test_mae_kt": 30.19,
            "p14c_t1_ir_wv_test_mae_kt": 30.74,
            "tcir_d0_climatology_mean": a0_clim,
        },
        "optuna_family_best_val_mae_kt": {c[0]: c[4] for c in candidates},
        "finalists": finalist_results,
        "a4_temporal_t3": a4_results,
        "a5_insat_transfer": a5_results,
        "elapsed_sec": round(time.time() - t_campaign, 2),
    }
    (OUT_DIR / "MODEL_A_RESULTS.json").write_text(json.dumps(model_a_report, indent=2), encoding="utf-8")
    print(f"Model A Campaign complete in {model_a_report['elapsed_sec']}s.")


def evaluate_a4_temporal(
    splits_df: pd.DataFrame,
    x_all: torch.Tensor,
    base_params: dict[str, Any],
    curves_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build genuine past-only T=3 sequences (dt <= 18h) and train a temporal attention ResNet-18."""
    df = splits_df.copy()
    df["dt"] = pd.to_datetime(df["time"].astype(str), format="%Y%m%d%H", errors="coerce", utc=True)

    seq_indices: list[list[int]] = []
    seq_targets: list[float] = []
    seq_splits: list[str] = []
    seq_storms: list[str] = []

    for sid, grp in df.groupby("ID"):
        grp = grp.sort_values("dt").reset_index(drop=True)
        times = grp["dt"].tolist()
        h5_idxs = grp["h5_index"].tolist()
        vmaxs = grp["Vmax"].tolist()
        sp = str(grp["split"].iloc[0])
        for i in range(2, len(grp)):
            # Strictly past-only: t_{i-2} < t_{i-1} < t_i and span <= 18 hours
            span_h = (times[i] - times[i - 2]).total_seconds() / 3600.0
            if 0 < span_h <= 18.0:
                seq_indices.append([h5_idxs[i - 2], h5_idxs[i - 1], h5_idxs[i]])
                seq_targets.append(float(vmaxs[i]))
                seq_splits.append(sp)
                seq_storms.append(str(sid))

    # Map h5_index -> position in x_all
    pos_map = {int(h): i for i, h in enumerate(df["h5_index"].values)}
    seq_pos = np.array([[pos_map[h] for h in trip] for trip in seq_indices], dtype=np.int64)
    seq_y = np.array(seq_targets, dtype=np.float32)
    seq_sp = np.array(seq_splits)
    seq_st = np.array(seq_storms)

    class TemporalSeqDataset(Dataset):
        def __init__(self, mask: np.ndarray):
            self.pos = seq_pos[mask]
            self.y = torch.tensor(seq_y[mask], dtype=torch.float32)

        def __len__(self) -> int:
            return len(self.y)

        def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
            return x_all[self.pos[idx], :1], self.y[idx]

    class TemporalResNet18(nn.Module):
        def __init__(self):
            super().__init__()
            m = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
            old = m.conv1
            m.conv1 = nn.Conv2d(1, old.out_channels, old.kernel_size, old.stride, old.padding, bias=False)
            with torch.no_grad():
                m.conv1.weight.copy_(old.weight.mean(dim=1, keepdim=True))
            m.fc = nn.Identity()
            self.backbone = m
            self.gru = nn.GRU(512, 128, batch_first=True)
            self.head = nn.Linear(128, 1)

        def forward(self, seq: torch.Tensor) -> torch.Tensor:
            b, t, c, h, w = seq.shape
            feats = self.backbone(seq.view(b * t, c, h, w)).view(b, t, 512)
            out, _ = self.gru(feats)
            return self.head(out[:, -1, :]).squeeze(-1)

    tr_m, va_m, te_m = seq_sp == "train", seq_sp == "val", seq_sp == "test"
    tr_loader = DataLoader(TemporalSeqDataset(tr_m), batch_size=16, shuffle=True, pin_memory=True)
    va_loader = DataLoader(TemporalSeqDataset(va_m), batch_size=32, shuffle=False, pin_memory=True)
    te_loader = DataLoader(TemporalSeqDataset(te_m), batch_size=32, shuffle=False, pin_memory=True)

    set_seed(42)
    model = TemporalResNet18().to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    scaler = torch.amp.GradScaler("cuda", enabled=(DEVICE.type == "cuda"))
    best_val = float("inf")
    best_state = None
    for ep in range(1, 21):
        model.train()
        for x, y in tr_loader:
            x, y = x.to(DEVICE, non_blocking=True), y.to(DEVICE, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                loss = F.smooth_l1_loss(model(x), y, beta=5.0)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
        model.eval()
        vp = []
        with torch.no_grad():
            for x, _ in va_loader:
                with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                    vp.append(model(x.to(DEVICE)).float().cpu().numpy())
        vmae = float(np.mean(np.abs(np.concatenate(vp) - seq_y[va_m])))
        curves_rows.append({"run_id": "A4_temporal_t3", "epoch": ep, "train_loss": 0.0, "val_mae_kt": round(vmae, 4)})
        if vmae < best_val:
            best_val = vmae
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)
    ckpt = CKPT_DIR / "model_a_A4_temporal_t3_seed42.pt"
    torch.save(model.state_dict(), ckpt)

    model.eval()
    tp = []
    with torch.no_grad():
        for x, _ in te_loader:
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                tp.append(model(x.to(DEVICE)).float().cpu().numpy())
    te_preds = np.concatenate(tp)
    return {
        "n_sequences": {"train": int(tr_m.sum()), "val": int(va_m.sum()), "test": int(te_m.sum())},
        "best_val_mae_kt": round(best_val, 3),
        "checkpoint": str(ckpt.relative_to(REPO).as_posix()),
        "sha256": sha256_file(ckpt),
        "test_metrics": evaluate_predictions(seq_y[te_m], te_preds, seq_st[te_m]),
    }


def evaluate_a5_insat(model: nn.Module | None, in_ch: int, source_name: str) -> dict[str, Any]:
    """Evaluate zero-shot physical-Kelvin transfer and storm-disjoint fine-tuning on INSAT L1C_SGP."""
    assert model is not None
    insat_df = pd.read_csv(INSAT_SPLITS)
    with h5py.File(INSAT_H5, "r") as f:
        crops = f["crops"][:]  # (204, 201, 201, 6): TIR1, TIR2, WV, MIR, VIS, SWIR

    idx_all = insat_df["h5_index"].values
    # Extract TIR1 (idx 0) and WV (idx 2)
    ir_wv = np.stack([crops[idx_all, :, :, 0], crops[idx_all, :, :, 2]], axis=-1)
    norm_insat = normalize_ir_wv(ir_wv, channels=in_ch)
    x_insat = F.interpolate(torch.from_numpy(norm_insat.transpose(0, 3, 1, 2)), size=(224, 224), mode="bilinear", align_corners=False)

    # Zero-shot on JTWC_1min (separate from IMD_3min!)
    jtwc_mask = insat_df["usa_wind_kt"].notna().values
    ds_jtwc = RAMSatelliteDataset(x_insat[jtwc_mask], insat_df.loc[jtwc_mask, "usa_wind_kt"].values.astype(np.float32))
    preds_jtwc, _ = predict_loader(model, DataLoader(ds_jtwc, batch_size=32, shuffle=False))
    zero_shot_jtwc = evaluate_predictions(
        insat_df.loc[jtwc_mask, "usa_wind_kt"].values.astype(np.float32),
        preds_jtwc,
        insat_df.loc[jtwc_mask, "storm_id"].astype(str).values,
    )

    # Storm-disjoint fine-tuning on INSAT JTWC_1min (12 train storms -> 2 val storms -> 3 test storms)
    sub = insat_df[jtwc_mask].copy().reset_index(drop=True)
    x_sub = x_insat[jtwc_mask]
    tr_m = (sub["split"] == "train").values
    va_m = (sub["split"] == "val").values
    te_m = (sub["split"] == "test").values

    ft_model = type(model) if False else None
    import copy
    ft_model = copy.deepcopy(model).to(DEVICE)
    opt = torch.optim.AdamW(ft_model.parameters(), lr=1e-4, weight_decay=1e-3)
    tr_loader = DataLoader(RAMSatelliteDataset(x_sub[tr_m], sub.loc[tr_m, "usa_wind_kt"].values.astype(np.float32)), batch_size=16, shuffle=True)
    va_loader = DataLoader(RAMSatelliteDataset(x_sub[va_m], sub.loc[va_m, "usa_wind_kt"].values.astype(np.float32)), batch_size=32, shuffle=False)
    te_loader = DataLoader(RAMSatelliteDataset(x_sub[te_m], sub.loc[te_m, "usa_wind_kt"].values.astype(np.float32)), batch_size=32, shuffle=False)

    best_v = float("inf")
    best_st = None
    for _ep in range(1, 21):
        ft_model.train()
        for x, y in tr_loader:
            x, y = x.to(DEVICE), y.to(DEVICE)
            opt.zero_grad(set_to_none=True)
            loss = F.smooth_l1_loss(ft_model(x).squeeze(-1), y, beta=5.0)
            loss.backward()
            opt.step()
        vp, _ = predict_loader(ft_model, va_loader)
        vmae = float(np.mean(np.abs(vp - sub.loc[va_m, "usa_wind_kt"].values)))
        if vmae < best_v:
            best_v = vmae
            best_st = {k: v.detach().cpu().clone() for k, v in ft_model.state_dict().items()}
    if best_st is not None:
        ft_model.load_state_dict(best_st)
    ckpt = CKPT_DIR / "model_a_A5_insat_finetuned.pt"
    torch.save(ft_model.state_dict(), ckpt)
    ft_te_preds, _ = predict_loader(ft_model, te_loader)
    ft_test_metrics = evaluate_predictions(
        sub.loc[te_m, "usa_wind_kt"].values.astype(np.float32),
        ft_te_preds,
        sub.loc[te_m, "storm_id"].astype(str).values,
    )

    return {
        "source_tcir_model": source_name,
        "wind_convention": "JTWC_1min (usa_wind_kt)",
        "zero_shot_all_201_crops": zero_shot_jtwc,
        "finetuned_insat_test_3storms": ft_test_metrics,
        "finetuned_checkpoint": str(ckpt.relative_to(REPO).as_posix()),
        "finetuned_sha256": sha256_file(ckpt),
    }


if __name__ == "__main__":
    main()
