"""VAYUMARG 3.0 - P1.5A Stage 7 external-basin diagnostics.

Evaluates the frozen B0 corrected candidates and the P1.5A fold-0 B1/B2 candidates
on the CPAC and SH TCIR cohorts as out-of-domain diagnostics.

No external record is trained on, and no external record is used for tuning.
Results are kept separated by basin. Writes only to reports/v3/p14d_diagnostics/.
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
from torch.utils.data import DataLoader, TensorDataset
import torchvision.transforms.functional as TF

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIR_PHYSICAL_BOUNDS, TCIRMultispectralDataset

HDF5_PATH = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
CANDIDATES_DIR = BASE_DIR / "models/vayumarg/vision/candidates"
OUT_DIR = BASE_DIR / "reports/v3/p14d_diagnostics"

SH_SAMPLE_CAP = 2000
SEED = 42

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ir_min, ir_max = TCIR_PHYSICAL_BOUNDS["IR1"]
wv_min, wv_max = TCIR_PHYSICAL_BOUNDS["WV"]


def extract(indices: list[int], ds: TCIRMultispectralDataset) -> torch.Tensor:
    chunks = []
    with h5py.File(HDF5_PATH, "r") as h5:
        matrix = h5["matrix"]
        for start in range(0, len(indices), 500):
            rows = indices[start:start + 500]
            raw = matrix[rows, :, :, :2].astype(np.float32)
            ir = np.where(np.isnan(raw[:, :, :, 0]) | (raw[:, :, :, 0] < 0) | (raw[:, :, :, 0] > 400),
                          (ir_min + ir_max) / 2.0, raw[:, :, :, 0])
            ir = np.clip((ir_max - ir) / (ir_max - ir_min), 0.0, 1.0)
            wv = np.where(np.isnan(raw[:, :, :, 1]) | (raw[:, :, :, 1] < 0) | (raw[:, :, :, 1] > 400),
                          (wv_min + wv_max) / 2.0, raw[:, :, :, 1])
            wv = np.clip((wv_max - wv) / (wv_max - wv_min), 0.0, 1.0)
            t = torch.from_numpy(np.stack([ir, wv], axis=1)).float()
            t = TF.resize(t, [128, 128], interpolation=TF.InterpolationMode.BILINEAR, antialias=True)
            chunks.append((t - 0.45) / 0.22)
    return torch.cat(chunks, dim=0)


def evaluate(model, x: torch.Tensor, mean: float, std: float) -> np.ndarray:
    model.eval()
    out = []
    with torch.no_grad():
        for (bx,) in DataLoader(TensorDataset(x), batch_size=128, shuffle=False):
            p, _ = model(bx.to(device))
            out.extend((p.cpu().numpy().flatten() * std + mean).tolist())
    return np.asarray(out, dtype=np.float64)


def metrics(preds, truths, sids) -> dict:
    errs = preds - truths
    abs_e = np.abs(errs)
    df = pd.DataFrame({"sid": sids, "abs_err": abs_e})
    tiers = {"lt65": truths < 65, "ge65_89": (truths >= 65) & (truths < 90),
             "ge90_114": (truths >= 90) & (truths < 115), "ge115": truths >= 115,
             "ge90_combined": truths >= 90}
    out = {
        "n_frames": int(len(truths)),
        "n_storms": int(len(np.unique(sids))),
        "mae": round(float(abs_e.mean()), 2),
        "rmse": round(float(np.sqrt((errs ** 2).mean())), 2),
        "bias": round(float(errs.mean()), 2),
        "median_ae": round(float(np.median(abs_e)), 2),
        "storm_macro_mae": round(float(df.groupby("sid")["abs_err"].mean().mean()), 2),
        "tiers": {k: {"n_frames": int(v.sum()), "n_distinct_storms": int(pd.Series(sids[v]).nunique()),
                      "mae": round(float(abs_e[v].mean()), 2), "bias": round(float(errs[v].mean()), 2)}
                  for k, v in tiers.items() if int(v.sum()) > 0},
    }
    sev = truths >= 65
    if int(sev.sum()) > 0:
        out["severe_underpred_fraction"] = round(float(np.sum(preds[sev] < truths[sev] - 15) / sev.sum()), 3)
    return out


def main() -> int:
    t0 = time.perf_counter()
    ds = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
    meta = ds.metadata_df.copy()
    region = "basin" if "basin" in meta.columns else "region"
    meta["_basin"] = meta[region].astype(str).str.upper()

    configs = [
        ("B0_T0_corrected", "A0", 1, CANDIDATES_DIR / "satellite_cnn_candidate_t0_corrected.pt"),
        ("B0_T1_corrected", "A1", 2, CANDIDATES_DIR / "satellite_cnn_candidate_t1_corrected.pt"),
        ("B1_T0_weighted", "A0", 1, CANDIDATES_DIR / "p15a_b1_t0_fold0.pt"),
        ("B1_T1_weighted", "A1", 2, CANDIDATES_DIR / "p15a_b1_t1_fold0.pt"),
        ("B2_T0_sampled", "A0", 1, CANDIDATES_DIR / "p15a_b2_t0_fold0.pt"),
        ("B2_T1_sampled", "A1", 2, CANDIDATES_DIR / "p15a_b2_t1_fold0.pt"),
    ]

    results: dict[str, dict] = {}
    for basin in ["CPAC", "SH"]:
        sub = meta[meta["_basin"] == basin].copy()
        indices = sub.index.tolist()
        if basin == "SH" and len(indices) > SH_SAMPLE_CAP:
            rng = np.random.default_rng(SEED)
            indices = sorted(rng.choice(indices, size=SH_SAMPLE_CAP, replace=False).tolist())
            sub = sub.loc[indices]
        print(f"\n[{basin}] {len(indices)} frames | {sub['sid'].nunique()} storms")

        x = extract(indices, ds)
        truths = sub["vmax"].values.astype(np.float64)
        sids = sub["sid"].values

        basin_res = {
            "n_frames_evaluated": int(len(indices)),
            "n_storms": int(sub["sid"].nunique()),
            "truth_mean": round(float(truths.mean()), 2),
            "truth_max": round(float(truths.max()), 2),
            "models": {},
        }
        for name, abl, n_ch, path in configs:
            if not path.is_file():
                print(f"  [FATAL] missing {path}")
                return 1
            ckpt = torch.load(path, map_location="cpu", weights_only=False)
            model = MultispectralCycloneCNN(ablation_id=abl, pretrained_backbone=True)
            model.load_state_dict(ckpt["model_state_dict"])
            model.to(device)
            norm = ckpt["target_normalization"]
            preds = evaluate(model, x[:, :n_ch, :, :], float(norm["mean"]), float(norm["std"]))
            basin_res["models"][name] = metrics(preds, truths, sids)
            print(f"  {name}: MAE={basin_res['models'][name]['mae']:.2f} kt")
            del model
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        results[basin] = basin_res

    print("\n" + "=" * 100)
    print("EXTERNAL BASIN DIAGNOSTICS (out-of-domain; not used for training or tuning)")
    print("=" * 100)
    for basin, br in results.items():
        print(f"\n{basin} (N={br['n_frames_evaluated']} frames, {br['n_storms']} storms, truth mean {br['truth_mean']} kt, max {br['truth_max']} kt)")
        print(f"  {'MODEL':<20} {'MAE':>8} {'MACRO':>8} {'BIAS':>8} {'>=90 MAE':>10} {'>=90 STORMS':>12}")
        for name, m in br["models"].items():
            g90 = m["tiers"].get("ge90_combined", {})
            print(f"  {name:<20} {m['mae']:>8.2f} {m['storm_macro_mae']:>8.2f} {m['bias']:>8.2f} "
                  f"{g90.get('mae', float('nan')):>10.2f} {g90.get('n_distinct_storms', 0):>12}")

    doc = {
        "milestone": "P1.5A",
        "stage": "STAGE 7 - External basin generalization diagnostics",
        "policy": "External cohorts are diagnostics only. No external record trained on; no hyperparameter tuned on them.",
        "sh_sample_cap": SH_SAMPLE_CAP,
        "sh_sample_seed": SEED,
        "execution_time_seconds": round(time.perf_counter() - t0, 2),
        "basins": results,
    }
    out = OUT_DIR / "p15a_external_basin_diagnostics.json"
    out.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    print(f"\n[SAVE] {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
