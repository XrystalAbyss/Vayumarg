"""Phase M3 — Part D: Advanced Model A (Satellite Intensity) Optuna HPO, Multi-Seed Finalists, A4 Temporal vs Smoothing & A5 INSAT Transfer.

Experiments:
- M3-A1: Optimized ResNet-18 (IR1-only, 224x224)
- M3-A2: EfficientNet-B0 (IR1-only, 224x224, matched cohorts)
- M3-A3: Controlled IR1+WV 2-channel fusion with per-channel physical normalization
- M3-A4: Past-only T=3 temporal sequence ResNet-18+GRU vs causal smoothing of single-frame M3-A1
- M3-A5: TCIR-to-INSAT transfer comparing Zero-Shot, Frozen-Encoder+Head, Partial Fine-Tune (layer4+fc), and Bounded Full Fine-Tune on identical INSAT samples.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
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
from torch.utils.data import DataLoader, Dataset
from torchvision import models

optuna.logging.set_verbosity(optuna.logging.WARNING)

REPO = Path(__file__).resolve().parents[2]
TCIR_H5 = REPO / "data/processed/satellite/tcir_io_clean.h5"
TCIR_SPLITS = REPO / "data/processed/datasets_d0/dataset_a_tcir_splits.csv"
INSAT_H5 = REPO / "data/processed/satellite/insat_l1c_crops_d0.h5"
INSAT_SPLITS = REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv"

M3_CKPT_DIR = REPO / "models/vayumarg/candidates/m3"
M3_CKPT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = REPO / "reports/evaluation_sprint/M3"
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
    out = np.zeros((arr.shape[0], arr.shape[1], arr.shape[2], channels), dtype=np.float32)
    ir1 = np.clip(np.nan_to_num(arr[:, :, :, 0], nan=245.0), 170.0, 320.0)
    out[:, :, :, 0] = (ir1 - 245.0) / 35.0
    if channels == 2:
        wv = np.clip(np.nan_to_num(arr[:, :, :, 1], nan=235.0), 180.0, 270.0)
        out[:, :, :, 1] = (wv - 235.0) / 18.0
    return out


class RAMSatelliteDataset(Dataset):
    def __init__(self, images_nchw: torch.Tensor, targets: np.ndarray):
        self.images = images_nchw
        self.targets = torch.tensor(targets, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.targets)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        return self.images[idx], self.targets[idx]


def rotate_batch_gpu(x: torch.Tensor, aug_rot_deg: float) -> torch.Tensor:
    if aug_rot_deg <= 0:
        return x
    b = x.shape[0]
    angles = (torch.rand(b, device=x.device) * 2.0 - 1.0) * (aug_rot_deg * math.pi / 180.0)
    cos_a, sin_a = torch.cos(angles), torch.sin(angles)
    theta = torch.zeros((b, 2, 3), device=x.device, dtype=x.dtype)
    theta[:, 0, 0] = cos_a
    theta[:, 0, 1] = -sin_a
    theta[:, 1, 0] = sin_a
    theta[:, 1, 1] = cos_a
    grid = F.affine_grid(theta, x.size(), align_corners=False)
    return F.grid_sample(x, grid, mode="bilinear", padding_mode="border", align_corners=False)


def build_backbone(arch: str, in_channels: int, dropout: float = 0.2, pretrained: bool = True) -> nn.Module:
    if arch == "resnet18":
        weights = models.ResNet18_Weights.DEFAULT if pretrained else None
        m = models.resnet18(weights=weights)
        old = m.conv1
        new = nn.Conv2d(in_channels, old.out_channels, old.kernel_size, old.stride, old.padding, bias=False)
        with torch.no_grad():
            new.weight.copy_(old.weight.mean(dim=1, keepdim=True).repeat(1, in_channels, 1, 1))
        m.conv1 = new
        m.fc = nn.Sequential(nn.Dropout(dropout), nn.Linear(m.fc.in_features, 1))
        return m
    if arch == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
        m = models.efficientnet_b0(weights=weights)
        old = m.features[0][0]
        new = nn.Conv2d(in_channels, old.out_channels, old.kernel_size, old.stride, old.padding, bias=False)
        with torch.no_grad():
            new.weight.copy_(old.weight.mean(dim=1, keepdim=True).repeat(1, in_channels, 1, 1))
        m.features[0][0] = new
        in_f = m.classifier[1].in_features
        m.classifier = nn.Sequential(nn.Dropout(dropout), nn.Linear(in_f, 1))
        return m
    raise ValueError(f"Unknown arch: {arch}")


def compute_loss(pred: torch.Tensor, target: torch.Tensor, loss_type: str) -> torch.Tensor:
    if loss_type == "mae":
        return F.l1_loss(pred, target)
    if loss_type == "smooth_l1":
        return F.smooth_l1_loss(pred, target, beta=5.0)
    if loss_type == "severity_weighted_huber":
        weights = 1.0 + torch.clamp((target - 34.0) / 60.0, min=0.0, max=1.0)
        return torch.mean(F.smooth_l1_loss(pred, target, beta=5.0, reduction="none") * weights)
    raise ValueError(loss_type)


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray, storm_ids: np.ndarray) -> dict[str, Any]:
    err = y_pred - y_true
    abs_err = np.abs(err)
    df = pd.DataFrame({"storm_id": storm_ids, "y_true": y_true, "y_pred": y_pred, "abs_err": abs_err})
    storm_means = df.groupby("storm_id")["abs_err"].mean()
    rng = np.random.default_rng(42)
    uniq = storm_means.index.to_numpy()
    s_groups = {s: df[df["storm_id"] == s]["abs_err"].to_numpy() for s in uniq}
    boots = [float(np.mean(np.concatenate([s_groups[s] for s in rng.choice(uniq, size=len(uniq), replace=True)]))) for _ in range(2000)]
    hi_mask = y_true >= 64.0
    r_val = float(pearsonr(y_true, y_pred)[0]) if len(y_true) > 2 and np.std(y_pred) > 1e-6 else 0.0
    return {
        "n_samples": int(len(y_true)),
        "n_storms": int(len(uniq)),
        "mae_kt": round(float(np.mean(abs_err)), 3),
        "rmse_kt": round(float(np.sqrt(np.mean(err ** 2))), 3),
        "bias_kt": round(float(np.mean(err)), 3),
        "pearson_r": round(r_val, 4),
        "storm_equal_mae_kt": round(float(storm_means.mean()), 3),
        "bootstrap_ci95_mae_kt": [round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
        "high_intensity_ge_64kt_n": int(hi_mask.sum()),
        "high_intensity_ge_64kt_mae_kt": round(float(np.mean(abs_err[hi_mask])), 3) if hi_mask.any() else None,
        "per_storm_mae_kt": {str(k): round(float(v), 3) for k, v in storm_means.items()},
    }


def load_tcir_ram() -> tuple[torch.Tensor, pd.DataFrame]:
    splits_df = pd.read_csv(TCIR_SPLITS)
    with h5py.File(TCIR_H5, "r") as hf:
        raw_all = hf["matrix"][:, :, :, :2]
    raw = raw_all[splits_df["h5_index"].values]
    norm = normalize_ir_wv(raw, channels=2)
    t_raw = torch.from_numpy(norm).permute(0, 3, 1, 2)
    x_224 = F.interpolate(t_raw, size=(224, 224), mode="bilinear", align_corners=False)
    return x_224, splits_df


def train_one_run(
    arch: str,
    channels: int,
    params: dict[str, Any],
    seed: int,
    x_all: torch.Tensor,
    splits_df: pd.DataFrame,
    epochs: int = 25,
    patience: int = 6,
    trial: optuna.Trial | None = None,
    ckpt_out: Path | None = None,
) -> dict[str, Any]:
    set_seed(seed)
    tr_m = (splits_df["split"] == "train").values
    va_m = (splits_df["split"] == "val").values
    te_m = (splits_df["split"] == "test").values
    y_all = splits_df["Vmax"].values.astype(np.float32)

    x_ch = x_all[:, :channels]
    bs = int(params["batch_size"])
    tr_loader = DataLoader(RAMSatelliteDataset(x_ch[tr_m], y_all[tr_m]), batch_size=bs, shuffle=True, pin_memory=True)
    va_loader = DataLoader(RAMSatelliteDataset(x_ch[va_m], y_all[va_m]), batch_size=64, shuffle=False, pin_memory=True)
    te_loader = DataLoader(RAMSatelliteDataset(x_ch[te_m], y_all[te_m]), batch_size=64, shuffle=False, pin_memory=True)

    model = build_backbone(arch, channels, dropout=float(params["dropout"]), pretrained=True).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=float(params["lr"]), weight_decay=float(params["weight_decay"]))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(DEVICE.type == "cuda"))

    if DEVICE.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    best_val = float("inf")
    best_state = None
    no_imp = 0
    curves = []
    t0 = time.time()

    for ep in range(1, epochs + 1):
        model.train()
        tr_loss = 0.0
        for bx, by in tr_loader:
            bx, by = bx.to(DEVICE, non_blocking=True), by.to(DEVICE, non_blocking=True)
            bx = rotate_batch_gpu(bx, float(params["aug_rot_deg"]))
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                pred = model(bx).squeeze(-1)
                loss = compute_loss(pred, by, str(params["loss_type"]))
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tr_loss += float(loss.item()) * len(bx)
        sched.step()

        model.eval()
        vp = []
        with torch.no_grad():
            for bx, _ in va_loader:
                bx = bx.to(DEVICE, non_blocking=True)
                with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                    vp.append(model(bx).squeeze(-1).cpu().numpy())
        vp_arr = np.concatenate(vp)
        val_mae = float(np.mean(np.abs(vp_arr - y_all[va_m])))
        curves.append({"epoch": ep, "train_loss": round(tr_loss / tr_m.sum(), 4), "val_mae": round(val_mae, 4)})

        if trial is not None:
            trial.report(val_mae, ep)
            if trial.should_prune():
                raise optuna.TrialPruned()

        if val_mae < best_val:
            best_val = val_mae
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            no_imp = 0
        else:
            no_imp += 1
            if no_imp >= patience:
                break

    assert best_state is not None
    model.load_state_dict(best_state)
    if ckpt_out is not None:
        torch.save(best_state, ckpt_out)

    model.eval()
    tp = []
    t_inf0 = time.perf_counter()
    with torch.no_grad():
        for bx, _ in te_loader:
            bx = bx.to(DEVICE, non_blocking=True)
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                tp.append(model(bx).squeeze(-1).cpu().numpy())
    inf_ms = (time.perf_counter() - t_inf0) * 1000.0 / max(1, int(te_m.sum()))
    tp_arr = np.concatenate(tp)
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / 1024**2, 1) if DEVICE.type == "cuda" else 0.0

    metrics = evaluate_predictions(y_all[te_m], tp_arr, splits_df.loc[te_m, "ID"].astype(str).values)
    return {
        "val_mae_kt": round(best_val, 3),
        "test_metrics": metrics,
        "test_preds": tp_arr,
        "curves": curves,
        "epochs_trained": len(curves),
        "train_sec": round(time.time() - t0, 2),
        "inf_ms_per_sample": round(inf_ms, 3),
        "peak_vram_mb": peak_vram_mb,
        "model": model,
    }


def run_a4_temporal(x_all: torch.Tensor, splits_df: pd.DataFrame, a1_test_preds: np.ndarray) -> dict[str, Any]:
    df = splits_df.copy()
    df["dt"] = pd.to_datetime(df["time"].astype(str), format="%Y%m%d%H", errors="coerce", utc=True)
    pos_map = {int(h): i for i, h in enumerate(df["h5_index"].values)}

    # Map single-frame M3-A1 test predictions by h5_index for causal smoothing comparison
    te_df = df[df["split"] == "test"].reset_index(drop=True)
    a1_pred_by_h5 = {int(h): float(p) for h, p in zip(te_df["h5_index"].values, a1_test_preds)}

    seq_pos, seq_y, seq_sp, seq_st, smooth_preds = [], [], [], [], []
    for sid, grp in df.groupby("ID"):
        grp = grp.sort_values("dt").reset_index(drop=True)
        times = grp["dt"].tolist()
        h5s = grp["h5_index"].tolist()
        vmaxs = grp["Vmax"].tolist()
        sp = str(grp["split"].iloc[0])
        for i in range(2, len(grp)):
            span_h = (times[i] - times[i - 2]).total_seconds() / 3600.0
            if 0 < span_h <= 18.0:
                seq_pos.append([pos_map[int(h5s[i - 2])], pos_map[int(h5s[i - 1])], pos_map[int(h5s[i])]])
                seq_y.append(float(vmaxs[i]))
                seq_sp.append(sp)
                seq_st.append(str(sid))
                if sp == "test":
                    p0, p1, p2 = a1_pred_by_h5[int(h5s[i - 2])], a1_pred_by_h5[int(h5s[i - 1])], a1_pred_by_h5[int(h5s[i])]
                    smooth_preds.append(0.2 * p0 + 0.3 * p1 + 0.5 * p2)

    seq_pos_arr = np.array(seq_pos, dtype=np.int64)
    seq_y_arr = np.array(seq_y, dtype=np.float32)
    seq_sp_arr = np.array(seq_sp)
    seq_st_arr = np.array(seq_st)

    class SeqDS(Dataset):
        def __init__(self, m: np.ndarray):
            self.pos = seq_pos_arr[m]
            self.y = torch.tensor(seq_y_arr[m], dtype=torch.float32)
        def __len__(self) -> int:
            return len(self.y)
        def __getitem__(self, idx: int):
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

    tr_m, va_m, te_m = seq_sp_arr == "train", seq_sp_arr == "val", seq_sp_arr == "test"
    tr_l = DataLoader(SeqDS(tr_m), batch_size=16, shuffle=True, pin_memory=True)
    va_l = DataLoader(SeqDS(va_m), batch_size=32, shuffle=False, pin_memory=True)
    te_l = DataLoader(SeqDS(te_m), batch_size=32, shuffle=False, pin_memory=True)

    set_seed(42)
    mod = TemporalResNet18().to(DEVICE)
    opt = torch.optim.AdamW(mod.parameters(), lr=2.5e-4, weight_decay=1e-4)
    scaler = torch.amp.GradScaler("cuda", enabled=(DEVICE.type == "cuda"))
    best_val, best_state = float("inf"), None
    for _ in range(18):
        mod.train()
        for bx, by in tr_l:
            bx, by = bx.to(DEVICE, non_blocking=True), by.to(DEVICE, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                loss = F.smooth_l1_loss(mod(bx), by, beta=5.0)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
        mod.eval()
        vp = []
        with torch.no_grad():
            for bx, _ in va_l:
                with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                    vp.append(mod(bx.to(DEVICE)).cpu().numpy())
        vmae = float(np.mean(np.abs(np.concatenate(vp) - seq_y_arr[va_m])))
        if vmae < best_val:
            best_val = vmae
            best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}

    assert best_state is not None
    mod.load_state_dict(best_state)
    ckpt_p = M3_CKPT_DIR / "m3_a4_temporal_resnet18_gru_seed42.pt"
    torch.save(best_state, ckpt_p)
    mod.eval()
    tp = []
    with torch.no_grad():
        for bx, _ in te_l:
            with torch.amp.autocast("cuda", enabled=(DEVICE.type == "cuda")):
                tp.append(mod(bx.to(DEVICE)).cpu().numpy())
    tp_arr = np.concatenate(tp)
    return {
        "checkpoint": str(ckpt_p.relative_to(REPO)),
        "checkpoint_sha256": sha256_file(ckpt_p),
        "val_mae_kt": round(best_val, 3),
        "temporal_gru_test_metrics": evaluate_predictions(seq_y_arr[te_m], tp_arr, seq_st_arr[te_m]),
        "causal_smoothing_m3_a1_test_metrics": evaluate_predictions(seq_y_arr[te_m], np.array(smooth_preds, dtype=np.float32), seq_st_arr[te_m]),
    }


def run_a5_insat_transfer(base_ckpt: Path, channels: int) -> dict[str, Any]:
    insat_df = pd.read_csv(INSAT_SPLITS)
    with h5py.File(INSAT_H5, "r") as hf:
        # crops channels: 0=TIR1, 1=TIR2, 2=WV, 3=MIR, 4=VIS, 5=SWIR
        raw_all = hf["crops"][:]
    raw = raw_all[insat_df["h5_index"].values][:, :, :, [0, 2]]
    norm = normalize_ir_wv(raw, channels=channels)
    x_in = F.interpolate(torch.from_numpy(norm).permute(0, 3, 1, 2), size=(224, 224), mode="bilinear", align_corners=False)
    y_in = insat_df["usa_wind_kt"].values.astype(np.float32)
    valid_y = np.isfinite(y_in)
    storms = insat_df["storm_id"].astype(str).values
    tr_m = (insat_df["split"] == "train").values & valid_y
    va_m = (insat_df["split"] == "val").values & valid_y
    te_m = (insat_df["split"] == "test").values & valid_y

    # Zero-shot
    zs_mod = build_backbone("resnet18", channels, pretrained=False).to(DEVICE)
    zs_mod.load_state_dict(torch.load(base_ckpt, map_location=DEVICE, weights_only=True))
    zs_mod.eval()
    with torch.no_grad():
        zs_pred = zs_mod(x_in[te_m].to(DEVICE)).squeeze(-1).cpu().numpy()

    modes = {}
    for mode_name, unfreeze_mode, lr, epochs in (
        ("frozen_encoder_head", "fc", 5e-4, 25),
        ("partial_layer4_fc", "layer4_fc", 2e-4, 25),
        ("bounded_full_ft", "all", 5e-5, 20),
    ):
        set_seed(42)
        m = build_backbone("resnet18", channels, pretrained=False).to(DEVICE)
        m.load_state_dict(torch.load(base_ckpt, map_location=DEVICE, weights_only=True))
        for name, p in m.named_parameters():
            if unfreeze_mode == "fc":
                p.requires_grad = name.startswith("fc.")
            elif unfreeze_mode == "layer4_fc":
                p.requires_grad = name.startswith("layer4.") or name.startswith("fc.")
            else:
                p.requires_grad = True
        opt = torch.optim.AdamW(filter(lambda p: p.requires_grad, m.parameters()), lr=lr, weight_decay=1e-4)
        tr_l = DataLoader(RAMSatelliteDataset(x_in[tr_m], y_in[tr_m]), batch_size=16, shuffle=True)
        best_val, best_st = float("inf"), None
        for _ in range(epochs):
            m.train()
            for bx, by in tr_l:
                bx, by = bx.to(DEVICE), by.to(DEVICE)
                opt.zero_grad()
                loss = F.smooth_l1_loss(m(bx).squeeze(-1), by, beta=5.0)
                loss.backward()
                opt.step()
            m.eval()
            with torch.no_grad():
                vp = m(x_in[va_m].to(DEVICE)).squeeze(-1).cpu().numpy()
            vmae = float(np.mean(np.abs(vp - y_in[va_m])))
            if vmae < best_val:
                best_val = vmae
                best_st = {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}
        assert best_st is not None
        m.load_state_dict(best_st)
        ckpt_p = M3_CKPT_DIR / f"m3_a5_insat_{mode_name}_seed42.pt"
        torch.save(best_st, ckpt_p)
        m.eval()
        with torch.no_grad():
            tp = m(x_in[te_m].to(DEVICE)).squeeze(-1).cpu().numpy()
        modes[mode_name] = {
            "checkpoint": str(ckpt_p.relative_to(REPO)),
            "checkpoint_sha256": sha256_file(ckpt_p),
            "val_mae_kt": round(best_val, 3),
            "test_metrics": evaluate_predictions(y_in[te_m], tp, storms[te_m]),
        }

    return {
        "cohort_note": "Previously exposed 3-storm INSAT test cohort (49 crops, 3 storms); identical samples across all modes.",
        "zero_shot_test_metrics": evaluate_predictions(y_in[te_m], zs_pred, storms[te_m]),
        "transfer_modes": modes,
    }


def main() -> None:
    t_all = time.time()
    x_all, splits_df = load_tcir_ram()
    optuna_rows = []
    curve_rows = []
    finalists: dict[str, Any] = {}
    pred_df = pd.DataFrame({
        "storm_id": splits_df.loc[splits_df["split"] == "test", "ID"].astype(str).values,
        "y_true_kt": splits_df.loc[splits_df["split"] == "test", "Vmax"].values,
    })

    configs = [
        ("M3_A1_resnet18_ir1", "resnet18", 1, 8),
        ("M3_A2_efficientnet_b0_ir1", "efficientnet_b0", 1, 8),
        ("M3_A3_resnet18_ir1_wv", "resnet18", 2, 8),
    ]

    a1_s42_preds = None
    a3_s42_ckpt = None

    for exp_name, arch, ch, n_trials in configs:
        def obj(trial: optuna.Trial) -> float:
            p = {
                "lr": trial.suggest_float("lr", 1e-4, 1e-3, log=True),
                "weight_decay": trial.suggest_float("weight_decay", 1e-5, 1e-3, log=True),
                "loss_type": trial.suggest_categorical("loss_type", ["smooth_l1", "severity_weighted_huber", "mae"]),
                "aug_rot_deg": trial.suggest_float("aug_rot_deg", 10.0, 45.0),
                "dropout": trial.suggest_float("dropout", 0.1, 0.35),
                "batch_size": trial.suggest_categorical("batch_size", [32, 48]),
            }
            res = train_one_run(arch, ch, p, seed=42, x_all=x_all, splits_df=splits_df, epochs=15, patience=4, trial=trial)
            optuna_rows.append({"experiment": exp_name, "trial": trial.number, "val_mae": res["val_mae_kt"], "params": json.dumps(p)})
            return res["val_mae_kt"]

        study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42), pruner=optuna.pruners.MedianPruner(n_warmup_steps=5))
        study.optimize(obj, n_trials=n_trials)
        best_p = study.best_params

        seed_runs = []
        seed_preds = []
        for seed in (42, 123, 777):
            ckpt_p = M3_CKPT_DIR / f"{exp_name.lower()}_seed{seed}.pt"
            res = train_one_run(arch, ch, best_p, seed=seed, x_all=x_all, splits_df=splits_df, epochs=25, patience=6, ckpt_out=ckpt_p)
            seed_preds.append(res["test_preds"])
            if exp_name == "M3_A1_resnet18_ir1" and seed == 42:
                a1_s42_preds = res["test_preds"]
            if exp_name == "M3_A3_resnet18_ir1_wv" and seed == 42:
                a3_s42_ckpt = ckpt_p
            for row in res["curves"]:
                curve_rows.append({"experiment": exp_name, "seed": seed, **row})
            seed_runs.append({
                "seed": seed,
                "checkpoint": str(ckpt_p.relative_to(REPO)),
                "checkpoint_sha256": sha256_file(ckpt_p),
                "size_mb": round(ckpt_p.stat().st_size / 1024**2, 2),
                "val_mae_kt": res["val_mae_kt"],
                "test_metrics": res["test_metrics"],
                "epochs_trained": res["epochs_trained"],
                "train_sec": res["train_sec"],
                "inf_ms_per_sample": res["inf_ms_per_sample"],
                "peak_vram_mb": res["peak_vram_mb"],
            })

        ens_preds = np.mean(seed_preds, axis=0)
        pred_df[f"{exp_name}_seed42"] = seed_preds[0]
        pred_df[f"{exp_name}_3seed_ens"] = ens_preds
        finalists[exp_name] = {
            "best_params": best_p,
            "mean_test_mae_kt": round(float(np.mean([r["test_metrics"]["mae_kt"] for r in seed_runs])), 3),
            "std_test_mae_kt": round(float(np.std([r["test_metrics"]["mae_kt"] for r in seed_runs])), 3),
            "ensemble_3seed_metrics": evaluate_predictions(pred_df["y_true_kt"].values, ens_preds, pred_df["storm_id"].values),
            "seed_runs": seed_runs,
        }

    assert a1_s42_preds is not None and a3_s42_ckpt is not None
    a4_res = run_a4_temporal(x_all, splits_df, a1_s42_preds)
    a5_res = run_a5_insat_transfer(a3_s42_ckpt, channels=2)

    pred_df.to_csv(OUT_DIR / "M3_MODEL_A_TEST_PREDICTIONS.csv", index=False)
    pd.DataFrame(optuna_rows).to_csv(OUT_DIR / "M3_A_OPTUNA_TRIALS.csv", index=False)
    pd.DataFrame(curve_rows).to_csv(OUT_DIR / "M3_A_TRAINING_CURVES.csv", index=False)

    report = {
        "generated_utc": "2026-11-29",
        "elapsed_seconds": round(time.time() - t_all, 2),
        "gpu": query_gpu_stats(),
        "tcir_dataset_hash_sha256": sha256_file(TCIR_H5),
        "insat_dataset_hash_sha256": sha256_file(INSAT_H5),
        "finalists": finalists,
        "m3_a4_temporal_vs_smoothing": a4_res,
        "m3_a5_insat_transfer": a5_res,
    }
    (OUT_DIR / "MODEL_A_RESULTS.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"M3 Model A complete in {report['elapsed_seconds']}s.")


if __name__ == "__main__":
    main()
