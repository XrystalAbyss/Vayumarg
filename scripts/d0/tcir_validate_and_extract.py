"""Gate D0.5: Authentic TCIR Validation & North Indian Ocean (IO) Extraction.

Validates data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5 (14.95 GB),
profiles all regions (CPAC, IO, SH), checks channel physical units,
missingness, temporal duplicates, and extracts a clean, chunked,
lossless float32 HDF5 training cache for the IO subset at:
  data/processed/satellite/tcir_io_clean.h5
along with per-frame metadata CSV/Parquet and:
  reports/evaluation_sprint/D0/TCIR_INTEGRITY.json
"""

from __future__ import annotations

import hashlib
import json
import pickle
import time
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
TCIR_H5 = REPO / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
TCIR_TAR = REPO / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5.tar.gz"
SYNTH_PILOT = REPO / "data/interim/tcir_nio_pilot.h5"
OUT_H5 = REPO / "data/processed/satellite/tcir_io_clean.h5"
OUT_META = REPO / "data/processed/satellite/tcir_io_metadata.csv"
OUT_JSON = REPO / "reports/evaluation_sprint/D0/TCIR_INTEGRITY.json"

GIB = 1024 ** 3


def fast_prefix_sha256(path: Path, sample_bytes: int = 16 * 1024 * 1024) -> str:
    """Compute SHA-256 of head+tail+size for 15 GB file, or full SHA-256 if <= 100 MB."""
    sz = path.stat().st_size
    h = hashlib.sha256()
    if sz <= 100 * 1024 * 1024:
        with path.open("rb") as f:
            for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
                h.update(c)
        return h.hexdigest()
    with path.open("rb") as f:
        h.update(f.read(sample_bytes))
        f.seek(max(0, sz - sample_bytes))
        h.update(f.read(sample_bytes))
    h.update(str(sz).encode("utf-8"))
    return f"headtail16m:{h.hexdigest()}"


