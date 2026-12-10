"""
Vayumarg 4.0 - Controlled Candidate Training Experiment (EXP-A1)
Model: Balanced Dual-Head Satellite CNN Intensity Regressor
Hypothesis: Weighted Smooth L1 loss on severe cyclone samples (>64 kt) mitigates high-intensity
            underestimation without degrading overall test MAE.
Outputs:
- models/vayumarg/candidates/v4/v4_candidate_satellite_cnn.pt (Candidate weights, zero production mutation)
- reports/scientific/v4/TRAINING_RUN_RESULTS.json (Full training trace and metrics)
"""

import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.amp import GradScaler, autocast
from torch.utils.data import DataLoader

PROJECT_ROOT = Path("C:/Users/astra/Desktop/Project/Vayumarg")
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

CANDIDATES_DIR = PROJECT_ROOT / "models" / "vayumarg" / "candidates" / "v4"
CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)

REPORTS_DIR = PROJECT_ROOT / "reports" / "scientific" / "v4"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

from vayumarg.ml.vision.dataset import CycloneImageDataset
from vayumarg.ml.vision.models import CycloneCNNRegressor

class WeightedSmoothL1Loss(nn.Module):
    def __init__(self, high_wind_threshold: float = 64.0, high_wind_multiplier: float = 2.0, beta: float = 1.0):
        super().__init__()
        self.threshold = high_wind_threshold
        self.multiplier = high_wind_multiplier
        self.smooth_l1 = nn.SmoothL1Loss(beta=beta, reduction="none")

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        base_loss = self.smooth_l1(pred, target)
        weights = torch.where(target >= self.threshold, self.multiplier, 1.0)
        return torch.mean(base_loss * weights)

