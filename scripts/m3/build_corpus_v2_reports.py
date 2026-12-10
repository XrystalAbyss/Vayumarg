"""Generate Part B & C Satellite Acquisition and Corpus V2 reports from verified on-disk data."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/M3"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    free_gib = round(shutil.disk_usage("C:/").free / 1024**3, 2)
    insat_dir = REPO / "data/raw/satellite/insat"
    valid_h5 = [p for p in insat_dir.rglob("3RIMG_*.h5") if p.is_file()]
    part_files = [p for p in insat_dir.rglob("3RIMG_*.h5.part") if p.is_file()]
    raw_bytes = sum(p.stat().st_size for p in valid_h5)

    acq_ledger = {
        "generated_utc": "2026-11-29",
        "free_disk_gib": free_gib,
        "safety_reserve_gib": 40.0,
        "usable_budget_gib": round(max(0.0, free_gib - 40.0), 2),
        "verified_l1c_granules_on_disk": len(valid_h5),
        "verified_l1c_raw_gib": round(raw_bytes / 1024**3, 3),
        "by_cohort": {
            "p15b": len(list((insat_dir / "p15b").glob("3RIMG_*.h5"))),
            "p15d_a": len(list((insat_dir / "p15d_a").glob("3RIMG_*.h5"))),
            "p15e_1": len(list((insat_dir / "p15e_1").glob("3RIMG_*.h5"))),
        },
        "m3_new_download_attempts": {
            "cohort": "p15e_1",
            "new_completed_granules": 0,
            "new_completed_bytes": 0,
            "failed_partial_streams": len(part_files),
            "partial_files_quarantined": [
                {"name": p.name, "bytes": p.stat().st_size} for p in sorted(part_files)
            ],
            "reason": "MOSDAC server dropped mid-stream HTTP transfers at 8-14 MiB; .part files strictly excluded from training.",
        },
    }
    (OUT_DIR / "ACQUISITION_LEDGER.json").write_text(json.dumps(acq_ledger, indent=2), encoding="utf-8")

    tcir_df = pd.read_csv(REPO / "data/processed/datasets_d0/dataset_a_tcir_splits.csv")
    insat_df = pd.read_csv(REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv")

    cov = {
        "generated_utc": "2026-11-29",
        "new_storms_added_in_m3": 0,
        "tcir_io": {
            "usable_frames": int(len(tcir_df)),
            "unique_storms": int(tcir_df["ID"].nunique()),
            "splits": {sp: int((tcir_df["split"] == sp).sum()) for sp in ("train", "val", "test")},
            "high_intensity_ge_64kt": int((tcir_df["Vmax"] >= 64.0).sum()),
        },
        "insat_l1c_crops": {
            "usable_crops": int(len(insat_df)),
            "unique_storms": int(insat_df["storm_id"].nunique()),
            "splits": {sp: int((insat_df["split"] == sp).sum()) for sp in ("train", "val", "test")},
            "storms_per_split": {sp: sorted(insat_df.loc[insat_df["split"] == sp, "storm_id"].astype(str).unique().tolist()) for sp in ("train", "val", "test")},
            "high_intensity_jtwc_ge_64kt": int((insat_df["usa_wind_kt"] >= 64.0).sum()),
        },
        "cross_dataset_overlap_guard": "Canonical storm-disjoint splits enforced in dataset_a_tcir_splits.csv and dataset_a_insat_splits.csv.",
    }
    (OUT_DIR / "ADDED_STORM_COVERAGE.json").write_text(json.dumps(cov, indent=2), encoding="utf-8")

    tcir_h5 = REPO / "data/processed/satellite/tcir_io_clean.h5"
    insat_h5 = REPO / "data/processed/satellite/insat_l1c_crops_d0.h5"
    corpus = {
        "generated_utc": "2026-11-29",
        "tcir_corpus": {
            "path": str(tcir_h5.relative_to(REPO)),
            "size_mib": round(tcir_h5.stat().st_size / 1024**2, 2),
            "sha256": sha256_file(tcir_h5),
            "frames": int(len(tcir_df)),
            "storms": int(tcir_df["ID"].nunique()),
            "label_source": "TCIR IBTrACS/JTWC 1-min sustained wind",
            "channels": ["IR1 (~10.8um)", "WV (~6.7um, native lower resolution)"],
        },
        "insat_corpus": {
            "path": str(insat_h5.relative_to(REPO)),
            "size_mib": round(insat_h5.stat().st_size / 1024**2, 2),
            "sha256": sha256_file(insat_h5),
            "frames": int(len(insat_df)),
            "storms": int(insat_df["storm_id"].nunique()),
            "raw_l1c_gib": acq_ledger["verified_l1c_raw_gib"],
            "processing_level": "MOSDAC 3RIMG_L1C_SGP Mercator calibrated Kelvin (TIR1 4km, WV native ~8km resampled to 4km grid)",
            "label_sources_separated": ["NEWDELHI_WIND (IMD 3-min)", "USA_WIND (JTWC 1-min)"],
            "wv_resolution_note": "INSAT WV is native ~8 km; resampling onto 4 km grid does not create 4 km physical information.",
        },
    }
    (OUT_DIR / "SATELLITE_CORPUS_V2.json").write_text(json.dumps(corpus, indent=2), encoding="utf-8")
    print("Corpus V2 reports written successfully.")


if __name__ == "__main__":
    main()