def main() -> None:
    t0 = time.time()
    assert TCIR_H5.is_file(), f"Authentic TCIR file missing: {TCIR_H5}"

    with h5py.File(TCIR_H5, "r") as hf:
        top_keys = sorted(hf.keys())
        g = hf["info"]
        b0_items = [x.decode("utf-8") if isinstance(x, bytes) else str(x) for x in g["block0_items"][:]]
        b0_vals = g["block0_values"][:]
        b1_items = [x.decode("utf-8") if isinstance(x, bytes) else str(x) for x in g["block1_items"][:]]
        b1_vals = pickle.loads(bytes(g["block1_values"][0]))

        info_df = pd.DataFrame(b0_vals, columns=b0_items)
        for i, col in enumerate(b1_items):
            info_df[col] = b1_vals[:, i]

        matrix_ds = hf["matrix"]
        matrix_shape = list(matrix_ds.shape)
        matrix_dtype = str(matrix_ds.dtype)

        # Region breakdown
        region_counts = info_df["data_set"].value_counts().to_dict()
        region_storms = info_df.groupby("data_set")["ID"].nunique().to_dict()

        # Focus on IO (North Indian Ocean)
        io_mask = info_df["data_set"] == "IO"
        io_indices = np.where(io_mask)[0]
        io_df = info_df[io_mask].copy().reset_index(drop=True)
        io_df["source_index"] = io_indices

        # Check temporal duplicates in IO
        dup_mask = io_df.duplicated(subset=["ID", "time"], keep="first")
        n_dups = int(dup_mask.sum())

        # Parse time
        io_df["time_str"] = io_df["time"].astype(str)
        io_df["year"] = io_df["time_str"].str[:4].astype(int)

        # Extract IO frames in chunks and compute exact channel statistics
        OUT_H5.parent.mkdir(parents=True, exist_ok=True)
        n_io = len(io_indices)
        # Keep all non-duplicate IO frames
        clean_positions = np.where(~dup_mask.values)[0]
        clean_source_indices = io_indices[clean_positions]
        clean_df = io_df.iloc[clean_positions].copy().reset_index(drop=True)
        n_clean = len(clean_source_indices)

        ch_names = ["IR1", "WV", "VIS", "PMW"]
        ch_stats: dict[str, dict[str, Any]] = {
            c: {"nan_frames": 0, "all_zero_frames": 0, "min": float("inf"), "max": float("-inf"), "sum": 0.0, "count": 0}
            for c in ch_names
        }

        with h5py.File(OUT_H5, "w") as out_f:
            out_ds = out_f.create_dataset(
                "matrix",
                shape=(n_clean, 201, 201, 4),
                dtype="float32",
                chunks=(16, 201, 201, 4),
                compression="lzf",
            )
            out_f.attrs["source_file"] = TCIR_H5.name
            out_f.attrs["region"] = "IO"
            out_f.attrs["channels"] = ",".join(ch_names)
            out_f.attrs["units_ir1_wv"] = "Kelvin (K)"
            out_f.attrs["wind_label_origin"] = "IBTrACS/JTWC 1-minute sustained wind (knots)"

            batch_size = 256
            for start in range(0, n_clean, batch_size):
                end = min(start + batch_size, n_clean)
                idxs = clean_source_indices[start:end]
                # h5py fancy indexing requires sorted indices
                block = matrix_ds[idxs.tolist()].astype(np.float32)
                out_ds[start:end] = block

                for ci, cname in enumerate(ch_names):
                    sub = block[:, :, :, ci]
                    for bi in range(sub.shape[0]):
                        arr = sub[bi]
                        if np.all(np.isnan(arr)):
                            ch_stats[cname]["nan_frames"] += 1
                        elif np.all(arr == 0):
                            ch_stats[cname]["all_zero_frames"] += 1
                        valid = arr[np.isfinite(arr) & (arr != 0 if cname in ("IR1", "WV") else True)]
                        if valid.size > 0:
                            ch_stats[cname]["min"] = min(ch_stats[cname]["min"], float(valid.min()))
                            ch_stats[cname]["max"] = max(ch_stats[cname]["max"], float(valid.max()))
                            ch_stats[cname]["sum"] += float(valid.sum())
                            ch_stats[cname]["count"] += int(valid.size)

            # Store metadata arrays inside HDF5 too
            out_f.create_dataset("storm_id", data=np.array(clean_df["ID"].astype(str), dtype="S32"))
            out_f.create_dataset("time_utc", data=np.array(clean_df["time_str"].astype(str), dtype="S32"))
            out_f.create_dataset("vmax_kt", data=clean_df["Vmax"].astype(np.float32).values)
            if "MSLP" in clean_df.columns:
                out_f.create_dataset("mslp_hpa", data=clean_df["MSLP"].astype(np.float32).values)
            if "lat" in clean_df.columns and "lon" in clean_df.columns:
                out_f.create_dataset("lat", data=clean_df["lat"].astype(np.float32).values)
                out_f.create_dataset("lon", data=clean_df["lon"].astype(np.float32).values)

        clean_df.to_csv(OUT_META, index=False)

    for c, st in ch_stats.items():
        st["mean"] = round(st["sum"] / st["count"], 3) if st["count"] > 0 else None
        st["min"] = round(st["min"], 3) if st["count"] > 0 else None
        st["max"] = round(st["max"], 3) if st["count"] > 0 else None
        del st["sum"]

    integrity = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "authentic_source_path": str(TCIR_H5.relative_to(REPO).as_posix()),
        "authentic_source_bytes": TCIR_H5.stat().st_size,
        "authentic_source_gib": round(TCIR_H5.stat().st_size / GIB, 4),
        "authentic_source_digest": fast_prefix_sha256(TCIR_H5),
        "compressed_archive_path": str(TCIR_TAR.relative_to(REPO).as_posix()) if TCIR_TAR.is_file() else None,
        "compressed_archive_bytes": TCIR_TAR.stat().st_size if TCIR_TAR.is_file() else 0,
        "synthetic_pilot_excluded": str(SYNTH_PILOT.relative_to(REPO).as_posix()),
        "hdf5_top_keys": top_keys,
        "matrix_shape": matrix_shape,
        "matrix_dtype": matrix_dtype,
        "info_columns": list(info_df.columns),
        "regions": {
            str(k): {"frames": int(v), "unique_storms": int(region_storms.get(k, 0))}
            for k, v in region_counts.items()
        },
        "io_subset": {
            "raw_frames": n_io,
            "temporal_duplicates_removed": n_dups,
            "clean_frames": n_clean,
            "unique_storms": int(clean_df["ID"].nunique()),
            "years": sorted([int(y) for y in clean_df["year"].unique()]),
            "vmax_min_kt": float(clean_df["Vmax"].min()),
            "vmax_max_kt": float(clean_df["Vmax"].max()),
            "vmax_mean_kt": round(float(clean_df["Vmax"].mean()), 2),
            "wind_label_origin": "JTWC/IBTrACS 1-minute sustained wind (knots)",
            "spatial_shape": [201, 201],
            "sensor_resolution": "~4 km (0.036 deg grid)",
            "channel_statistics": ch_stats,
        },
        "extracted_cache_path": str(OUT_H5.relative_to(REPO).as_posix()),
        "extracted_cache_bytes": OUT_H5.stat().st_size,
        "extracted_cache_gib": round(OUT_H5.stat().st_size / GIB, 4),
        "extracted_metadata_csv": str(OUT_META.relative_to(REPO).as_posix()),
        "elapsed_sec": round(time.time() - t0, 2),
    }
    OUT_JSON.write_text(json.dumps(integrity, indent=2), encoding="utf-8")
    print(
        f"TCIR IO extraction complete in {integrity['elapsed_sec']}s: "
        f"{n_clean} frames across {integrity['io_subset']['unique_storms']} storms "
        f"({integrity['extracted_cache_gib']} GiB)"
    )


if __name__ == "__main__":
    main()
