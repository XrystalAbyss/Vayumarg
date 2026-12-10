"""Phase 5 & 6: Controlled Source-Domain Retraining & Evaluation.

Implements the targeted scientific correction:
1. Target Normalization: y_norm = (y - train_mean) / train_std
   Inverse transform at inference: y_pred_kt = y_pred_norm * train_std + train_mean
2. Pretrained Backbone Initialization: models.resnet18(weights=DEFAULT)
3. Preserves exact storm-disjoint train/val/test partitions (seed 42).
4. Trains controlled T0_corrected (IR1) and T1_corrected (IR1+WV).
5. Evaluates on identical held-out test set (444 frames, 12 storms) against baselines.
6. Evaluates on 10 authentic INSAT maritime frames.
"""

import sys
import os
import json
import time
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Subset

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = BASE_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIRMultispectralDataset
from vayumarg.ml.vision.dataset import wind_to_category_index
from scripts.ml.train_multispectral_experiment import get_authentic_insat_samples
from scripts.ml.diagnose_p14d_phase3_norm_parity import load_insat_channels_raw, preprocess_tensor

OUT_DIR = BASE_DIR / "reports" / "v3" / "p14d_diagnostics"
CANDIDATES_DIR = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates"
HDF5_PATH = BASE_DIR / "data" / "raw" / "satellite" / "tcir" / "TCIR-CPAC_IO_SH.h5"
MANIFEST_PATH = BASE_DIR / "reports" / "v3" / "p14c_preregistered_experiment_manifest.json"


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    return h.hexdigest()


class NormalizedMultiTaskLoss(nn.Module):
    """L1 Loss on normalized intensity + CE Loss on category index."""

    def __init__(self, reg_weight: float = 1.0, cls_weight: float = 0.2):
        super().__init__()
        self.reg_loss = nn.L1Loss()
        self.cls_loss = nn.CrossEntropyLoss()
        self.reg_weight = reg_weight
        self.cls_weight = cls_weight

    def forward(self, pred_norm, pred_cat, true_norm, true_cat):
        l_reg = self.reg_loss(pred_norm, true_norm)
        l_cls = self.cls_loss(pred_cat, true_cat)
        total = self.reg_weight * l_reg + self.cls_weight * l_cls
        return total, l_reg, l_cls


def evaluate_model_normalized(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
    train_mean: float,
    train_std: float,
) -> dict:
    model.eval()
    all_preds = []
    all_targets = []
    all_sids = []

    with torch.no_grad():
        for batch in loader:
            x = batch["tensor"].to(device)
            y_kt = batch["wind_kt"].numpy()
            sids = batch["storm_id"]

            with torch.amp.autocast("cuda" if device.type == "cuda" else "cpu"):
                pred_norm, _ = model(x)

            # Inverse transform from normalized space to knots
            pred_kt = pred_norm.cpu().numpy().flatten() * train_std + train_mean

            all_preds.extend(pred_kt)
            all_targets.extend(y_kt.flatten())
            all_sids.extend(sids)

    preds = np.array(all_preds)
    targets = np.array(all_targets)
    errors = preds - targets
    abs_errors = np.abs(errors)

    mae = float(np.mean(abs_errors))
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    bias = float(np.mean(errors))
    med_ae = float(np.median(abs_errors))

    df_eval = pd.DataFrame({"sid": all_sids, "error": errors, "abs_error": abs_errors})
    storm_maes = df_eval.groupby("sid")["abs_error"].mean()
    storm_macro_mae = float(storm_maes.mean())

    per_storm = {
        str(sid): {
            "n_frames": int(len(grp)),
            "mae": round(float(grp["abs_error"].mean()), 2),
            "bias": round(float(grp["error"].mean()), 2),
        }
        for sid, grp in df_eval.groupby("sid")
    }

    return {
        "n_samples": len(preds),
        "n_storms": len(storm_maes),
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mean_bias": round(bias, 2),
        "median_ae": round(med_ae, 2),
        "storm_macro_mae": round(storm_macro_mae, 2),
        "pred_min": round(float(preds.min()), 2),
        "pred_max": round(float(preds.max()), 2),
        "pred_mean": round(float(preds.mean()), 2),
        "pred_std": round(float(preds.std()), 2),
        "per_storm": per_storm,
    }


