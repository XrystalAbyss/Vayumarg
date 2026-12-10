import sys
from pathlib import Path
import json
import time
import torch
import torch.nn as nn
import numpy as np
from torch.utils.data import DataLoader, Subset

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIRMultispectralDataset
from vayumarg.ml.vision.dataset import wind_to_category_index

HDF5_PATH = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
MANIFEST_PATH = BASE_DIR / "reports/v3/p14c_preregistered_experiment_manifest.json"

with open(MANIFEST_PATH, "r") as f:
    manifest = json.load(f)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[DEVICE] Compute device: {device}")

ds_t0 = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
info_df = ds_t0.metadata_df
region_col = "basin" if "basin" in info_df.columns else "region"
io_mask = (info_df[region_col].str.upper() == "IO") & (info_df["lat"] >= 0.0)
io_df = info_df.loc[io_mask]

train_storms = manifest["train_storms"]
val_storms = manifest["val_storms"]

train_idx = io_df[io_df["sid"].isin(train_storms)].index.tolist()
val_idx = io_df[io_df["sid"].isin(val_storms)].index.tolist()

train_vmax = io_df.loc[train_idx, "vmax"].dropna().values.astype(float)
val_vmax = io_df.loc[val_idx, "vmax"].dropna().values.astype(float)

train_mean = float(np.mean(train_vmax))
train_std = float(np.std(train_vmax))

loader_train = DataLoader(Subset(ds_t0, train_idx), batch_size=32, shuffle=True, num_workers=0)
loader_val = DataLoader(Subset(ds_t0, val_idx), batch_size=32, shuffle=False, num_workers=0)

configs = [
    {
        "id": "ORIG_P14C",
        "name": "Original Config (Raw Targets, Random Init, lr=1e-4)",
        "standardize_targets": False,
        "pretrained_backbone": False,
        "lr": 1e-4,
        "epochs": 4,
    },
    {
        "id": "TARGET_STD_ONLY",
        "name": "Target Standardization Only (Std Targets, Random Init, lr=3e-4)",
        "standardize_targets": True,
        "pretrained_backbone": False,
        "lr": 3e-4,
        "epochs": 4,
    },
    {
        "id": "PRETRAINED_ONLY",
        "name": "Pretrained Backbone Only (Raw Targets, Pretrained Init, lr=3e-4)",
        "standardize_targets": False,
        "pretrained_backbone": True,
        "lr": 3e-4,
        "epochs": 4,
    },
    {
        "id": "BOTH_P14D",
        "name": "Both Interventions (Std Targets + Pretrained Init, lr=3e-4)",
        "standardize_targets": True,
        "pretrained_backbone": True,
        "lr": 3e-4,
        "epochs": 4,
    },
]

attribution_results = []

for cfg in configs:
    print(f"\n=======================================================")
    print(f"RUNNING ABLATION: {cfg['name']}")
    print(f"=======================================================")
    
    model = MultispectralCycloneCNN(ablation_id="A0", pretrained_backbone=cfg["pretrained_backbone"]).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=1e-4)
    reg_criterion = nn.L1Loss()
    cls_criterion = nn.CrossEntropyLoss()
    
    epoch_logs = []
    
    t0 = time.time()
    for ep in range(1, cfg["epochs"] + 1):
        model.train()
        train_reg_losses = []
        backbone_grad_norms = []
        head_grad_norms = []
        
        for batch in loader_train:
            x = batch["tensor"].to(device)
            y_raw = batch["wind_kt"].to(device).float()
            cat = batch["category_idx"].to(device)
            
            optimizer.zero_grad()
            pred_norm, pred_cat = model(x)
            
            if cfg["standardize_targets"]:
                y_target = (y_raw - train_mean) / train_std
            else:
                y_target = y_raw
                
            l_reg = reg_criterion(pred_norm.flatten(), y_target.flatten())
            l_cls = cls_criterion(pred_cat, cat)
            loss = l_reg + 0.2 * l_cls
            loss.backward()
            
            # Record gradient norms
            b_params = list(model.layer1.parameters()) + list(model.layer2.parameters()) + list(model.layer3.parameters()) + list(model.layer4.parameters())
            h_params = list(model.regressor_head.parameters())
            b_norm = torch.norm(torch.stack([torch.norm(p.grad.detach(), 2) for p in b_params if p.grad is not None]), 2).item()
            h_norm = torch.norm(torch.stack([torch.norm(p.grad.detach(), 2) for p in h_params if p.grad is not None]), 2).item()
            
            backbone_grad_norms.append(b_norm)
            head_grad_norms.append(h_norm)
            train_reg_losses.append(l_reg.item())
            
            optimizer.step()
            
        # Validation pass
        model.eval()
        val_preds = []
        with torch.no_grad():
            for batch in loader_val:
                x = batch["tensor"].to(device)
                p_norm, _ = model(x)
                if cfg["standardize_targets"]:
                    p_kt = p_norm.cpu().numpy().flatten() * train_std + train_mean
                else:
                    p_kt = p_norm.cpu().numpy().flatten()
                val_preds.extend(p_kt)
                
        preds_arr = np.array(val_preds)
        val_mae = float(np.mean(np.abs(preds_arr - val_vmax)))
        pred_mean = float(np.mean(preds_arr))
        pred_min = float(np.min(preds_arr))
        pred_max = float(np.max(preds_arr))
        
        log_entry = {
            "epoch": ep,
            "train_reg_loss": round(float(np.mean(train_reg_losses)), 4),
            "mean_backbone_grad_norm": round(float(np.mean(backbone_grad_norms)), 4),
            "mean_head_grad_norm": round(float(np.mean(head_grad_norms)), 4),
            "val_mae_kt": round(val_mae, 2),
            "pred_mean_kt": round(pred_mean, 2),
            "pred_min_kt": round(pred_min, 2),
            "pred_max_kt": round(pred_max, 2),
        }
        epoch_logs.append(log_entry)
        print(f"  Epoch {ep}: RegLoss={log_entry['train_reg_loss']:.4f}, HeadGradNorm={log_entry['mean_head_grad_norm']:.4f}, ValMAE={val_mae:.2f} kt, PredMean={pred_mean:.2f} kt, Range=[{pred_min:.2f}, {pred_max:.2f}]")
        
    elapsed = time.time() - t0
    attribution_results.append({
        "config_id": cfg["id"],
        "name": cfg["name"],
        "runtime_sec": round(elapsed, 1),
        "final_val_mae_kt": epoch_logs[-1]["val_mae_kt"],
        "final_pred_mean_kt": epoch_logs[-1]["pred_mean_kt"],
        "final_pred_range": [epoch_logs[-1]["pred_min_kt"], epoch_logs[-1]["pred_max_kt"]],
        "history": epoch_logs,
    })

out_file = BASE_DIR / "reports/v3/p14d_diagnostics/p14dr_learning_attribution_ablation.json"
with open(out_file, "w") as f:
    json.dump(attribution_results, f, indent=2)
print(f"\nSaved attribution ablation to {out_file}")
