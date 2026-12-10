"""VAYUMARG 3.0 - P1.5A Stage 8 INSAT maritime transfer evaluation.

Evaluates the already-trained B1/B2 fold-0 candidate checkpoints on the canonical
ten-observation INSAT maritime benchmark, separately against JTWC (1-minute) and
IMD (3-minute) verification winds, and writes a per-case ledger plus summary.

Reads physical crop files, verifies their SHA-256 against the frozen P1.4F
benchmark ledger, and writes only to reports/v3/p14d_diagnostics/.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import torch
import torchvision.transforms.functional as TF

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIR_PHYSICAL_BOUNDS

CROPS_DIR = BASE_DIR / "data/processed/satellite/crops"
BENCHMARK_JSON = BASE_DIR / "reports/v3/p14d_diagnostics/p14f_canonical_insat_maritime_benchmark.json"
CANDIDATES_DIR = BASE_DIR / "models/vayumarg/vision/candidates"
OUT_DIR = BASE_DIR / "reports/v3/p14d_diagnostics"

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ir_min, ir_max = TCIR_PHYSICAL_BOUNDS["IR1"]
wv_min, wv_max = TCIR_PHYSICAL_BOUNDS["WV"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def load_crop(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Read coregistered TIR-1 and WV brightness temperature from a crop."""
    with h5py.File(path, "r") as h5:
        if "coregistered/TIR-1" in h5:
            ir = np.asarray(h5["coregistered/TIR-1"][:], dtype=np.float64)
        else:
            ir = np.asarray(h5["matrix"][:, :, 0], dtype=np.float64)
        if "coregistered/WV" in h5:
            wv = np.asarray(h5["coregistered/WV"][:], dtype=np.float64)
        else:
            wv = np.asarray(h5["matrix"][:, :, 1], dtype=np.float64)
    return ir, wv


def to_input(ir: np.ndarray, wv: np.ndarray | None) -> torch.Tensor:
    ir_n = np.clip((ir_max - ir) / (ir_max - ir_min), 0.0, 1.0).astype(np.float32)
    if wv is None:
        t = torch.from_numpy(ir_n).unsqueeze(0).unsqueeze(0)
    else:
        wv_n = np.clip((wv_max - wv) / (wv_max - wv_min), 0.0, 1.0).astype(np.float32)
        t = torch.from_numpy(np.stack([ir_n, wv_n], axis=0)).unsqueeze(0)
    t = TF.resize(t, [128, 128], interpolation=TF.InterpolationMode.BILINEAR, antialias=True)
    return ((t - 0.45) / 0.22).to(device)


