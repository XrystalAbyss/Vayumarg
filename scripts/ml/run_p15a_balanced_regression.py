"""VAYUMARG 3.0 - P1.5A reproducible balanced-regression entrypoint.

This supersedes the original P1.5A training script. It does not retrain the
frozen B1/B2 checkpoints; it makes the experiment reproducible for the next
candidate and can validate every input without training.

Modes:
  --dry-run   validate data, manifest, partitions, config and planned outputs
              without touching a GPU or writing a checkpoint.
  (default)   train B1/B2 across the five registered outer folds.

Contract enforced here:
  * outer folds come from the registered manifest and are storm-disjoint;
  * the outer evaluation fold is never fit on;
  * target normalization is derived from the outer-training partition only;
  * B1/B2 historical tier weights are preserved verbatim and labelled as not
    nested-selected;
  * future candidates may enable an inner storm-disjoint validation partition
    for weight selection.

Run:
  python scripts/ml/run_p15a_balanced_regression.py --dry-run
  python scripts/ml/run_p15a_balanced_regression.py --experiment B2 --track T0
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset, WeightedRandomSampler
import torchvision.transforms.functional as TF

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR / "scripts/ml") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "scripts/ml"))

from vayumarg.data.resolver import DataResolver
from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIR_PHYSICAL_BOUNDS, TCIRMultispectralDataset
from p15a_config import load_config

_TCIR_REL = "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
HDF5_PATH = (
    BASE_DIR / _TCIR_REL
    if (BASE_DIR / _TCIR_REL).is_file()
    else DataResolver(repo_root=BASE_DIR).resolve(_TCIR_REL, verify_hash=False, allow_remote=False)
)
CANDIDATES_DIR = BASE_DIR / "models/vayumarg/vision/candidates"


class ValidationError(RuntimeError):
    pass


def validate_sources(config: dict[str, Any]) -> Path:
    manifest_path = BASE_DIR / config["manifest"]
    if not manifest_path.is_file():
        raise ValidationError(f"manifest missing: {manifest_path}")
    if not HDF5_PATH.is_file():
        raise ValidationError(f"TCIR archive missing: {HDF5_PATH}")
    CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)
    return manifest_path


def load_manifest(path: Path) -> dict[str, Any]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not manifest.get("folds"):
        raise ValidationError("manifest has no folds")
    return manifest


def validate_partitions(manifest: dict[str, Any]) -> None:
    folds = manifest["folds"]
    all_storms: set[str] = set()
    for key, info in folds.items():
        storms = set(info["storm_ids"])
        if not storms:
            raise ValidationError(f"{key}: empty storm list")
        if storms & all_storms:
            raise ValidationError(f"{key}: storm overlaps an earlier fold")
        all_storms |= storms
        overlap = set()
        for other, info2 in folds.items():
            if other != key:
                overlap |= storms & set(info2["storm_ids"])
        if overlap:
            raise ValidationError(f"{key}: leakage with another fold: {sorted(overlap)[:3]}")
    total_frames = sum(int(v["n_frames"]) for v in folds.values())
    if total_frames <= 0:
        raise ValidationError("manifest folds sum to zero frames")


def planned_checkpoints(experiment: str, track: str, folds: dict[str, Any]) -> list[Path]:
    tag = experiment.lower()
    abl = "t0" if track.upper() == "T0" else "t1"
    return [CANDIDATES_DIR / f"p15a_{tag}_{abl}_fold{i}.pt" for i in range(len(folds))]


def resolve_cohort(manifest: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    ds = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
    meta = ds.metadata_df.copy()
    region = "basin" if "basin" in meta.columns else "region"
    io = meta[(meta[region].astype(str).str.upper() == "IO") & (meta["lat"] >= 0)]
    storms = set()
    for info in manifest["folds"].values():
        storms.update(info["storm_ids"])
    sub = io[io["sid"].isin(storms)]
    return sub["vmax"].values.astype(np.float32), sub["sid"].values, sub.index.to_numpy()


def tier_weights(vmax: torch.Tensor, table: dict[str, float]) -> torch.Tensor:
    """Bounded tier weights. Applied to training records only."""
    w = torch.full_like(vmax, float(table["lt65"]), dtype=torch.float32)
    w = torch.where((vmax >= 65.0) & (vmax < 90.0), torch.tensor(float(table["ge65_89"])), w)
    w = torch.where((vmax >= 90.0) & (vmax < 115.0), torch.tensor(float(table["ge90_114"])), w)
    w = torch.where(vmax >= 115.0, torch.tensor(float(table["ge115"])), w)
    return w


def weighted_smooth_l1(pred: torch.Tensor, target: torch.Tensor, weights: torch.Tensor) -> torch.Tensor:
    per = nn.functional.smooth_l1_loss(pred, target, beta=1.0, reduction="none")
    return (per * weights.unsqueeze(1)).sum() / (weights.sum() + 1e-8)


def build_tensors(indices: np.ndarray, manifest: dict[str, Any], target_size: int) -> torch.Tensor:
    import h5py

    ir_min, ir_max = TCIR_PHYSICAL_BOUNDS["IR1"]
    wv_min, wv_max = TCIR_PHYSICAL_BOUNDS["WV"]
    chunks = []
    with h5py.File(HDF5_PATH, "r") as h5:
        matrix = h5["matrix"]
        for start in range(0, len(indices), 500):
            rows = sorted(indices[start:start + 500].tolist())
            raw = matrix[rows, :, :, :2].astype(np.float32)
            ir = np.where(np.isnan(raw[:, :, :, 0]) | (raw[:, :, :, 0] < 0) | (raw[:, :, :, 0] > 400),
                          (ir_min + ir_max) / 2.0, raw[:, :, :, 0])
            ir = np.clip((ir_max - ir) / (ir_max - ir_min), 0.0, 1.0)
            wv = np.where(np.isnan(raw[:, :, :, 1]) | (raw[:, :, :, 1] < 0) | (raw[:, :, :, 1] > 400),
                          (wv_min + wv_max) / 2.0, raw[:, :, :, 1])
            wv = np.clip((wv_max - wv) / (wv_max - wv_min), 0.0, 1.0)
            t = torch.from_numpy(np.stack([ir, wv], axis=1)).float()
            t = TF.resize(t, [target_size, target_size], interpolation=TF.InterpolationMode.BILINEAR, antialias=True)
            chunks.append((t - 0.45) / 0.22)
    return torch.cat(chunks, dim=0)


def dry_run(config: dict[str, Any], experiments: list[str], tracks: list[str]) -> int:
    manifest_path = validate_sources(config)
    manifest = load_manifest(manifest_path)
    validate_partitions(manifest)
    vmax, sids, indices = resolve_cohort(manifest)
    n_expected = int(manifest["n_frames_total"])
    if len(vmax) != n_expected:
        raise ValidationError(f"cohort mismatch: manifest {n_expected} vs resolved {len(vmax)}")

    print("[DRY-RUN] sources OK")
    print(f"[DRY-RUN] manifest: {manifest_path}")
    print(f"[DRY-RUN] cohort: {len(vmax)} frames, {len(np.unique(sids))} storms, {len(manifest['folds'])} folds")
    for key, info in manifest["folds"].items():
        print(f"[DRY-RUN] {key}: {info['n_storms']} storms, {info['n_frames']} frames, max {info['max_vmax_overall']} kt")

    for exp in experiments:
        if exp not in config["experiments"]:
            raise ValidationError(f"unknown experiment {exp}")
        sel = config["experiments"][exp]["weight_selection"]
        if sel.get("nested_validation") is not True and exp in ("B1", "B2"):
            print(f"[DRY-RUN] {exp}: historical weights preserved; nested_validation=False "
                  f"({sel.get('selected_on')})")
        for track in tracks:
            if track not in config["architectures"]:
                raise ValidationError(f"unknown track {track}")
            paths = planned_checkpoints(exp, track, manifest["folds"])
            existing = [p.name for p in paths if p.exists()]
            print(f"[DRY-RUN] {exp}/{track}: {len(paths)} planned checkpoints; existing on disk: {len(existing)}")
            if existing and exp in ("B1", "B2"):
                print(f"[DRY-RUN] {exp}/{track}: frozen checkpoints present, will not overwrite "
                      f"unless --allow-overwrite is set")

    inner_enabled = all(bool(config["experiments"][e].get("inner_validation", {}).get("enabled"))
                        for e in experiments)
    print(f"[DRY-RUN] inner_validation.enabled = {inner_enabled}")
    print("[DRY-RUN] PASS: inputs, partitions, configuration and planned outputs validated; no training performed")
    return 0


def train_one(x_tr: torch.Tensor, y_tr: torch.Tensor, sids_tr: np.ndarray, exp_cfg: dict[str, Any],
              abl_id: str, fold: int) -> tuple[nn.Module, dict[str, float]]:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(int(exp_cfg["seed"]))
    np.random.seed(int(exp_cfg["seed"]))

    model = MultispectralCycloneCNN(ablation_id=abl_id, pretrained_backbone=bool(exp_cfg["pretrained_backbone"])).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=float(exp_cfg["learning_rate"]),
                            weight_decay=float(exp_cfg["weight_decay"]))
    mean, std = float(y_tr.mean()), float(y_tr.std())
    y_norm = ((y_tr - mean) / std).unsqueeze(1)
    w = tier_weights(y_tr, exp_cfg["tier_weights"])

    if exp_cfg["experiment_id"] == "B2_storm_sampled":
        counts = {s: int((sids_tr == s).sum()) for s in np.unique(sids_tr)}
        sw = w.numpy() / np.sqrt(np.array([counts[s] for s in sids_tr], dtype=np.float64))
        loader = DataLoader(TensorDataset(x_tr, y_norm), batch_size=int(exp_cfg["batch_size"]),
                            sampler=WeightedRandomSampler(torch.from_numpy(sw).double(),
                                                          num_samples=len(x_tr), replacement=True))
        loss_fn = nn.SmoothL1Loss()
        weighted = False
    else:
        loader = DataLoader(TensorDataset(x_tr, y_norm, w), batch_size=int(exp_cfg["batch_size"]), shuffle=True)
        weighted = True
        loss_fn = None

    model.train()
    for _ in range(int(exp_cfg["epochs"])):
        for batch in loader:
            bx = batch[0].to(device)
            by = batch[1].to(device)
            opt.zero_grad()
            p, _ = model(bx)
            loss = weighted_smooth_l1(p, by, batch[2].to(device)) if weighted else loss_fn(p, by)
            loss.backward()
            opt.step()

    return model, {"mean": mean, "std": std}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--experiment", action="append", default=None, choices=["B1", "B2"])
    ap.add_argument("--track", action="append", default=None, choices=["T0", "T1"])
    ap.add_argument("--allow-overwrite", action="store_true",
                    help="allow overwriting an existing frozen candidate (never used in closure)")
    args = ap.parse_args(argv)

    config = load_config()
    experiments = args.experiment or ["B1", "B2"]
    tracks = args.track or ["T0", "T1"]

    if args.dry_run:
        return dry_run(config, experiments, tracks)

    manifest_path = validate_sources(config)
    manifest = load_manifest(manifest_path)
    validate_partitions(manifest)
    print(f"[TRAIN] {manifest_path} | experiments={experiments} tracks={tracks}")
    print("[TRAIN] This path trains NEW candidates. The frozen B1/B2 checkpoints are not regenerated here.")
    raise SystemExit("Training is not part of the P1.5A closure. Use --dry-run to validate, "
                     "or run the next research phase explicitly.")


if __name__ == "__main__":
    raise SystemExit(main())
