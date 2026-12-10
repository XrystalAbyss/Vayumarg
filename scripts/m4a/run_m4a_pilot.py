"""Gate 7: Limited Training Pilot on Expanded INSAT Development Cohort (Train/Val Only).

Compares:
1. M3 EfficientNet-B0 IR-only (from m3_a2_efficientnet_b0_ir1_seed42.pt) adapted on train, evaluated on val
2. M3 ResNet-18 IR+WV partial fine-tune (layer4+fc from m3_a3_resnet18_ir1_wv_seed42.pt) adapted on train, evaluated on val

Strictly excludes the pre-registered protected holdout (test) storms!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scripts.m3.train_m3_model_a import (  # noqa: E402
    DEVICE,
    RAMSatelliteDataset,
    build_backbone,
    normalize_ir_wv,
    set_seed,
    sha256_file,
)

D0_H5 = REPO / "data/processed/satellite/insat_l1c_crops_d0.h5"
D0_CSV = REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv"
M4A_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5"
M4A_CSV = REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv"
M3_CKPT = REPO / "models/vayumarg/candidates/m3"
OUT_JSON = REPO / "reports/evaluation_sprint/M4A/TRAINING_PILOT_RESULTS.json"


def load_dev_tensors() -> tuple[torch.Tensor, np.ndarray, np.ndarray]:
    d0_df = pd.read_csv(D0_CSV)
    m4a_df = pd.read_csv(M4A_CSV)

    with h5py.File(D0_H5, "r") as hf:
        raw_d0 = hf["crops"][:][d0_df["h5_index"].values][:, :, :, [0, 2]]
    with h5py.File(M4A_H5, "r") as hf:
        raw_m4a = hf["crops"][:][m4a_df["h5_index"].values][:, :, :, [0, 2]]

    # Strictly train + val only (never touch test / protected holdout)
    d0_dev = d0_df["split"].isin(["train", "val"]).values & np.isfinite(d0_df["usa_wind_kt"].values)
    m4a_dev = m4a_df["split"].isin(["train", "val"]).values & np.isfinite(m4a_df["usa_wind_kt"].values)

    raw_cat = np.concatenate([raw_d0[d0_dev], raw_m4a[m4a_dev]], axis=0)
    y_cat = np.concatenate([
        d0_df.loc[d0_dev, "usa_wind_kt"].values.astype(np.float32),
        m4a_df.loc[m4a_dev, "usa_wind_kt"].values.astype(np.float32),
    ])
    sp_cat = np.concatenate([
        d0_df.loc[d0_dev, "split"].values,
        m4a_df.loc[m4a_dev, "split"].values,
    ])
    norm = normalize_ir_wv(raw_cat, channels=2)
    x_224 = F.interpolate(torch.from_numpy(norm).permute(0, 3, 1, 2), size=(224, 224), mode="bilinear", align_corners=False)
    return x_224, y_cat, sp_cat


def run_pilot_model(name: str, arch: str, ch: int, ckpt: Path, unfreeze: str, x: torch.Tensor, y: np.ndarray, sp: np.ndarray) -> dict:
    set_seed(42)
    tr_m = sp == "train"
    va_m = sp == "val"
    m = build_backbone(arch, ch, dropout=0.2, pretrained=False).to(DEVICE)
    m.load_state_dict(torch.load(ckpt, map_location=DEVICE, weights_only=True))

    # Baseline val before adaptation
    m.eval()
    with torch.no_grad():
        vp0 = m(x[va_m, :ch].to(DEVICE)).squeeze(-1).cpu().numpy()
    val_mae_before = float(np.mean(np.abs(vp0 - y[va_m])))

    for pname, p in m.named_parameters():
        if unfreeze == "layer4_fc":
            p.requires_grad = pname.startswith("layer4.") or pname.startswith("fc.")
        else:
            p.requires_grad = True

    lr = 1.5e-4 if unfreeze == "layer4_fc" else 5e-5
    opt = torch.optim.AdamW(filter(lambda p: p.requires_grad, m.parameters()), lr=lr, weight_decay=1e-4)
    loader = DataLoader(RAMSatelliteDataset(x[tr_m, :ch], y[tr_m]), batch_size=16, shuffle=True)

    best_val = float("inf")
    best_ep = 0
    t0 = time.time()
    for ep in range(1, 21):
        m.train()
        for bx, by in loader:
            bx, by = bx.to(DEVICE), by.to(DEVICE)
            opt.zero_grad()
            loss = F.smooth_l1_loss(m(bx).squeeze(-1), by, beta=5.0)
            loss.backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            vp = m(x[va_m, :ch].to(DEVICE)).squeeze(-1).cpu().numpy()
        vmae = float(np.mean(np.abs(vp - y[va_m])))
        if vmae < best_val:
            best_val = vmae
            best_ep = ep

    return {
        "model": name,
        "base_checkpoint": str(ckpt.relative_to(REPO)),
        "base_checkpoint_sha256": sha256_file(ckpt),
        "train_samples": int(tr_m.sum()),
        "val_samples": int(va_m.sum()),
        "val_mae_before_adapt_kt": round(val_mae_before, 3),
        "best_val_mae_after_adapt_kt": round(best_val, 3),
        "best_epoch": best_ep,
        "elapsed_sec": round(time.time() - t0, 2),
    }


def main() -> None:
    x, y, sp = load_dev_tensors()
    res = {
        "generated_utc": "2026-11-29",
        "protected_holdout_evaluated": False,
        "note": "Limited Gate 7 pilot evaluated strictly on train/val development storms; protected holdout untouched.",
        "effnet_b0_ir1": run_pilot_model(
            "M4A_Pilot_EffNetB0_IR1", "efficientnet_b0", 1, M3_CKPT / "m3_a2_efficientnet_b0_ir1_seed42.pt", "all", x, y, sp
        ),
        "resnet18_ir1_wv_partial_ft": run_pilot_model(
            "M4A_Pilot_ResNet18_IR_WV_PartialFT", "resnet18", 2, M3_CKPT / "m3_a3_resnet18_ir1_wv_seed42.pt", "layer4_fc", x, y, sp
        ),
    }
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
