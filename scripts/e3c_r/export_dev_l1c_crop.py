"""Export one genuine M4A DEVELOPMENT (train) L1C_SGP crop for live ExpC verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
M4A_CSV = REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv"
M4A_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5"
OUT_CROP = REPO / "data/processed/satellite/crops/ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    df = pd.read_csv(M4A_CSV)
    row = df[(df["storm_name"] == "ASANI") & (df["h5_index"] == 18)].iloc[0]
    assert row["split"] == "train", f"Expected train split, got {row['split']}"
    src_raw = REPO / str(row["source_file"])
    assert src_raw.is_file(), f"Raw L1C_SGP granule missing: {src_raw}"
    src_sha = sha256_file(src_raw)

    with h5py.File(M4A_H5, "r") as hf:
        crop = hf["crops"][int(row["h5_index"])]  # (201, 201, 4) -> TIR1, TIR2, WV, MIR

    tir1 = crop[:, :, 0].astype(np.float32)
    tir2 = crop[:, :, 1].astype(np.float32)
    wv = crop[:, :, 2].astype(np.float32)
    mir = crop[:, :, 3].astype(np.float32)

    OUT_CROP.parent.mkdir(parents=True, exist_ok=True)
    with h5py.File(OUT_CROP, "w") as out:
        out.attrs["storm_id"] = str(row["storm_id"])
        out.attrs["storm_name"] = str(row["storm_name"])
        out.attrs["split"] = str(row["split"])
        out.attrs["product_level"] = "L1C_SGP"
        out.attrs["projection"] = "Mercator"
        out.attrs["granule_filename"] = src_raw.name
        out.attrs["source_granule_sha256"] = src_sha
        out.attrs["Acquisition_Start_Time"] = str(row["scan_start_time_utc"])
        out.attrs["Acquisition_End_Time"] = str(row["scan_end_time_utc"])
        out.attrs["center_target_lat"] = float(row["center_lat"])
        out.attrs["center_target_lon"] = float(row["center_lon"])
        out.attrs["extent_km"] = 804.0
        out.attrs["target_resolution_km"] = 4.0
        out.attrs["channels"] = ["TIR-1", "TIR-2", "WV", "MIR"]

        for name, arr, res_km in [
            ("TIR-1", tir1, 4.0),
            ("TIR-2", tir2, 4.0),
            ("WV", wv, 8.0),
            ("MIR", mir, 4.0),
        ]:
            ds = out.create_dataset(f"coregistered/{name}", data=arr)
            ds.attrs["units"] = "K"
            ds.attrs["native_resolution_km"] = res_km
            ds.attrs["effective_resolution_km"] = 4.0 if res_km == 4.0 else 8.0
            out.create_dataset(f"native/{name}/brightness_temperature_k", data=arr)

        valid_mask = np.isfinite(tir1) & np.isfinite(wv)
        out.create_dataset("masks/combined_valid_mask", data=valid_mask)

    print(json.dumps({
        "exported_crop": str(OUT_CROP.relative_to(REPO)),
        "storm_id": str(row["storm_id"]),
        "storm_name": str(row["storm_name"]),
        "split": str(row["split"]),
        "source_granule": src_raw.name,
        "source_granule_sha256": src_sha,
        "scan_start_time_utc": str(row["scan_start_time_utc"]),
        "scan_end_time_utc": str(row["scan_end_time_utc"]),
        "usa_wind_kt": float(row["usa_wind_kt"]),
    }, indent=2))


if __name__ == "__main__":
    main()