def train_corrected_model(
    exp_name: str,
    channels: list[str],
    ablation_id: str,
    train_loader: DataLoader,
    val_loader: DataLoader,
    device: torch.device,
    train_mean: float,
    train_std: float,
    max_epochs: int = 12,
    lr: float = 3e-4,
) -> tuple[Path, dict]:
    print(f"\n=======================================================")
    print(f"TRAINING CORRECTED EXPERIMENT: {exp_name} ({', '.join(channels)})")
    print(f"Target Normalization: Mean={train_mean:.2f} kt, Std={train_std:.2f} kt")
    print(f"=======================================================")

    model = MultispectralCycloneCNN(ablation_id=ablation_id, pretrained_backbone=True).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max_epochs, eta_min=1e-5)
    criterion = NormalizedMultiTaskLoss(reg_weight=1.0, cls_weight=0.2)
    scaler = torch.amp.GradScaler("cuda" if device.type == "cuda" else "cpu")

    candidate_path = CANDIDATES_DIR / f"satellite_cnn_candidate_{exp_name.lower()}.pt"
    best_val_mae = float("inf")
    history = []

    start_time = time.time()
    for epoch in range(1, max_epochs + 1):
        model.train()
        epoch_losses = []
        epoch_reg_losses = []

        for batch in train_loader:
            x = batch["tensor"].to(device)
            y_kt = batch["wind_kt"].view(-1, 1).to(device)
            y_cat = batch["category_idx"].to(device)

            # Target normalization
            y_norm = (y_kt - train_mean) / train_std

            optimizer.zero_grad()
            with torch.amp.autocast("cuda" if device.type == "cuda" else "cpu"):
                pred_norm, pred_cat = model(x)
                total_loss, l_reg, l_cls = criterion(pred_norm, pred_cat, y_norm, y_cat)

            scaler.scale(total_loss).backward()
            scaler.step(optimizer)
            scaler.update()

            epoch_losses.append(total_loss.item())
            epoch_reg_losses.append(l_reg.item())

        scheduler.step()

        train_loss = float(np.mean(epoch_losses))
        train_reg_mae_kt = float(np.mean(epoch_reg_losses)) * train_std

        # Evaluate on validation set
        val_metrics = evaluate_model_normalized(model, val_loader, device, train_mean, train_std)
        val_mae = val_metrics["mae"]

        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "train_mae_kt": round(train_reg_mae_kt, 2),
            "val_mae_kt": val_mae,
            "val_rmse_kt": val_metrics["rmse"],
            "pred_mean_kt": val_metrics["pred_mean"],
        })

        print(
            f"  Epoch {epoch:02d}/{max_epochs:02d} | Train Loss: {train_loss:.4f} "
            f"| Train MAE: {train_reg_mae_kt:.2f} kt | Val MAE: {val_mae:.2f} kt (Pred Mean: {val_metrics['pred_mean']:.1f} kt)"
        )

        if val_mae < best_val_mae:
            best_val_mae = val_mae
            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "val_metrics": val_metrics,
                    "channels": channels,
                    "ablation_id": ablation_id,
                    "exp_name": exp_name,
                    "target_normalization": {"mean": train_mean, "std": train_std},
                    "pretrained_backbone": True,
                },
                candidate_path,
            )
            print(f"    --> Saved new best corrected candidate: {candidate_path.name} (Val MAE: {val_mae:.2f} kt)")

    total_time = time.time() - start_time
    print(f"[COMPLETE] {exp_name} finished in {total_time:.1f}s. Best Val MAE: {best_val_mae:.2f} kt")

    # Load best checkpoint
    best_ckpt = torch.load(candidate_path, map_location=device, weights_only=False)
    model.load_state_dict(best_ckpt["model_state_dict"])
    ckpt_sha = compute_sha256(candidate_path)

    summary = {
        "exp_name": exp_name,
        "channels": channels,
        "checkpoint_path": str(candidate_path),
        "checkpoint_sha256": ckpt_sha,
        "best_epoch": best_ckpt["epoch"],
        "best_val_mae": best_val_mae,
        "total_train_time_sec": round(total_time, 1),
        "target_normalization": {"mean": train_mean, "std": train_std},
        "history": history,
    }
    return candidate_path, summary


