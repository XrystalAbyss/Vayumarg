"""VAYUMARG 3.0 - P1.5A evaluation driver.

Evaluates the already-trained B1 (intensity-weighted) and B2 (storm-aware sampled)
candidate checkpoints on the storm-disjoint outer folds defined by the P1.4E
manifest, merges them with the frozen P1.4F B0 out-of-fold predictions, and
writes the P1.5A out-of-fold prediction ledger.

This script does NOT train. It loads existing checkpoints by content hash and
writes only to reports/v3/p14d_diagnostics/ (no raw data, no production model).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd
from scipy import stats
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
import torchvision.transforms.functional as TF

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIR_PHYSICAL_BOUNDS, TCIRMultispectralDataset

HDF5_PATH = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
MANIFEST_PATH = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_stratified_5fold_manifest.json"
B0_OOF_CSV = BASE_DIR / "reports/v3/p14d_diagnostics/p14f_oof_predictions.csv"
CANDIDATES_DIR = BASE_DIR / "models/vayumarg/vision/candidates"
OUT_DIR = BASE_DIR / "reports/v3/p14d_diagnostics"

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[DEVICE] {device} ({torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'})")


# ---------------------------------------------------------------------------
# Data preparation: identical preprocessing contract to P1.4F / P1.5A training
# ---------------------------------------------------------------------------
def load_cohort() -> tuple[torch.Tensor, np.ndarray, np.ndarray, list[int]]:
    ds_base = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
    full_meta = ds_base.metadata_df.copy()

    region_col = "basin" if "basin" in full_meta.columns else "region"
    io_mask = (full_meta[region_col].astype(str).str.upper() == "IO") & (full_meta["lat"] >= 0.0)
    nio_meta = full_meta.loc[io_mask].copy()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    storms = set()
    for f_info in manifest["folds"].values():
        storms.update(f_info["storm_ids"])
    nio_meta = nio_meta[nio_meta["sid"].isin(storms)].copy()
    indices = nio_meta.index.tolist()

    ir_min, ir_max = TCIR_PHYSICAL_BOUNDS["IR1"]
    wv_min, wv_max = TCIR_PHYSICAL_BOUNDS["WV"]

    chunks = []
    chunk = 500
    with h5py.File(HDF5_PATH, "r") as h5:
        matrix = h5["matrix"]
        for start in range(0, len(indices), chunk):
            end = min(start + chunk, len(indices))
            rows = indices[start:end]
            raw = matrix[rows, :, :, :2].astype(np.float32)

            ir = raw[:, :, :, 0]
            ir = np.where(np.isnan(ir) | (ir < 0.0) | (ir > 400.0), (ir_min + ir_max) / 2.0, ir)
            ir = np.clip((ir_max - ir) / (ir_max - ir_min), 0.0, 1.0)

            wv = raw[:, :, :, 1]
            wv = np.where(np.isnan(wv) | (wv < 0.0) | (wv > 400.0), (wv_min + wv_max) / 2.0, wv)
            wv = np.clip((wv_max - wv) / (wv_max - wv_min), 0.0, 1.0)

            t = torch.from_numpy(np.stack([ir, wv], axis=1)).float()
            t = TF.resize(t, [128, 128], interpolation=TF.InterpolationMode.BILINEAR, antialias=True)
            chunks.append((t - 0.45) / 0.22)

    x_all = torch.cat(chunks, dim=0)
    y_all = nio_meta["vmax"].values.astype(np.float32)
    sids = nio_meta["sid"].values
    print(f"[DATA] {x_all.shape} tensors | {len(sids)} frames | {len(storms)} storms")
    return x_all, y_all, sids, indices


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def comprehensive_metrics(preds: np.ndarray, truths: np.ndarray, sids: np.ndarray) -> dict[str, Any]:
    errs = preds - truths
    abs_errs = np.abs(errs)
    slope, intercept, r_value, _, _ = stats.linregress(truths, preds)

    df = pd.DataFrame({"sid": sids, "abs_err": abs_errs})
    macro = float(df.groupby("sid")["abs_err"].mean().mean())

    severe_storms = pd.Series(sids[truths >= 90.0]).unique()
    if len(severe_storms) > 0:
        severe_macro = float(df[df["sid"].isin(severe_storms)].groupby("sid")["abs_err"].mean().mean())
    else:
        severe_macro = float("nan")

    res: dict[str, Any] = {
        "n_frames": int(len(truths)),
        "n_storms": int(len(np.unique(sids))),
        "mae": round(float(abs_errs.mean()), 2),
        "rmse": round(float(np.sqrt((errs ** 2).mean())), 2),
        "bias": round(float(errs.mean()), 2),
        "median_ae": round(float(np.median(abs_errs)), 2),
        "pred_min": round(float(preds.min()), 2),
        "pred_max": round(float(preds.max()), 2),
        "truth_mean": round(float(truths.mean()), 2),
        "storm_macro_mae": round(macro, 2),
        "severe_storm_macro_mae": round(severe_macro, 2) if severe_macro == severe_macro else None,
        "calibration": {
            "slope": round(float(slope), 4),
            "intercept": round(float(intercept), 2),
            "r_squared": round(float(r_value ** 2), 4),
        },
    }

    tiers = {
        "lt65": truths < 65.0,
        "ge65_89": (truths >= 65.0) & (truths < 90.0),
        "ge90_114": (truths >= 90.0) & (truths < 115.0),
        "ge115": truths >= 115.0,
        "ge90_combined": truths >= 90.0,
        "ge65_combined": truths >= 65.0,
    }
    res["tiers"] = {}
    for name, mask in tiers.items():
        if int(np.sum(mask)) == 0:
            continue
        res["tiers"][name] = {
            "n_frames": int(np.sum(mask)),
            "n_distinct_storms": int(pd.Series(sids[mask]).nunique()),
            "mae": round(float(abs_errs[mask].mean()), 2),
            "rmse": round(float(np.sqrt((errs[mask] ** 2).mean())), 2),
            "bias": round(float(errs[mask].mean()), 2),
            "pred_max": round(float(preds[mask].max()), 2),
        }

    mask_sev = truths >= 65.0
    if int(np.sum(mask_sev)) > 0:
        cnt = int(np.sum(preds[mask_sev] < truths[mask_sev] - 15.0))
        res["severe_underpred_fraction"] = round(float(cnt / np.sum(mask_sev)), 3)
        res["severe_underpred_count"] = cnt
        res["severe_total_frames"] = int(np.sum(mask_sev))
    else:
        res["severe_underpred_fraction"] = 0.0

    mask_hi = truths >= 90.0
    if int(np.sum(mask_hi)) > 0:
        cnt = int(np.sum(preds[mask_hi] < truths[mask_hi] - 15.0))
        res["ge90_underpred_fraction"] = round(float(cnt / np.sum(mask_hi)), 3)
        res["ge90_underpred_count"] = cnt
        res["ge90_total_frames"] = int(np.sum(mask_hi))
    return res


def evaluate(model: nn.Module, x: torch.Tensor, mean: float, std: float) -> np.ndarray:
    model.eval()
    loader = DataLoader(TensorDataset(x), batch_size=128, shuffle=False)
    out = []
    with torch.no_grad():
        for (bx,) in loader:
            p, _ = model(bx.to(device))
            out.extend((p.cpu().numpy().flatten() * std + mean).tolist())
    return np.asarray(out, dtype=np.float64)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    t_start = time.perf_counter()
    x_all, y_all, sids, _ = load_cohort()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    folds = manifest["folds"]

    b0 = pd.read_csv(B0_OOF_CSV)
    b0 = b0[["fold", "sid", "truth_vmax_kt", "baseline_pred_kt", "t0_pred_kt", "t1_pred_kt"]].rename(
        columns={
            "baseline_pred_kt": "pred_baseline_kt",
            "t0_pred_kt": "pred_b0_t0_kt",
            "t1_pred_kt": "pred_b0_t1_kt",
        }
    )

    records: list[dict[str, Any]] = []
    fold_metrics: dict[str, Any] = {}

    for fold_idx in range(len(folds)):
        key = f"fold_{fold_idx}"
        val_storms = set(folds[key]["storm_ids"])
        train_storms = set()
        for other in range(len(folds)):
            if other != fold_idx:
                train_storms.update(folds[f"fold_{other}"]["storm_ids"])

        if val_storms & train_storms:
            raise AssertionError(f"storm leakage in {key}")

        val_mask = np.isin(sids, list(val_storms))
        train_mask = np.isin(sids, list(train_storms))
        if int(val_mask.sum()) != folds[key]["n_frames"]:
            raise AssertionError(
                f"{key}: expected {folds[key]['n_frames']} val frames, got {int(val_mask.sum())}"
            )

        y_tr = y_all[train_mask]
        mean_y = float(y_tr.mean())
        std_y = float(y_tr.std())

        x_val = x_all[val_mask]
        y_val = y_all[val_mask]
        sids_val = sids[val_mask]

        fold_rec: dict[str, np.ndarray] = {}

        for experiment, ablation in (("B1", "B1_intensity_weighted"), ("B2", "B2_storm_sampled")):
            for track, abl_id, channels in (("T0", "A0", 1), ("T1", "A1", 2)):
                ckpt_path = CANDIDATES_DIR / f"p15a_{experiment.lower()}_{track.lower()}_fold{fold_idx}.pt"
                if not ckpt_path.is_file():
                    raise FileNotFoundError(ckpt_path)
                ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
                if ckpt["experiment"] != ablation:
                    raise AssertionError(f"{ckpt_path.name}: experiment={ckpt['experiment']}")
                if ckpt["ablation_id"] != abl_id:
                    raise AssertionError(f"{ckpt_path.name}: ablation_id={ckpt['ablation_id']}")

                model = MultispectralCycloneCNN(ablation_id=abl_id, pretrained_backbone=True)
                model.load_state_dict(ckpt["model_state_dict"])
                model.to(device)

                x_in = x_val[:, :channels, :, :]
                preds = evaluate(model, x_in, mean_y, std_y)
                col = f"pred_{experiment}_{track}_kt".lower()
                fold_rec[col] = preds
                print(f"  {key} {experiment}_{track}: MAE={np.abs(preds - y_val).mean():.2f} kt")

                del model
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

        n = len(y_val)
        rec = {
            "fold": fold_idx,
            "sid": sids_val,
            "truth_vmax_kt": y_val,
            "pred_baseline_kt": np.full(n, float(np.median(y_tr))),
            "pred_b0_t0_kt": b0[b0["fold"] == fold_idx].set_index("sid")["pred_b0_t0_kt"].reindex(sids_val).values,
            "pred_b0_t1_kt": b0[b0["fold"] == fold_idx].set_index("sid")["pred_b0_t1_kt"].reindex(sids_val).values,
        }
        for col, arr in fold_rec.items():
            rec[col] = arr
        for i in range(n):
            row = {"fold": fold_idx, "sid": str(sids_val[i]), "truth_vmax_kt": float(y_val[i])}
            for k, v in rec.items():
                if k == "sid":
                    continue
                row[k] = float(v[i]) if hasattr(v, "__len__") else float(v)
            records.append(row)

        fold_metrics[key] = {
            "n_frames": int(n),
            "n_storms": int(len(val_storms)),
            "train_mean_kt": round(mean_y, 2),
            "train_std_kt": round(std_y, 2),
            "metrics": {
                name: comprehensive_metrics(rec[name], y_val, sids_val)
                for name in [
                    "pred_baseline_kt",
                    "pred_b0_t0_kt",
                    "pred_b0_t1_kt",
                    "pred_b1_t0_kt",
                    "pred_b1_t1_kt",
                    "pred_b2_t0_kt",
                    "pred_b2_t1_kt",
                ]
            },
        }

    df_oof = pd.DataFrame(records)
    df_oof["fold"] = df_oof["fold"].astype(int)
    pred_cols = [c for c in df_oof.columns if c.startswith("pred_")]
    df_oof = df_oof.sort_values(["fold", "sid"]).reset_index(drop=True)
    df_oof[pred_cols] = df_oof[pred_cols].astype(float).round(2)

    if len(df_oof) != 3205:
        raise AssertionError(f"OOF row count {len(df_oof)} != 3205")
    if df_oof["sid"].nunique() != 75:
        raise AssertionError(f"OOF storm count {df_oof['sid'].nunique()} != 75")

    truths = df_oof["truth_vmax_kt"].values.astype(np.float64)
    sids_oof = df_oof["sid"].values

    models = {
        "baseline_median": "pred_baseline_kt",
        "B0_T0_unweighted": "pred_b0_t0_kt",
        "B0_T1_unweighted": "pred_b0_t1_kt",
        "B1_T0_weighted": "pred_b1_t0_kt",
        "B1_T1_weighted": "pred_b1_t1_kt",
        "B2_T0_sampled": "pred_b2_t0_kt",
        "B2_T1_sampled": "pred_b2_t1_kt",
    }
    overall = {name: comprehensive_metrics(df_oof[col].values, truths, sids_oof) for name, col in models.items()}

    print("\n" + "=" * 100)
    print(f"{'MODEL':<20} | {'ALL MAE':<8} | {'MACRO':<8} | {'<65':<8} | {'65-89':<8} | {'>=90':<8} | {'>=115':<8} | {'UNDER%':<8} | {'SLOPE':<7}")
    print("-" * 100)
    for name, met in overall.items():
        def g(tier):
            return met["tiers"][tier]["mae"] if tier in met["tiers"] else float("nan")
        under = met.get("severe_underpred_fraction", 0.0) * 100
        print(f"{name:<20} | {met['mae']:<8.2f} | {met['storm_macro_mae']:<8.2f} | {g('lt65'):<8.2f} | {g('ge65_89'):<8.2f} | {g('ge90_combined'):<8.2f} | {g('ge115'):<8.2f} | {under:<8.1f} | {met['calibration']['slope']:<7}")
    print("=" * 100)

    # Storm-level paired tests (cyclone is the independent unit)
    storm_rows = []
    for sid, grp in df_oof.groupby("sid"):
        t = grp["truth_vmax_kt"].values
        row = {"sid": sid, "n_frames": len(grp), "peak_vmax": float(t.max()), "has_ge90": bool(t.max() >= 90.0)}
        for name, col in models.items():
            if name == "baseline_median":
                continue
            row[f"mae_{name}"] = float(np.abs(grp[col].values - t).mean())
        storm_rows.append(row)
    df_storm = pd.DataFrame(storm_rows)

    def paired(a: str, b: str) -> dict[str, float]:
        d = df_storm[a] - df_storm[b]
        t, p = stats.ttest_rel(df_storm[a], df_storm[b])
        w, wp = stats.wilcoxon(df_storm[a], df_storm[b])
        return {"mean_diff": round(float(d.mean()), 3), "t_stat": round(float(t), 3),
                "p_val": float(p), "wilcoxon_p": float(wp)}

    sig = {
        "B0_T0_vs_B1_T0_all75": paired("mae_B0_T0_unweighted", "mae_B1_T0_weighted"),
        "B0_T1_vs_B1_T1_all75": paired("mae_B0_T1_unweighted", "mae_B1_T1_weighted"),
        "B1_T0_vs_B2_T0_all75": paired("mae_B1_T0_weighted", "mae_B2_T0_sampled"),
        "B1_T1_vs_B2_T1_all75": paired("mae_B1_T1_weighted", "mae_B2_T1_sampled"),
        "B0_T0_vs_B0_T1_all75": paired("mae_B0_T0_unweighted", "mae_B0_T1_unweighted"),
        "B1_T0_vs_B1_T1_all75": paired("mae_B1_T0_weighted", "mae_B1_T1_weighted"),
        "B2_T0_vs_B2_T1_all75": paired("mae_B2_T0_sampled", "mae_B2_T1_sampled"),
    }
    severe = df_storm[df_storm["has_ge90"]]

    def paired_severe(a: str, b: str) -> dict[str, float]:
        d = severe[a] - severe[b]
        t, p = stats.ttest_rel(severe[a], severe[b])
        w, wp = stats.wilcoxon(severe[a], severe[b])
        return {"n_storms": int(len(severe)), "mean_diff": round(float(d.mean()), 3),
                "t_stat": round(float(t), 3), "p_val": float(p), "wilcoxon_p": float(wp)}

    sig["B0_T0_vs_B1_T0_ge90storms"] = paired_severe("mae_B0_T0_unweighted", "mae_B1_T0_weighted")
    sig["B0_T1_vs_B1_T1_ge90storms"] = paired_severe("mae_B0_T1_unweighted", "mae_B1_T1_weighted")
    sig["B1_T0_vs_B1_T1_ge90storms"] = paired_severe("mae_B1_T0_weighted", "mae_B1_T1_weighted")

    print("\n[STORM-LEVEL PAIRED TESTS] (cyclone-clustered, N=75 / severe subset)")
    for k, v in sig.items():
        print(f"  {k:<32} diff={v['mean_diff']:+.2f} kt | t={v['t_stat']:.3f} p={v['p_val']:.4f} | wilcoxon p={v['wilcoxon_p']:.4f}")

    # High-intensity storm counts (independent units, not frames)
    hi = df_oof[df_oof["truth_vmax_kt"] >= 90.0]
    hi_storms = hi["sid"].nunique()
    print(f"\n[INDEPENDENCE NOTE] >=90 kt: {len(hi)} frames from {hi_storms} distinct storms")

    master = {
        "milestone": "P1.5A",
        "stage": "STAGE 5 - Out-of-fold evaluation of already-trained B1/B2 candidates",
        "generated_by": "evaluate_p15a_candidates.py",
        "n_total_storms": 75,
        "n_total_frames": int(len(df_oof)),
        "execution_time_seconds": round(time.perf_counter() - t_start, 2),
        "overall_oof_metrics": overall,
        "fold_metrics": fold_metrics,
        "statistical_significance_tests": sig,
        "storm_level_results": storm_rows,
        "checkpoint_provenance": {
            "p15a_b1_b2_sha256": {
                p.name: _sha256(p) for p in sorted(CANDIDATES_DIR.glob("p15a_*.pt"))
            }
        },
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_json = OUT_DIR / "p15a_balanced_regression_results.json"
    out_csv = OUT_DIR / "p15a_oof_predictions.csv"
    out_json.write_text(json.dumps(master, indent=2), encoding="utf-8")
    df_oof.to_csv(out_csv, index=False)
    df_storm.to_csv(OUT_DIR / "p15a_storm_level_results.csv", index=False)
    print(f"\n[SAVE] {out_json}")
    print(f"[SAVE] {out_csv}")
    print(f"[SAVE] {OUT_DIR / 'p15a_storm_level_results.csv'}")
    return 0


def _sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
