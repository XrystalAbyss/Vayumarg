"""P1.3B Post-Acquisition Processing, Radiometric Audit, Multi-Channel Crop Extraction,
and ConvLSTM Temporal Sequence Assembly for Cyclone AMPHAN (2020).

Strict adherence to frozen scientific contracts:
- Raw Granules: INSAT-3DR L1B STD (3 newly acquired + 1 local anchor)
- Crop Engine: MultiChannelCropEngine(extent_km=800.0, target_resolution_km=4.0) -> 201x201 nodes
- ConvLSTM Input Contract: [1, 3, 1, 64, 64], norm01 = clip((310 - T_k)/130, 0, 1), standardized (mean=0.45, std=0.22)
- Target T4: [1, 1, 64, 64], norm01
- Models & Primary Database: Read-only verification, zero modifications.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import torch
import torchvision.transforms as T
from PIL import Image
from dotenv import load_dotenv

from vayumarg.satellite.crop_engine import MultiChannelCropEngine

load_dotenv(".env.local")
load_dotenv(".env")

RAW_DIR = Path("data/raw/satellite/insat_real")
STAGING_DIR = Path("data/staging/satellite/mosdac_p13b")
CROPS_DIR = Path("data/processed/satellite/crops")
DERIVED_DIR = Path("data/derived")
MANIFESTS_DIR = Path("data/manifests")

CROPS_DIR.mkdir(parents=True, exist_ok=True)
DERIVED_DIR.mkdir(parents=True, exist_ok=True)
MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)


def get_granule_path(fname: str) -> Path:
    candidates = [
        STAGING_DIR / fname,
        RAW_DIR / fname,
        Path("data/raw/satellite") / fname,
    ]
    for c in candidates:
        if c.is_file():
            return c
    return candidates[0]

# Granule and Storm Center Definitions
# Centers based on official IMD / IBTrACS best track fixes
GRANULES = [
    {
        "role": "INPUT_T1_MINUS_6H",
        "time_tag": "1758",
        "slot_utc": "2020-05-19T17:58:00Z",
        "filename": "3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5",
        "gid": "8352670",
        "is_anchor": False,
        "center_lat": 18.4,
        "center_lon": 87.2,
        "crop_filename": "AMPHAN_20200519_1758_MULTICHANNEL.h5",
    },
    {
        "role": "INPUT_T2_MINUS_3H",
        "time_tag": "2058",
        "slot_utc": "2020-05-19T20:58:00Z",
        "filename": "3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5",
        "gid": "8353049",
        "is_anchor": False,
        "center_lat": 18.7,
        "center_lon": 87.2,
        "crop_filename": "AMPHAN_20200519_2058_MULTICHANNEL.h5",
    },
    {
        "role": "INPUT_T3_T0",
        "time_tag": "2358",
        "slot_utc": "2020-05-19T23:58:00Z",
        "filename": "3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5",
        "gid": "8353650",
        "is_anchor": True,
        "center_lat": 19.1,
        "center_lon": 87.5,
        "crop_filename": "AMPHAN_20200519_2358_MULTICHANNEL.h5",
    },
    {
        "role": "TARGET_T4_PLUS_3H",
        "time_tag": "0258",
        "slot_utc": "2020-05-20T02:58:00Z",
        "filename": "3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5",
        "gid": "8354282",
        "is_anchor": False,
        "center_lat": 19.8,
        "center_lon": 87.7,
        "crop_filename": "AMPHAN_20200520_0258_MULTICHANNEL.h5",
        "earth_fixed_crop_filename": "AMPHAN_20200520_0258_EARTH_FIXED_MULTICHANNEL.h5",
        "earth_fixed_lat": 19.1,
        "earth_fixed_lon": 87.5,
    },
]

CHANNELS = ["TIR-1", "TIR-2", "WV", "MIR"]

CHECKPOINT_REGISTRY = {
    "satellite_cnn": {
        "path": "models/vayumarg/vision/satellite_cnn_best.pt",
        "expected_sha256": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
    },
    "satellite_convlstm": {
        "path": "models/vayumarg/vision/satellite_convlstm_best.pt",
        "expected_sha256": "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d",
    },
    "track_gru": {
        "path": "models/vayumarg/track_gru_best.pt",
        "expected_sha256": "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986",
    },
    "track_hybrid_residual": {
        "path": "models/vayumarg/track_hybrid_residual_best.pt",
        "expected_sha256": "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0",
    },
}


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(2 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_hdf5_granules() -> list[dict[str, Any]]:
    print("\n" + "=" * 70)
    print("PHASE 2: SCIENTIFIC HDF5 FORENSICS & ACCEPTANCE AUDIT")
    print("=" * 70)

    audit_records = []

    for g in GRANULES:
        path = get_granule_path(g["filename"])
        if not path.is_file():
            raise FileNotFoundError(f"Required granule file missing: {path}")

        sz = path.stat().st_size
        sha = compute_sha256(path)
        print(f"\nAuditing [{g['gid']}] {g['filename']} ({sz:,} bytes)...")

        record: dict[str, Any] = {
            "gid": g["gid"],
            "role": g["role"],
            "filename": g["filename"],
            "is_anchor": g["is_anchor"],
            "file_size_bytes": sz,
            "sha256": sha,
            "channels": {},
            "luts": {},
            "global_attributes": {},
        }

        with h5py.File(path, "r") as h5:
            # Attributes
            for attr_name in ["Image_Acquisition_Start_Time", "Image_Acquisition_End_Time", "Satellite_Name", "Sensor_Name"]:
                if attr_name in h5.attrs:
                    val = h5.attrs[attr_name]
                    if isinstance(val, bytes):
                        val = val.decode("utf-8")
                    elif isinstance(val, np.ndarray):
                        val = [v.decode("utf-8") if isinstance(v, bytes) else str(v) for v in val]
                    record["global_attributes"][attr_name] = str(val)

            # Channels
            for ch in ["IMG_VIS", "IMG_SWIR", "IMG_MIR", "IMG_TIR1", "IMG_TIR2", "IMG_WV"]:
                if ch in h5:
                    ds = h5[ch]
                    record["channels"][ch] = {
                        "shape": list(ds.shape),
                        "dtype": str(ds.dtype),
                    }

            # Calibration Temperature LUTs
            for lut_name in ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]:
                if lut_name in h5:
                    lut_arr = h5[lut_name][:]
                    is_monotonic = bool(np.all(np.diff(lut_arr) <= 0) or np.all(np.diff(lut_arr) >= 0))
                    record["luts"][lut_name] = {
                        "shape": list(lut_arr.shape),
                        "min_kelvin": float(np.min(lut_arr)),
                        "max_kelvin": float(np.max(lut_arr)),
                        "monotonic": is_monotonic,
                    }
                    print(f"  LUT {lut_name}: range=[{lut_arr.min():.2f}K, {lut_arr.max():.2f}K], monotonic={is_monotonic}")

        audit_records.append(record)

    out_path = MANIFESTS_DIR / "p13b_amphan_hdf5_audit.json"
    with open(out_path, "w") as f:
        json.dump(audit_records, f, indent=2)
    print(f"\nSaved HDF5 audit records to {out_path}")
    return audit_records


def extract_crops() -> list[dict[str, Any]]:
    print("\n" + "=" * 70)
    print("PHASE 3: MULTICHANNEL CROP EXTRACTION (201x201 NODES, 4.0 KM)")
    print("=" * 70)

    engine = MultiChannelCropEngine(extent_km=800.0, target_resolution_km=4.0)
    crop_records = []

    for g in GRANULES:
        raw_path = get_granule_path(g["filename"])
        out_path = CROPS_DIR / g["crop_filename"]

        print(f"\nExtracting crop for {g['role']}: {g['filename']}")
        print(f"  Target Center: ({g['center_lat']} N, {g['center_lon']} E)")
        print(f"  Output Path  : {out_path}")

        res = engine.extract_crop(
            raw_path,
            center_lat=g["center_lat"],
            center_lon=g["center_lon"],
            channels=CHANNELS,
        )
        crop_sha = MultiChannelCropEngine.save_to_hdf5(res, out_path)
        crop_sz = out_path.stat().st_size

        rec = {
            "role": g["role"],
            "filename": g["crop_filename"],
            "path": str(out_path),
            "size_bytes": crop_sz,
            "sha256": crop_sha,
            "center_lat": g["center_lat"],
            "center_lon": g["center_lon"],
            "extent_km": 800.0,
            "target_resolution_km": 4.0,
            "shape": list(res.target_shape),
            "is_fully_on_disk": res.is_fully_on_disk,
            "channel_stats": {},
        }

        for ch in CHANNELS:
            ch_data = res.channels[ch]
            rec["channel_stats"][ch] = {
                "min_k": float(ch_data.min_tb_k),
                "max_k": float(ch_data.max_tb_k),
                "mean_k": float(ch_data.mean_tb_k),
                "center_pixel_tb_k": float(ch_data.center_pixel_tb_k),
                "resampling_method": ch_data.resampling_method,
            }
            print(f"  [{ch}] min={ch_data.min_tb_k:.2f}K, max={ch_data.max_tb_k:.2f}K, mean={ch_data.mean_tb_k:.2f}K, center={ch_data.center_pixel_tb_k:.2f}K")

        crop_records.append(rec)

        # Earth-Fixed crop for T4 if specified
        if "earth_fixed_crop_filename" in g:
            ef_path = CROPS_DIR / g["earth_fixed_crop_filename"]
            print(f"\nExtracting Earth-Fixed crop for {g['role']}: {g['filename']}")
            print(f"  Stationary Center (T3): ({g['earth_fixed_lat']} N, {g['earth_fixed_lon']} E)")
            print(f"  Output Path           : {ef_path}")

            ef_res = engine.extract_crop(
                raw_path,
                center_lat=g["earth_fixed_lat"],
                center_lon=g["earth_fixed_lon"],
                channels=CHANNELS,
            )
            ef_sha = MultiChannelCropEngine.save_to_hdf5(ef_res, ef_path)
            ef_sz = ef_path.stat().st_size

            ef_rec = {
                "role": "TARGET_T4_EARTH_FIXED",
                "filename": g["earth_fixed_crop_filename"],
                "path": str(ef_path),
                "size_bytes": ef_sz,
                "sha256": ef_sha,
                "center_lat": g["earth_fixed_lat"],
                "center_lon": g["earth_fixed_lon"],
                "extent_km": 800.0,
                "target_resolution_km": 4.0,
                "shape": list(ef_res.target_shape),
                "is_fully_on_disk": ef_res.is_fully_on_disk,
                "channel_stats": {},
            }
            for ch in CHANNELS:
                ch_data = ef_res.channels[ch]
                ef_rec["channel_stats"][ch] = {
                    "min_k": float(ch_data.min_tb_k),
                    "max_k": float(ch_data.max_tb_k),
                    "mean_k": float(ch_data.mean_tb_k),
                    "center_pixel_tb_k": float(ch_data.center_pixel_tb_k),
                    "resampling_method": ch_data.resampling_method,
                }
            crop_records.append(ef_rec)

    manifest_path = MANIFESTS_DIR / "p13b_amphan_crop_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(crop_records, f, indent=2)
    print(f"\nSaved crop manifest to {manifest_path}")
    return crop_records


def build_sequences_and_targets() -> dict[str, Any]:
    print("\n" + "=" * 70)
    print("PHASE 4: CONVLSTM INPUT AND VERIFICATION TARGET ASSEMBLY")
    print("=" * 70)

    # 1. Load 201x201 TIR-1 crops for T1, T2, T3
    input_frames = []
    norm01_frames = []

    for g in GRANULES[:3]:
        crop_path = CROPS_DIR / g["crop_filename"]
        with h5py.File(crop_path, "r") as f:
            tir1_k = f["coregistered"]["TIR-1"][:].astype(np.float32)

        # Normalize to [0, 1] using standard formula: (310.0 - T_k) / 130.0
        norm01_201 = np.clip((310.0 - tir1_k) / 130.0, 0.0, 1.0)
        # Downsample to 64x64 via PIL bilinear resize
        img = Image.fromarray((norm01_201 * 255.0).astype(np.uint8))
        norm01_64 = T.Compose([T.Resize((64, 64)), T.ToTensor()])(img).squeeze().numpy()  # [64, 64] float32

        # Standardize for ConvLSTM: (norm01 - 0.45) / 0.22
        std_64 = (norm01_64 - 0.45) / 0.22

        input_frames.append(std_64[np.newaxis, :, :])  # [1, 64, 64]
        norm01_frames.append(norm01_64[np.newaxis, :, :])  # [1, 64, 64]

    # Assemble ConvLSTM input tensor: shape [1, 3, 1, 64, 64]
    input_tensor = np.stack(input_frames, axis=0)[np.newaxis, :, :, :, :]  # [1, 3, 1, 64, 64]
    norm01_tensor = np.stack(norm01_frames, axis=0)  # [3, 1, 64, 64]

    input_npy_path = DERIVED_DIR / "amphan_convlstm_t3_input.npy"
    np.save(input_npy_path, input_tensor.astype(np.float32))
    input_sha = compute_sha256(input_npy_path)
    print(f"Saved standardized ConvLSTM input: {input_npy_path} (shape={input_tensor.shape}, SHA-256={input_sha})")

    # 2. Process Oracle Target T4 (0258 UTC)
    t4_oracle_crop_path = CROPS_DIR / GRANULES[3]["crop_filename"]
    with h5py.File(t4_oracle_crop_path, "r") as f:
        t4_oracle_tir1_k = f["coregistered"]["TIR-1"][:].astype(np.float32)

    t4_oracle_norm01_201 = np.clip((310.0 - t4_oracle_tir1_k) / 130.0, 0.0, 1.0)
    t4_oracle_img = Image.fromarray((t4_oracle_norm01_201 * 255.0).astype(np.uint8))
    t4_oracle_norm01_64 = T.Compose([T.Resize((64, 64)), T.ToTensor()])(t4_oracle_img).squeeze().numpy()  # [64, 64]
    t4_oracle_target = t4_oracle_norm01_64[np.newaxis, np.newaxis, :, :]  # [1, 1, 64, 64]

    target_oracle_npy_path = DERIVED_DIR / "amphan_observed_target_t3_gt.npy"
    np.save(target_oracle_npy_path, t4_oracle_target.astype(np.float32))
    target_oracle_sha = compute_sha256(target_oracle_npy_path)
    print(f"Saved Oracle Target: {target_oracle_npy_path} (shape={t4_oracle_target.shape}, SHA-256={target_oracle_sha})")

    # 3. Process Earth-Fixed Target T4 (0258 UTC centered at T3 position)
    t4_ef_crop_path = CROPS_DIR / GRANULES[3]["earth_fixed_crop_filename"]
    with h5py.File(t4_ef_crop_path, "r") as f:
        t4_ef_tir1_k = f["coregistered"]["TIR-1"][:].astype(np.float32)

    t4_ef_norm01_201 = np.clip((310.0 - t4_ef_tir1_k) / 130.0, 0.0, 1.0)
    t4_ef_img = Image.fromarray((t4_ef_norm01_201 * 255.0).astype(np.uint8))
    t4_ef_norm01_64 = T.Compose([T.Resize((64, 64)), T.ToTensor()])(t4_ef_img).squeeze().numpy()  # [64, 64]
    t4_ef_target = t4_ef_norm01_64[np.newaxis, np.newaxis, :, :]  # [1, 1, 64, 64]

    target_ef_npy_path = DERIVED_DIR / "amphan_observed_target_t3_earth_fixed_gt.npy"
    np.save(target_ef_npy_path, t4_ef_target.astype(np.float32))
    target_ef_sha = compute_sha256(target_ef_npy_path)
    print(f"Saved Earth-Fixed Target: {target_ef_npy_path} (shape={t4_ef_target.shape}, SHA-256={target_ef_sha})")

    # 4. Save standardized HDF5 container for parity with BIPARJOY
    std_h5_path = CROPS_DIR / "AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5"
    with h5py.File(std_h5_path, "w") as f:
        f.attrs["storm_name"] = "AMPHAN"
        f.attrs["storm_id"] = "16501a91-4e33-4393-b6ea-872b6ee1f4e9"
        f.attrs["channel"] = "TIR-1"
        f.attrs["mapping_formula"] = "np.clip((310.0 - arr_k) / (310.0 - 180.0), 0.0, 1.0)"
        f.attrs["normalization_mean"] = 0.45
        f.attrs["normalization_std"] = 0.22
        f.attrs["input_time_deltas_minutes"] = str([180.0, 180.0])
        f.attrs["model_architecture"] = "CycloneConvLSTM-32-64"
        f.attrs["checkpoint_sha256"] = CHECKPOINT_REGISTRY["satellite_convlstm"]["expected_sha256"]

        f.create_dataset("sequence_image_01", data=norm01_tensor.astype(np.float32), compression="gzip")
        f.create_dataset("sequence_standardized", data=input_tensor[0].astype(np.float32), compression="gzip")

    std_h5_sha = compute_sha256(std_h5_path)
    print(f"Saved standardized sequence container: {std_h5_path} (SHA-256={std_h5_sha})")

    sequence_meta = {
        "cyclone": "AMPHAN",
        "input_tensor": {
            "path": str(input_npy_path),
            "shape": list(input_tensor.shape),
            "dtype": str(input_tensor.dtype),
            "sha256": input_sha,
            "min": float(np.min(input_tensor)),
            "max": float(np.max(input_tensor)),
            "mean": float(np.mean(input_tensor)),
            "std": float(np.std(input_tensor)),
        },
        "target_oracle": {
            "path": str(target_oracle_npy_path),
            "shape": list(t4_oracle_target.shape),
            "dtype": str(t4_oracle_target.dtype),
            "sha256": target_oracle_sha,
            "min": float(np.min(t4_oracle_target)),
            "max": float(np.max(t4_oracle_target)),
            "mean": float(np.mean(t4_oracle_target)),
        },
        "target_earth_fixed": {
            "path": str(target_ef_npy_path),
            "shape": list(t4_ef_target.shape),
            "dtype": str(t4_ef_target.dtype),
            "sha256": target_ef_sha,
            "min": float(np.min(t4_ef_target)),
            "max": float(np.max(t4_ef_target)),
            "mean": float(np.mean(t4_ef_target)),
        },
        "standardized_h5": {
            "path": str(std_h5_path),
            "sha256": std_h5_sha,
        },
    }

    manifest_path = MANIFESTS_DIR / "p13b_amphan_sequence_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(sequence_meta, f, indent=2)
    print(f"Saved sequence manifest to {manifest_path}")
    return sequence_meta


def verify_safeguards():
    print("\n" + "=" * 70)
    print("PHASE 5: PRESERVATION & SAFEGUARDS VERIFICATION")
    print("=" * 70)

    # 1. Verify Model Checkpoints
    print("Checking canonical model checkpoints integrity...")
    for model_name, info in CHECKPOINT_REGISTRY.items():
        cp_path = Path(info["path"])
        if not cp_path.is_file():
            raise FileNotFoundError(f"Missing checkpoint file: {cp_path}")
        actual_sha = compute_sha256(cp_path)
        if actual_sha != info["expected_sha256"]:
            raise ValueError(f"Checkpoint {model_name} hash mismatch! Expected {info['expected_sha256']}, got {actual_sha}")
        print(f"  [OK] {model_name}: {actual_sha}")

    # 2. Verify PostgreSQL Database Read-Only Integrity
    print("\nChecking PostgreSQL 'vayumarg' database integrity...")
    import psycopg
    user = os.getenv("POSTGRES_USER", "vayumarg_user")
    pwd = os.getenv("POSTGRES_PASSWORD", "")
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5433")
    db = os.getenv("POSTGRES_DB", "vayumarg")

    conn = psycopg.connect(f"postgresql://{user}:{pwd}@{host}:{port}/{db}")
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM storms;")
        storm_count = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM track_observations;")
        track_count = cur.fetchone()[0]

    print(f"  Database storms count            : {storm_count} (expected 1,860)")
    print(f"  Database track_observations count: {track_count} (expected 104,374)")
    assert storm_count == 1860, f"Unexpected storm count {storm_count}"
    assert track_count == 104374, f"Unexpected track count {track_count}"
    print("  [OK] Database has remained completely unmutated.")


def main():
    print("=" * 70)
    print("VAYUMARG P1.3B: SCIENTIFIC PROCESSING & AUDIT DRIVER")
    print("=" * 70)

    audit_hdf5_granules()
    extract_crops()
    build_sequences_and_targets()
    verify_safeguards()

    print("\n" + "=" * 70)
    print("P1.3B PROCESSING & VALIDATION COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()
