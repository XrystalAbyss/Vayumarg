"""Gate 0 & Gate 1: M4B Scientific Data Integrity, Pilot Reconciliation, Overlap Audit, and 3-Fold Dev Splits."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/M4B"
OUT_DIR.mkdir(parents=True, exist_ok=True)

D0_H5 = REPO / "data/processed/satellite/insat_l1c_crops_d0.h5"
D0_CSV = REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv"
M4A_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5"
M4A_CSV = REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv"
MOD_B_CSV = REPO / "data/processed/datasets_d0/dataset_b_imd_sequences.csv"
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    d0_df = pd.read_csv(D0_CSV)
    m4a_df = pd.read_csv(M4A_CSV)
    modb_df = pd.read_csv(MOD_B_CSV)
    ib = pd.read_csv(IBTRACS_CSV, low_memory=False).iloc[1:].copy()
    ib_sids = set(ib["SID"].astype(str).str.strip().unique())

    # 1. Inventory & Pilot Reconciliation
    d0_finite = np.isfinite(d0_df["usa_wind_kt"].values)
    m4a_finite = np.isfinite(m4a_df["usa_wind_kt"].values)

    pilot_rec = {
        "generated_utc": "2026-11-29",
        "reported_pilot_counts": {"train": 144, "val": 36},
        "d0_breakdown": {
            "total_crops": int(len(d0_df)),
            "train_total": int((d0_df["split"] == "train").sum()),
            "train_finite_usa_wind": int(((d0_df["split"] == "train") & d0_finite).sum()),
            "val_total": int((d0_df["split"] == "val").sum()),
            "val_finite_usa_wind": int(((d0_df["split"] == "val") & d0_finite).sum()),
            "test_total_excluded": int((d0_df["split"] == "test").sum()),
            "train_storms": sorted(d0_df.loc[d0_df["split"] == "train", "storm_id"].astype(str).unique().tolist()),
            "val_storms": sorted(d0_df.loc[d0_df["split"] == "val", "storm_id"].astype(str).unique().tolist()),
            "test_storms_excluded": sorted(d0_df.loc[d0_df["split"] == "test", "storm_id"].astype(str).unique().tolist()),
        },
        "m4a_breakdown": {
            "total_crops": int(len(m4a_df)),
            "train_total": int((m4a_df["split"] == "train").sum()),
            "train_finite_usa_wind": int(((m4a_df["split"] == "train") & m4a_finite).sum()),
            "val_total": int((m4a_df["split"] == "val").sum()),
            "val_finite_usa_wind": int(((m4a_df["split"] == "val") & m4a_finite).sum()),
            "test_total_excluded": int((m4a_df["split"] == "test").sum()),
            "train_storms": sorted(m4a_df.loc[m4a_df["split"] == "train", "storm_id"].astype(str).unique().tolist()),
            "val_storms": sorted(m4a_df.loc[m4a_df["split"] == "val", "storm_id"].astype(str).unique().tolist()),
            "test_storms_excluded": sorted(m4a_df.loc[m4a_df["split"] == "test", "storm_id"].astype(str).unique().tolist()),
        },
        "reconciliation_math": {
            "pilot_train_144": f"D0 train finite ({int(((d0_df['split']=='train') & d0_finite).sum())}) + M4A train finite ({int(((m4a_df['split']=='train') & m4a_finite).sum())})",
            "pilot_val_36": f"D0 val finite ({int(((d0_df['split']=='val') & d0_finite).sum())}) + M4A val finite ({int(((m4a_df['split']=='val') & m4a_finite).sum())})",
        },
    }
    (OUT_DIR / "PILOT_SPLIT_RECONCILIATION.json").write_text(json.dumps(pilot_rec, indent=2), encoding="utf-8")

    # 2. Overlap check with Model B and IBTrACS
    modb_sids = set(modb_df["storm_id"].astype(str).str.strip().unique())
    m4a_test_sids = sorted(m4a_df.loc[m4a_df["split"] == "test", "storm_id"].astype(str).unique().tolist())
    m4a_test_in_modb = {
        sid: {
            "in_model_b_sequences": sid in modb_sids,
            "model_b_splits": sorted(modb_df.loc[modb_df["storm_id"] == sid, "split"].unique().tolist()) if sid in modb_sids else [],
            "model_b_rows": int((modb_df["storm_id"] == sid).sum()),
        }
        for sid in m4a_test_sids
    }

    # Check HDF5 physical integrity (Kelvin bounds)
    with h5py.File(D0_H5, "r") as hf:
        d0_arr = hf["crops"][:]
    with h5py.File(M4A_H5, "r") as hf:
        m4a_arr = hf["crops"][:]

    raw_insat_root = REPO / "data/raw/satellite/insat"
    prev_granules = sum(len(list((raw_insat_root / d).glob("3RIMG_*.h5"))) for d in ("p15b", "p15d_a", "p15e_1"))
    new_granules = len(list((raw_insat_root / "m4a_new_storms").glob("3RIMG_*.h5")))

    integrity = {
        "generated_utc": "2026-11-29",
        "combined_inventory": {
            "previous_granules_on_disk": prev_granules,
            "new_m4a_granules_on_disk": new_granules,
            "previous_usable_crops": int(len(d0_df)),
            "new_usable_crops": int(len(m4a_df)),
            "previous_storms": int(d0_df["storm_id"].nunique()),
            "new_storms": int(m4a_df["storm_id"].nunique()),
            "storm_overlap_d0_vs_m4a": sorted(list(set(d0_df["storm_id"].astype(str)) & set(m4a_df["storm_id"].astype(str)))),
            "all_new_sids_in_ibtracs": all(s in ib_sids for s in m4a_df["storm_id"].astype(str).unique()),
        },
        "physical_units_check": {
            "d0_tir1_min_max_k": [round(float(np.nanmin(d0_arr[:, :, :, 0])), 2), round(float(np.nanmax(d0_arr[:, :, :, 0])), 2)],
            "m4a_tir1_min_max_k": [round(float(np.nanmin(m4a_arr[:, :, :, 0])), 2), round(float(np.nanmax(m4a_arr[:, :, :, 0])), 2)],
            "m4a_wv_min_max_k": [round(float(np.nanmin(m4a_arr[:, :, :, 2])), 2), round(float(np.nanmax(m4a_arr[:, :, :, 2])), 2)],
        },
        "m4a_holdout_model_b_overlap": m4a_test_in_modb,
        "scope_claim": (
            "Any M4A holdout storm appearing in Model B track/wind sequences MUST be scoped strictly as an "
            "UNSEEN_SATELLITE_MODULE_A_HOLDOUT, never as an untouched end-to-end system holdout."
            if any(v["in_model_b_sequences"] for v in m4a_test_in_modb.values())
            else "M4A holdout storms are disjoint from both Module A and Module B."
        ),
    }
    (OUT_DIR / "M4B_DATASET_INTEGRITY.json").write_text(json.dumps(integrity, indent=2), encoding="utf-8")

    # 3. Gate 1: Freeze 3-fold storm-grouped development splits (ONLY legitimate dev storms: D0 train+val & M4A train+val)
    d0_dev = d0_df[d0_df["split"].isin(["train", "val"]) & d0_finite].copy()
    d0_dev["source_corpus"] = "D0"
    m4a_dev = m4a_df[m4a_df["split"].isin(["train", "val"]) & m4a_finite].copy()
    m4a_dev["source_corpus"] = "M4A"

    dev_records = []
    for src_name, sub_df in (("D0", d0_dev), ("M4A", m4a_dev)):
        for _, r in sub_df.iterrows():
            dev_records.append({
                "source_corpus": src_name,
                "h5_index": int(r["h5_index"]),
                "storm_id": str(r["storm_id"]),
                "storm_name": str(r["storm_name"]),
                "acquisition_time_utc": str(r["acquisition_time_utc"]),
                "usa_wind_kt": float(r["usa_wind_kt"]),
                "newdelhi_wind_kt": None if pd.isna(r["newdelhi_wind_kt"]) else float(r["newdelhi_wind_kt"]),
            })
    dev_df = pd.DataFrame(dev_records)

    # Stratify 19 legitimate dev storms into 3 folds by peak usa_wind_kt
    storm_peaks = (
        dev_df.groupby(["storm_id", "storm_name", "source_corpus"])["usa_wind_kt"]
        .agg(["count", "max"])
        .reset_index()
        .sort_values(["max", "storm_id"])
        .reset_index(drop=True)
    )
    storm_peaks["dev_fold"] = [i % 3 for i in range(len(storm_peaks))]
    sid_to_fold = dict(zip(storm_peaks["storm_id"], storm_peaks["dev_fold"]))
    dev_df["dev_fold"] = dev_df["storm_id"].map(sid_to_fold)
    dev_df.to_csv(REPO / "data/processed/datasets_m4a/m4b_dev_3fold_assignments.csv", index=False)

    dev_splits = {
        "generated_utc": "2026-11-29",
        "d0_h5_sha256": sha256_file(D0_H5),
        "m4a_h5_sha256": sha256_file(M4A_H5),
        "total_legitimate_dev_storms": int(len(storm_peaks)),
        "total_legitimate_dev_samples": int(len(dev_df)),
        "excluded_d0_test_storms": sorted(d0_df.loc[d0_df["split"] == "test", "storm_id"].astype(str).unique().tolist()),
        "excluded_m4a_protected_holdout_storms": m4a_test_sids,
        "label_convention": "USA_WIND (JTWC 1-min sustained wind, kt)",
        "primary_validation_metric": "storm_equal_mae_kt (3-fold storm-grouped OOF)",
        "secondary_metrics": ["sample_mae_kt", "rmse_kt", "bias_kt", "high_intensity_ge_64kt_mae_kt"],
        "folds": {
            f"fold_{f}": {
                "n_storms": int((storm_peaks["dev_fold"] == f).sum()),
                "n_samples": int((dev_df["dev_fold"] == f).sum()),
                "storms": storm_peaks.loc[storm_peaks["dev_fold"] == f, ["storm_id", "storm_name", "source_corpus", "count", "max"]].to_dict(orient="records"),
            }
            for f in (0, 1, 2)
        },
    }
    (OUT_DIR / "DEVELOPMENT_SPLITS.json").write_text(json.dumps(dev_splits, indent=2), encoding="utf-8")
    print("Gate 0 & Gate 1 complete:", json.dumps({
        "dev_storms": dev_splits["total_legitimate_dev_storms"],
        "dev_samples": dev_splits["total_legitimate_dev_samples"],
        "pilot_reconciliation": pilot_rec["reconciliation_math"],
        "m4a_holdout_in_model_b": m4a_test_in_modb,
    }, indent=2))


if __name__ == "__main__":
    main()