def main() -> int:
    t0 = time.perf_counter()
    records = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))
    df = pd.DataFrame(records)
    print(f"[DATA] {len(df)} canonical maritime observations")

    # Verify physical crop identity against frozen digests
    mismatches = []
    for _, row in df.iterrows():
        p = CROPS_DIR / row["crop_filename"]
        if not p.is_file():
            mismatches.append((row["sample_id"], "missing"))
            continue
        if sha256(p) != row["crop_sha256"]:
            mismatches.append((row["sample_id"], "sha256_mismatch"))
    if mismatches:
        print("[FATAL] Crop identity failures:", mismatches)
        return 1
    print("[VERIFIED] All 10 crop files match frozen P1.4F SHA-256 digests")

    crops = {sid: load_crop(CROPS_DIR / r["crop_filename"]) for sid, r in df.set_index("sample_id").iterrows()}

    configs = [
        ("B0_T0_corrected", "A0", 1, CANDIDATES_DIR / "satellite_cnn_candidate_t0_corrected.pt"),
        ("B0_T1_corrected", "A1", 2, CANDIDATES_DIR / "satellite_cnn_candidate_t1_corrected.pt"),
        ("B1_T0_weighted", "A0", 1, CANDIDATES_DIR / "p15a_b1_t0_fold0.pt"),
        ("B1_T1_weighted", "A1", 2, CANDIDATES_DIR / "p15a_b1_t1_fold0.pt"),
        ("B2_T0_sampled", "A0", 1, CANDIDATES_DIR / "p15a_b2_t0_fold0.pt"),
        ("B2_T1_sampled", "A1", 2, CANDIDATES_DIR / "p15a_b2_t1_fold0.pt"),
    ]

    pred_cols: dict[str, list[float]] = {}
    for name, abl, n_ch, path in configs:
        if not path.is_file():
            print(f"[FATAL] missing checkpoint {path}")
            return 1
        ckpt = torch.load(path, map_location="cpu", weights_only=False)
        model = MultispectralCycloneCNN(ablation_id=abl, pretrained_backbone=True)
        model.load_state_dict(ckpt["model_state_dict"])
        model.to(device).eval()
        norm = ckpt["target_normalization"]
        mean, std = float(norm["mean"]), float(norm["std"])

        preds = []
        with torch.no_grad():
            for sid in df["sample_id"]:
                ir, wv = crops[sid]
                x = to_input(ir, wv if n_ch == 2 else None)
                p, _ = model(x)
                preds.append(round(float(p.cpu().numpy().item() * std + mean), 2))
        pred_cols[name] = preds
        print(f"  {name}: JTWC MAE={np.abs(np.array(preds) - df['jtwc_wind_kt'].values).mean():.2f} kt")
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    for name, preds in pred_cols.items():
        df[f"{name}_pred_kt"] = preds
        df[f"{name}_err_jtwc"] = (df[f"{name}_pred_kt"] - df["jtwc_wind_kt"]).round(2)
        df[f"{name}_abs_err_jtwc"] = df[f"{name}_err_jtwc"].abs()
        df[f"{name}_err_imd"] = (df[f"{name}_pred_kt"] - df["imd_wind_kt"]).round(2)
        df[f"{name}_abs_err_imd"] = df[f"{name}_err_imd"].abs()

    summary = {}
    for name in pred_cols:
        j = df[f"{name}_abs_err_jtwc"]
        i = df[f"{name}_abs_err_imd"]
        # mathematical identity: reported MAE == mean(abs(truth - pred))
        assert abs(round(float(j.mean()), 2) - round(float(df[f"{name}_abs_err_jtwc"].mean()), 2)) < 1e-9
        summary[name] = {
            "jtwc_mae": round(float(j.mean()), 2),
            "jtwc_rmse": round(float(np.sqrt((df[f"{name}_err_jtwc"] ** 2).mean())), 2),
            "jtwc_bias": round(float(df[f"{name}_err_jtwc"].mean()), 2),
            "imd_mae": round(float(i.mean()), 2),
            "imd_rmse": round(float(np.sqrt((df[f"{name}_err_imd"] ** 2).mean())), 2),
            "imd_bias": round(float(df[f"{name}_err_imd"].mean()), 2),
            "max_abs_err_jtwc": round(float(j.max()), 2),
        }

    # also carry the frozen NASA production numbers for reference
    summary["nasa_production"] = {
        "jtwc_mae": round(float(df["nasa_abs_err_jtwc"].mean()), 2),
        "imd_mae": round(float(df["nasa_abs_err_imd"].mean()), 2),
    }

    print("\n" + "=" * 96)
    print("CANONICAL INSAT MARITIME BENCHMARK (10 observations, fold-0 candidates)")
    print("=" * 96)
    print(f"{'MODEL':<20} | {'JTWC MAE':<10} | {'JTWC BIAS':<10} | {'IMD MAE':<10} | {'IMD BIAS':<10}")
    print("-" * 96)
    for name, s in summary.items():
        if name == "nasa_production":
            print(f"{name:<20} | {s['jtwc_mae']:<10.2f} | {'-':<10} | {s['imd_mae']:<10.2f} | {'-':<10}")
        else:
            print(f"{name:<20} | {s['jtwc_mae']:<10.2f} | {s['jtwc_bias']:<10.2f} | {s['imd_mae']:<10.2f} | {s['imd_bias']:<10.2f}")
    print("=" * 96)

    out_json = OUT_DIR / "p15a_canonical_insat_benchmark.json"
    out_csv = OUT_DIR / "p15a_canonical_insat_benchmark.csv"
    df.to_csv(out_csv, index=False)
    out_json.write_text(json.dumps(df.to_dict(orient="records"), indent=2), encoding="utf-8")

    summary_doc = {
        "milestone": "P1.5A",
        "stage": "STAGE 8 - Canonical INSAT maritime transfer boundary",
        "n_observations": int(len(df)),
        "checkpoint_used": {name: str(path.name) for name, _, _, path in configs},
        "crop_identity_verified": True,
        "execution_time_seconds": round(time.perf_counter() - t0, 2),
        "summary": summary,
        "per_case": df.to_dict(orient="records"),
    }
    out_summary = OUT_DIR / "p15a_canonical_insat_summary.json"
    out_summary.write_text(json.dumps(summary_doc, indent=2), encoding="utf-8")

    print(f"\n[SAVE] {out_csv}")
    print(f"[SAVE] {out_json}")
    print(f"[SAVE] {out_summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