def run_experiment():
    print(f"=== STARTING EXPERIMENT EXP-A1 ON {DEVICE} ===")
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
        print(f"GPU Name: {torch.cuda.get_device_name(0)}")
        print(f"Total VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")

    manifest_path = PROJECT_ROOT / "data/processed/satellite/nasa_cyclone/dataset_manifest.json"
    
    # Datasets
    train_ds = CycloneImageDataset(manifest_path, split="train", base_dir=PROJECT_ROOT, augment=True)
    val_ds = CycloneImageDataset(manifest_path, split="val", base_dir=PROJECT_ROOT, augment=False)
    test_ds = CycloneImageDataset(manifest_path, split="test", base_dir=PROJECT_ROOT, augment=False)

    train_loader = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=0, pin_memory=True)
    val_loader = DataLoader(val_ds, batch_size=32, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False, num_workers=0)

    print(f"Train samples: {len(train_ds)}, Val samples: {len(val_ds)}, Test samples: {len(test_ds)}")

    # Initialize model from frozen production checkpoint as base initialization
    base_model_path = PROJECT_ROOT / "models/vayumarg/vision/satellite_cnn_best.pt"
    if not base_model_path.exists():
        base_model_path = PROJECT_ROOT / "models/vayumarg/satellite_cnn_best.pt"
    
    ckpt = torch.load(base_model_path, map_location=DEVICE, weights_only=True)
    state = ckpt.get("model_state_dict", ckpt)
    
    model = CycloneCNNRegressor(pretrained_backbone=False, dropout=0.2).to(DEVICE)
    model.load_state_dict(state)

    # Loss functions & Optimizer
    criterion_reg = WeightedSmoothL1Loss(high_wind_threshold=64.0, high_wind_multiplier=2.2, beta=1.0)
    criterion_cls = nn.CrossEntropyLoss()
    
    # Fine-tuning with moderate learning rate
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-2)
    scaler = GradScaler("cuda" if DEVICE.type == "cuda" else "cpu")

    epochs = 5
    epoch_traces = []
    best_val_mae = float("inf")
    candidate_save_path = CANDIDATES_DIR / "v4_candidate_satellite_cnn.pt"

    start_time_all = time.time()

    for epoch in range(1, epochs + 1):
        epoch_start = time.time()
        model.train()
        train_loss_total = 0.0
        train_samples = 0

        for batch in train_loader:
            imgs = batch["image"].to(DEVICE)
            winds = batch["wind_speed"].to(DEVICE).unsqueeze(1)
            cats = batch["category"].to(DEVICE)

            optimizer.zero_grad()
            with autocast("cuda" if DEVICE.type == "cuda" else "cpu"):
                pred_winds, pred_logits = model(imgs)
                loss_reg = criterion_reg(pred_winds, winds)
                loss_cls = criterion_cls(pred_logits, cats)
                loss = loss_reg + 0.1 * loss_cls

            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()

            train_loss_total += loss.item() * imgs.size(0)
            train_samples += imgs.size(0)

        train_loss_avg = train_loss_total / train_samples

        # Validation
        model.eval()
        val_mae_sum = 0.0
        val_rmse_sum = 0.0
        val_samples = 0

        with torch.no_grad():
            for batch in val_loader:
                imgs = batch["image"].to(DEVICE)
                winds = batch["wind_speed"].to(DEVICE).unsqueeze(1)
                cats = batch["category"].to(DEVICE)

                with autocast("cuda" if DEVICE.type == "cuda" else "cpu"):
                    pred_winds, pred_logits = model(imgs)

                err = torch.abs(pred_winds - winds)
                val_mae_sum += err.sum().item()
                val_rmse_sum += (err ** 2).sum().item()
                val_samples += imgs.size(0)

        val_mae = val_mae_sum / val_samples
        val_rmse = math.sqrt(val_rmse_sum / val_samples)
        epoch_duration = time.time() - epoch_start

        peak_vram_mb = 0.0
        if torch.cuda.is_available():
            peak_vram_mb = torch.cuda.max_memory_allocated() / (1024 * 1024)

        trace = {
            "epoch": epoch,
            "train_loss": round(train_loss_avg, 4),
            "val_mae_knots": round(val_mae, 2),
            "val_rmse_knots": round(val_rmse, 2),
            "epoch_duration_seconds": round(epoch_duration, 2),
            "peak_vram_mb": round(peak_vram_mb, 2)
        }
        epoch_traces.append(trace)
        print(f"Epoch {epoch}/{epochs} | Train Loss: {train_loss_avg:.4f} | Val MAE: {val_mae:.2f} kt | Duration: {epoch_duration:.1f}s | Peak VRAM: {peak_vram_mb:.1f} MB")

        if val_mae < best_val_mae:
            best_val_mae = val_mae
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "val_mae": val_mae,
                "experiment_id": "EXP-A1",
                "loss_config": "WeightedSmoothL1_SevereScale2.2",
            }, candidate_save_path)

    total_training_duration = time.time() - start_time_all
    print(f"Training completed in {total_training_duration:.1f}s. Best Val MAE: {best_val_mae:.2f} kt.")

    # Evaluate Candidate on Frozen Test Set
    print("Evaluating Candidate Model on Frozen Test Set (N=414)...")
    best_candidate_ckpt = torch.load(candidate_save_path, map_location=DEVICE, weights_only=False)
    model.load_state_dict(best_candidate_ckpt["model_state_dict"])
    model.eval()

    all_targets = []
    all_preds = []
    all_cats_true = []
    all_cats_pred = []

    with torch.no_grad():
        for batch in test_loader:
            imgs = batch["image"].to(DEVICE)
            winds = batch["wind_speed"]
            cats = batch["category"]

            pred_winds, pred_logits = model(imgs)
            all_targets.extend(winds.cpu().numpy().tolist())
            all_preds.extend(pred_winds.squeeze().cpu().numpy().tolist())
            all_cats_true.extend(cats.cpu().numpy().tolist())
            all_cats_pred.extend(pred_logits.argmax(dim=-1).cpu().numpy().tolist())

    y_true = np.array(all_targets)
    y_pred = np.array(all_preds)
    cat_true = np.array(all_cats_true)
    cat_pred = np.array(all_cats_pred)

    test_mae = float(np.mean(np.abs(y_pred - y_true)))
    test_rmse = float(np.sqrt(np.mean((y_pred - y_true) ** 2)))
    test_r = float(np.corrcoef(y_true, y_pred)[0, 1])
    test_cat_acc = float(np.mean(cat_pred == cat_true)) * 100.0
    within_one = float(np.mean(np.abs(cat_pred - cat_true) <= 1)) * 100.0

    # Intensity bins
    intensity_bins = {
        "Tropical Depression (<28 kt)": {"range": [0, 27], "count": 0, "mae": 0.0},
        "Deep Depression (28-33 kt)": {"range": [28, 33], "count": 0, "mae": 0.0},
        "Cyclonic Storm (34-47 kt)": {"range": [34, 47], "count": 0, "mae": 0.0},
        "Severe Cyclonic Storm (48-63 kt)": {"range": [48, 63], "count": 0, "mae": 0.0},
        "Very Severe Cyclonic Storm (64-89 kt)": {"range": [64, 89], "count": 0, "mae": 0.0},
        "Extremely Severe / Super Cyclone (>=90 kt)": {"range": [90, 200], "count": 0, "mae": 0.0},
    }
    for bin_name, bin_info in intensity_bins.items():
        low, high = bin_info["range"]
        mask = (y_true >= low) & (y_true <= high)
        count = int(np.sum(mask))
        bin_info["count"] = count
        if count > 0:
            bin_info["mae"] = round(float(np.mean(np.abs(y_pred[mask] - y_true[mask]))), 2)

    # Compute candidate file hash
    import hashlib
    with open(candidate_save_path, "rb") as f:
        cand_sha = hashlib.sha256(f.read()).hexdigest()

    run_results = {
        "metadata": {
            "experiment_id": "EXP-A1",
            "timestamp_iso": "2026-11-22T21:56:00Z",
            "evaluator": "Antigravity (Gemini 3.8 Flash)",
            "device": str(DEVICE),
            "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "N/A",
            "status": "COMPLETED_CANDIDATE_EVALUATED"
        },
        "training_configuration": {
            "model_architecture": "CycloneCNNRegressor (ResNet-18 Backbone)",
            "base_checkpoint_init": "models/vayumarg/vision/satellite_cnn_best.pt",
            "candidate_output_path": str(candidate_save_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "candidate_sha256": cand_sha,
            "loss_function": "WeightedSmoothL1Loss(threshold=64kt, weight=2.2) + 0.1 * CrossEntropy",
            "optimizer": "AdamW(lr=1e-4, weight_decay=0.01)",
            "batch_size": 32,
            "mixed_precision": "torch.amp.autocast(fp16)",
            "total_epochs": epochs,
            "total_training_duration_seconds": round(total_training_duration, 2),
            "peak_vram_mb": round(max([t["peak_vram_mb"] for t in epoch_traces]), 2)
        },
        "epoch_traces": epoch_traces,
        "frozen_test_evaluation": {
            "test_sample_count": len(test_ds),
            "candidate_metrics": {
                "mae_knots": round(test_mae, 2),
                "rmse_knots": round(test_rmse, 2),
                "pearson_r": round(test_r, 4),
                "category_accuracy_pct": round(test_cat_acc, 2),
                "within_one_category_pct": round(within_one, 2)
            },
            "baseline_a1_comparison": {
                "baseline_mae": 10.00,
                "candidate_mae": round(test_mae, 2),
                "baseline_rmse": 14.26,
                "candidate_rmse": round(test_rmse, 2),
                "baseline_severe_bin_mae": 15.64,
                "candidate_severe_bin_mae": intensity_bins["Very Severe Cyclonic Storm (64-89 kt)"]["mae"]
            },
            "intensity_bins": intensity_bins
        }
    }

    out_file = REPORTS_DIR / "TRAINING_RUN_RESULTS.json"
    with open(out_file, "w") as f:
        json.dump(run_results, f, indent=2)
    print(f"Training run results saved to {out_file}")
    return run_results

if __name__ == "__main__":
    run_experiment()