def evaluate_on_insat_cases(
    model_paths: dict[str, tuple[Path, dict]],
    device: torch.device,
) -> dict:
    """Evaluate models on the 10 authentic INSAT maritime frames."""
    print("\n=======================================================")
    print("PHASE 7: EVALUATION OF CORRECTED MODELS ON INSAT CASES")
    print("=======================================================")

    insat_samples = get_authentic_insat_samples()
    results = {}

    for name, (ckpt_path, norm_params) in model_paths.items():
        ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
        ablation = ckpt.get("ablation_id", "A0")
        channels = ckpt.get("channels", ["IR1"])
        t_mean = norm_params["mean"]
        t_std = norm_params["std"]

        model = MultispectralCycloneCNN(ablation_id=ablation, pretrained_backbone=True).to(device)
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()

        predictions = []
        errors = []

        for sample in insat_samples:
            crop_path = Path(sample["crop_path"])
            raw = load_insat_channels_raw(crop_path)
            truth = float(sample["ground_truth_wind_kt"])

            tensor = preprocess_tensor(raw, channels, mode="tcir_standard").to(device)
            with torch.no_grad():
                pred_norm, _ = model(tensor)
            pred_kt = float(pred_norm.cpu().item() * t_std + t_mean)
            err = pred_kt - truth

            predictions.append({
                "sample_id": sample["sample_id"],
                "cyclone": sample["cyclone_name"],
                "truth_wind_kt": truth,
                "pred_wind_kt": round(pred_kt, 2),
                "error_kt": round(err, 2),
            })
            errors.append(abs(err))

        mae = float(np.mean(errors))
        results[name] = {
            "checkpoint_sha256": compute_sha256(ckpt_path),
            "insat_mae_kt": round(mae, 2),
            "mean_bias_kt": round(float(np.mean([p["error_kt"] for p in predictions])), 2),
            "cases": predictions,
        }
        print(f"  -> Model {name}: INSAT Zero-Shot MAE = {mae:.2f} kt (Bias: {results[name]['mean_bias_kt']:.2f} kt)")

    return results


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[DEVICE] Compute device: {device} ({torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'})")

    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)

    train_storms = manifest["train_storms"]
    val_storms = manifest["val_storms"]
    test_storms = manifest["test_storms"]

    ds_full = TCIRMultispectralDataset(HDF5_PATH, channels="T1", target_size=128)
    info_df = ds_full.metadata_df
    region_col = "basin" if "basin" in info_df.columns else "region"
    io_mask = (info_df[region_col].str.upper() == "IO") & (info_df["lat"] >= 0.0)
    io_df = info_df.loc[io_mask]

    train_idx = io_df[io_df["sid"].isin(train_storms)].index.tolist()
    val_idx = io_df[io_df["sid"].isin(val_storms)].index.tolist()
    test_idx = io_df[io_df["sid"].isin(test_storms)].index.tolist()

    train_vmax = io_df.loc[train_idx, "vmax"].dropna().values.astype(float)
    train_mean = float(np.mean(train_vmax))
    train_std = float(np.std(train_vmax))

    print(f"Training Population: {len(train_idx)} frames across {len(train_storms)} cyclones.")
    print(f"Training Wind Stats: Mean = {train_mean:.2f} kt, Std = {train_std:.2f} kt")

    ds_t0 = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
    ds_t1 = TCIRMultispectralDataset(HDF5_PATH, channels="T1", target_size=128)

    loader_train_t0 = DataLoader(Subset(ds_t0, train_idx), batch_size=32, shuffle=True, num_workers=0)
    loader_val_t0 = DataLoader(Subset(ds_t0, val_idx), batch_size=32, shuffle=False, num_workers=0)
    loader_test_t0 = DataLoader(Subset(ds_t0, test_idx), batch_size=32, shuffle=False, num_workers=0)

    loader_train_t1 = DataLoader(Subset(ds_t1, train_idx), batch_size=32, shuffle=True, num_workers=0)
    loader_val_t1 = DataLoader(Subset(ds_t1, val_idx), batch_size=32, shuffle=False, num_workers=0)
    loader_test_t1 = DataLoader(Subset(ds_t1, test_idx), batch_size=32, shuffle=False, num_workers=0)

    # Train T0_corrected
    ckpt_t0, summary_t0 = train_corrected_model(
        "T0_CORRECTED", ["IR1"], "A0",
        loader_train_t0, loader_val_t0, device,
        train_mean, train_std, max_epochs=12, lr=3e-4
    )

    # Train T1_corrected
    ckpt_t1, summary_t1 = train_corrected_model(
        "T1_CORRECTED", ["IR1", "WV"], "A1",
        loader_train_t1, loader_val_t1, device,
        train_mean, train_std, max_epochs=12, lr=3e-4
    )

    # Independent Held-Out Evaluation
    print("\n=======================================================")
    print("PHASE 6: INDEPENDENT EVALUATION OF CORRECTED MODELS")
    print("=======================================================")

    model_t0 = MultispectralCycloneCNN(ablation_id="A0", pretrained_backbone=True).to(device)
    model_t0.load_state_dict(torch.load(ckpt_t0, map_location=device, weights_only=False)["model_state_dict"])
    test_metrics_t0 = evaluate_model_normalized(model_t0, loader_test_t0, device, train_mean, train_std)

    model_t1 = MultispectralCycloneCNN(ablation_id="A1", pretrained_backbone=True).to(device)
    model_t1.load_state_dict(torch.load(ckpt_t1, map_location=device, weights_only=False)["model_state_dict"])
    test_metrics_t1 = evaluate_model_normalized(model_t1, loader_test_t1, device, train_mean, train_std)

    delta_mae = round(test_metrics_t0["mae"] - test_metrics_t1["mae"], 2)

    print(f"T0 Corrected Test MAE: {test_metrics_t0['mae']} kt (RMSE: {test_metrics_t0['rmse']} kt, Bias: {test_metrics_t0['mean_bias']} kt, Median AE: {test_metrics_t0['median_ae']} kt)")
    print(f"T1 Corrected Test MAE: {test_metrics_t1['mae']} kt (RMSE: {test_metrics_t1['rmse']} kt, Bias: {test_metrics_t1['mean_bias']} kt, Median AE: {test_metrics_t1['median_ae']} kt)")
    print(f"Corrected Pred Range T0: [{test_metrics_t0['pred_min']}, {test_metrics_t0['pred_max']}] kt (Mean: {test_metrics_t0['pred_mean']} kt, Std: {test_metrics_t0['pred_std']} kt)")
    print(f"Corrected Pred Range T1: [{test_metrics_t1['pred_min']}, {test_metrics_t1['pred_max']}] kt (Mean: {test_metrics_t1['pred_mean']} kt, Std: {test_metrics_t1['pred_std']} kt)")
    print(f"Multispectral Delta (T0 - T1): {'+' if delta_mae > 0 else ''}{delta_mae} kt")

    # Evaluate on INSAT Cases
    insat_eval = evaluate_on_insat_cases({
        "T0_CORRECTED": (ckpt_t0, {"mean": train_mean, "std": train_std}),
        "T1_CORRECTED": (ckpt_t1, {"mean": train_mean, "std": train_std}),
    }, device)

    # Save complete recovery ledger
    recovery_ledger = {
        "summary_t0": summary_t0,
        "summary_t1": summary_t1,
        "test_metrics_t0": test_metrics_t0,
        "test_metrics_t1": test_metrics_t1,
        "delta_mae_kt": delta_mae,
        "insat_eval": insat_eval,
    }

    out_file = OUT_DIR / "p14d_controlled_recovery_results.json"
    with open(out_file, "w") as f:
        json.dump(recovery_ledger, f, indent=2)

    print(f"\n[SAVED] Controlled recovery results written to: {out_file}")


if __name__ == "__main__":
    main()
