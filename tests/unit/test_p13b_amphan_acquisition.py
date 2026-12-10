"""Unit and Scientific Acceptance Suite for Milestone P1.3B (AMPHAN Authentic Acquisition).

Verifies:
1. Strict adherence to owner-approved acquisition boundary (3 granules, <= 1.3 GB).
2. Four-frame INSAT-3DR L1B STD sequence integrity and radiometric LUT monotonicity.
3. MultiChannelCropEngine 201x201 physical crops (TIR-1, TIR-2, WV, MIR).
4. ConvLSTM input contract [1, 3, 1, 64, 64] and target contract [1, 1, 64, 64].
5. Frozen model checkpoint hashes unchanged.
6. Primary PostGIS database 'vayumarg' unmutated.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import h5py
import numpy as np
import pytest
from dotenv import load_dotenv

load_dotenv(".env.local")
load_dotenv(".env")

RAW_DIR = Path("data/raw/satellite/insat_real")
CROPS_DIR = Path("data/processed/satellite/crops")
DERIVED_DIR = Path("data/derived")
MANIFESTS_DIR = Path("data/manifests")

LEDGER_PATH = MANIFESTS_DIR / "p13b_amphan_acquisition_ledger.json"
HDF5_AUDIT_PATH = MANIFESTS_DIR / "p13b_amphan_hdf5_audit.json"
CROP_MANIFEST_PATH = MANIFESTS_DIR / "p13b_amphan_crop_manifest.json"
SEQ_MANIFEST_PATH = MANIFESTS_DIR / "p13b_amphan_sequence_manifest.json"

CHECKPOINTS = {
    "satellite_cnn": ("models/vayumarg/vision/satellite_cnn_best.pt", "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"),
    "satellite_convlstm": ("models/vayumarg/vision/satellite_convlstm_best.pt", "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"),
    "track_gru": ("models/vayumarg/track_gru_best.pt", "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986"),
    "track_hybrid_residual": ("models/vayumarg/track_hybrid_residual_best.pt", "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"),
}

EXPECTED_FILES = [
    "3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5",
    "3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5",
    "3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5",
    "3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5",
]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class TestP13BAcquisitionSafeguards:
    """Verifies that owner acquisition boundaries were strictly respected."""

    def test_acquisition_ledger_within_budget(self):
        if not LEDGER_PATH.is_file():
            pytest.skip("Acquisition ledger not yet created.")
        with open(LEDGER_PATH, "r") as f:
            ledger = json.load(f)

        assert ledger["milestone"] == "P1.3B"
        assert ledger["cyclone"] == "AMPHAN"
        assert ledger["combined_cap_bytes"] == 1_300_000_000
        assert ledger["per_file_cap_bytes"] == 450_000_000
        assert ledger["cumulative_bytes_transferred"] <= 1_300_000_000
        assert len(ledger["records"]) == 3

        # Confirm forbidden anchor was NOT re-downloaded
        for rec in ledger["records"]:
            assert rec["gid"] != "8353650"
            assert rec["file_size"] <= 450_000_000

    def test_local_model_checkpoints_unmutated(self):
        for name, (path_str, exp_sha) in CHECKPOINTS.items():
            p = Path(path_str)
            assert p.is_file(), f"Missing checkpoint: {p}"
            actual_sha = file_sha256(p)
            assert actual_sha == exp_sha, f"Model checkpoint {name} mutated! Expected {exp_sha}, got {actual_sha}"

    def test_primary_database_untouched(self):
        import psycopg
        user = os.getenv("POSTGRES_USER", "vayumarg_user")
        pwd = os.getenv("POSTGRES_PASSWORD", "")
        host = os.getenv("POSTGRES_HOST", "127.0.0.1")
        port = os.getenv("POSTGRES_PORT", "5433")
        db = os.getenv("POSTGRES_DB", "vayumarg")

        try:
            conn = psycopg.connect(f"postgresql://{user}:{pwd}@{host}:{port}/{db}", connect_timeout=2)
        except Exception as exc:
            pytest.skip(f"Database connection unavailable: {exc}")

        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM storms;")
            assert cur.fetchone()[0] == 1860
            cur.execute("SELECT count(*) FROM track_observations;")
            assert cur.fetchone()[0] == 104374


def get_granule_path(fname: str) -> Path:
    candidates = [
        Path("data/staging/satellite/mosdac_p13b") / fname,
        Path("data/raw/satellite/insat_real") / fname,
        Path("data/raw/satellite") / fname,
    ]
    for c in candidates:
        if c.is_file():
            return c
    return candidates[0]


class TestP13BAmphanHDF5Integrity:
    """Verifies physical HDF5 structure, channels, and LUT calibration."""

    @pytest.mark.parametrize("fname", EXPECTED_FILES)
    def test_hdf5_granule_structure_and_luts(self, fname: str):
        path = get_granule_path(fname)
        if not path.is_file():
            pytest.skip(f"Granule {fname} not present on disk.")

        with h5py.File(path, "r") as h5:
            # Imager channels
            for ch in ["IMG_VIS", "IMG_SWIR", "IMG_MIR", "IMG_TIR1", "IMG_TIR2", "IMG_WV"]:
                assert ch in h5, f"Missing channel {ch} in {fname}"
                assert len(h5[ch].shape) >= 2

            # Temperature calibration LUTs
            for lut in ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]:
                assert lut in h5, f"Missing LUT {lut} in {fname}"
                arr = h5[lut][:]
                assert arr.ndim == 1
                assert len(arr) == 1024
                # Physical temperature bounds
                assert 150.0 <= np.min(arr) <= 220.0
                assert 290.0 <= np.max(arr) <= 380.0
                # Monotonic non-decreasing / non-increasing
                is_monotonic = bool(np.all(np.diff(arr) <= 0) or np.all(np.diff(arr) >= 0))
                assert is_monotonic, f"LUT {lut} in {fname} is not monotonic!"


class TestP13BAmphanCropsAndSequences:
    """Verifies 201x201 physical multi-channel crops and ConvLSTM sequence tensors."""

    def test_amphan_201x201_crops(self):
        crop_files = [
            "AMPHAN_20200519_1758_MULTICHANNEL.h5",
            "AMPHAN_20200519_2058_MULTICHANNEL.h5",
            "AMPHAN_20200519_2358_MULTICHANNEL.h5",
            "AMPHAN_20200520_0258_MULTICHANNEL.h5",
            "AMPHAN_20200520_0258_EARTH_FIXED_MULTICHANNEL.h5",
        ]
        for cf in crop_files:
            cp = CROPS_DIR / cf
            if not cp.is_file():
                pytest.skip(f"Crop {cf} not yet generated.")
            with h5py.File(cp, "r") as f:
                assert "coregistered" in f
                assert "masks" in f
                assert "combined_valid_mask" in f["masks"]
                assert f["masks"]["combined_valid_mask"].shape == (201, 201)

                for ch in ["TIR-1", "TIR-2", "WV", "MIR"]:
                    assert ch in f["coregistered"]
                    ds = f["coregistered"][ch]
                    assert ds.shape == (201, 201)
                    assert ds.dtype in (np.float32, np.float64)
                    arr = ds[:]
                    # Plausible thermal range for tropical cyclone core (170K - 330K)
                    assert 170.0 <= np.min(arr) <= 240.0
                    assert 220.0 <= np.max(arr) <= 330.0

    def test_convlstm_tensors_shape_and_range(self):
        input_path = DERIVED_DIR / "amphan_convlstm_t3_input.npy"
        target_path = DERIVED_DIR / "amphan_observed_target_t3_gt.npy"
        target_ef_path = DERIVED_DIR / "amphan_observed_target_t3_earth_fixed_gt.npy"

        if not input_path.is_file() or not target_path.is_file():
            pytest.skip("Derived tensors not yet generated.")

        # Input tensor [1, 3, 1, 64, 64]
        inp = np.load(input_path)
        assert inp.shape == (1, 3, 1, 64, 64)
        assert inp.dtype == np.float32

        # Target tensors [1, 1, 64, 64] in [0, 1]
        tgt = np.load(target_path)
        assert tgt.shape == (1, 1, 64, 64)
        assert tgt.dtype == np.float32
        assert 0.0 <= np.min(tgt) and np.max(tgt) <= 1.0

        tgt_ef = np.load(target_ef_path)
        assert tgt_ef.shape == (1, 1, 64, 64)
        assert tgt_ef.dtype == np.float32
        assert 0.0 <= np.min(tgt_ef) and np.max(tgt_ef) <= 1.0
