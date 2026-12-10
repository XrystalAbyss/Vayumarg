"""Phase 2: Metric Arithmetic and Ledger Reconciliation for INSAT Cases.

Analyzes sample-level predictions, per-storm MAEs, micro vs macro averages,
and reconciles 20.62 vs 23.97 kt differences.
"""

import json
import hashlib
import sys
from pathlib import Path
import h5py
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
OUT_DIR = BASE_DIR / "reports" / "v3" / "p14d_diagnostics"
OUT_DIR.mkdir(parents=True, exist_ok=True)

RESULTS_FILE = BASE_DIR / "reports" / "v3" / "p14c_authentic_experiment_results.json"


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    return h.hexdigest()


def main():
    with open(RESULTS_FILE) as f:
        data = json.load(f)

    insat = data["insat_eval"]
    from scripts.ml.train_multispectral_experiment import get_authentic_insat_samples
    samples = {s["sample_id"]: s for s in get_authentic_insat_samples()}

    ledger = []

    print("=======================================================")
    print("PHASE 2: RECONCILING INSAT METRICS")
    print("=======================================================")

    for model_name, mdata in insat.items():
        reported_mae = mdata["insat_mae_kt"]
        cases = mdata["cases"]
        ckpt_sha = mdata.get("checkpoint_sha256", "UNKNOWN")

        errors = []
        by_storm = {}

        for c in cases:
            sid = c["sample_id"]
            s_meta = samples.get(sid, {})
            crop_path = Path(s_meta.get("crop_path", ""))
            crop_sha = compute_sha256(crop_path) if crop_path.is_file() else "MISSING"

            truth = float(c["truth_wind_kt"])
            pred = float(c["pred_wind_kt"])
            err = pred - truth
            abs_err = abs(err)

            errors.append(abs_err)
            by_storm.setdefault(c["cyclone"], []).append(abs_err)

            ledger.append({
                "model_name": model_name,
                "checkpoint_sha256": ckpt_sha,
                "sample_id": sid,
                "cyclone_name": c["cyclone"],
                "canonical_sid": s_meta.get("canonical_sid", "UNKNOWN"),
                "observation_time_utc": s_meta.get("observation_time_utc", "UNKNOWN"),
                "crop_path": str(crop_path.relative_to(BASE_DIR)) if crop_path.is_file() else str(crop_path),
                "crop_sha256": crop_sha,
                "ground_truth_wind_kt": truth,
                "wind_standard": "1-minute sustained wind (JTWC / IMD operational equivalent best-track)",
                "predicted_wind_kt": pred,
                "error_kt": round(err, 4),
                "absolute_error_kt": round(abs_err, 4),
            })

        sample_mae = float(np.mean(errors))
        sample_rmse = float(np.sqrt(np.mean(np.array(errors) ** 2)))
        sample_bias = float(np.mean([c["pred_wind_kt"] - c["truth_wind_kt"] for c in cases]))

        storm_maes = {s: float(np.mean(errs)) for s, errs in by_storm.items()}
        storm_macro_mae = float(np.mean(list(storm_maes.values())))

        # Weighted calculation from storm MAEs:
        # BIPARJOY (4), AMPHAN (4), REMAL (1), FANI (1)
        weighted_sum = sum(len(errs) * np.mean(errs) for errs in by_storm.values())
        recomputed_micro = weighted_sum / len(errors)

        print(f"\n--- Model: {model_name} ---")
        print(f"  Reported MAE in JSON:       {reported_mae:.4f} kt")
        print(f"  Recomputed Micro MAE (n=10): {sample_mae:.4f} kt")
        print(f"  Weighted from Storms:        {recomputed_micro:.4f} kt")
        print(f"  Storm-Macro MAE (4 storms):  {storm_macro_mae:.4f} kt")
        print(f"  Sample RMSE:                 {sample_rmse:.4f} kt")
        print(f"  Sample Bias:                 {sample_bias:.4f} kt")
        print("  Per-storm MAE breakdown:")
        for s, s_mae in storm_maes.items():
            print(f"    {s} (n={len(by_storm[s])}): {s_mae:.2f} kt")

    df_ledger = pd.DataFrame(ledger)
    csv_out = OUT_DIR / "p14d_canonical_insat_prediction_ledger.csv"
    df_ledger.to_csv(csv_out, index=False)
    json_out = OUT_DIR / "p14d_canonical_insat_prediction_ledger.json"
    with open(json_out, "w") as f:
        json.dump(ledger, f, indent=2)

    print(f"\n[SAVED] Canonical INSAT ledger written to:\n  {csv_out}\n  {json_out}")


if __name__ == "__main__":
    main()
