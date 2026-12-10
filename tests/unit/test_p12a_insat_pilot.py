"""P1.2A Authentic INSAT FANI/TAUKTAE Processing & Temporal Readiness Pilot Tests.

Verifies:
1. Bit-level granule integrity and SHA-256 for FANI and TAUKTAE.
2. Graceful detection and reporting of TAUKTAE calibration LUT corruption.
3. Multi-channel crop standardization (201x201 at 4km, 800km extent).
4. Resampling preservation of effective resolution (8 km for WV).
5. Empirical temporal sequence scarcity across all local granules.
6. Isolated database staging safeguards.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import h5py
import numpy as np
import pytest

from vayumarg.satellite.crop_engine import (
    CHANNEL_CONFIG,
    GranuleCalibrationCorruptionError,
    MultiChannelCropEngine,
)


FANI_GRANULE = Path("data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5")
TAUKTAE_GRANULE = Path("data/raw/satellite/insat_real/3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5")
FANI_CROP = Path("data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5")

EXPECTED_FANI_SHA256 = "5850b9c489785196d8281ba5ec96b1d441abbb7c580811ee2555e75f10c9dcdc"
EXPECTED_TAUKTAE_SHA256 = "7ff7aefedf27576d1f5a837bbe85113f2a28f4c79d93a571a005e4a06c1e0ac4"


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


@pytest.mark.skipif(not FANI_GRANULE.exists(), reason="FANI raw granule not available in environment")
def test_fani_granule_integrity_and_sha256():
    """Verify FANI raw granule byte size and cryptographic SHA-256."""
    assert FANI_GRANULE.stat().st_size == 303911822
    assert compute_sha256(FANI_GRANULE) == EXPECTED_FANI_SHA256


@pytest.mark.skipif(not TAUKTAE_GRANULE.exists(), reason="TAUKTAE raw granule not available in environment")
def test_tauktae_granule_integrity_and_sha256():
    """Verify TAUKTAE raw granule byte size and cryptographic SHA-256."""
    assert TAUKTAE_GRANULE.stat().st_size == 301621093
    assert compute_sha256(TAUKTAE_GRANULE) == EXPECTED_TAUKTAE_SHA256


@pytest.mark.skipif(not TAUKTAE_GRANULE.exists(), reason="TAUKTAE raw granule not available in environment")
def test_tauktae_calibration_corruption_detection():
    """Verify that attempting to calibrate TAUKTAE raises GranuleCalibrationCorruptionError."""
    engine = MultiChannelCropEngine()
    with pytest.raises(GranuleCalibrationCorruptionError) as exc_info:
        engine.extract_crop(TAUKTAE_GRANULE, center_lat=18.5, center_lon=71.5, channels=["TIR-1"])
    assert "IMG_TIR1_TEMP" in str(exc_info.value)
    assert "Decompression failure" in str(exc_info.value)


@pytest.mark.skipif(not FANI_CROP.exists(), reason="FANI processed crop package not generated")
def test_fani_crop_dimensions_and_channels():
    """Verify standardized 201x201 multi-channel crop package properties."""
    with h5py.File(FANI_CROP, "r") as f:
        # Check global attributes
        assert f.attrs["center_target_lat"] == 19.1
        assert f.attrs["center_target_lon"] == 85.5
        assert f.attrs["extent_km"] == 800.0
        assert f.attrs["target_resolution_km"] == 4.0
        assert bool(f.attrs["is_fully_on_disk"]) is True

        # Check combined valid mask
        comb_mask = f["masks"]["combined_valid_mask"][:]
        assert comb_mask.shape == (201, 201)
        assert np.all(comb_mask)  # 100% valid

        # Check coregistered channels
        for ch in ["TIR-1", "TIR-2", "WV", "MIR"]:
            assert ch in f["coregistered"]
            ds = f["coregistered"][ch]
            assert ds.shape == (201, 201)
            arr = ds[:]
            assert not np.isnan(arr).any()
            # Physical temperature bounds in Kelvin
            assert 160.0 <= np.min(arr) <= 330.0
            assert 160.0 <= np.max(arr) <= 330.0

        # Check WV effective resolution metadata preservation
        wv_ds = f["coregistered"]["WV"]
        assert wv_ds.attrs["native_resolution_km"] == 8.0
        assert wv_ds.attrs["effective_resolution_km"] == 8.0
        assert wv_ds.attrs["resampling_method"] == "bilinear"

        # Check native WV shape is 101x101
        assert f["native"]["WV"]["counts"].shape == (101, 101)


def test_temporal_sequence_scarcity_audit():
    """Verify that local satellite granule repository contains at most 1 granule per storm."""
    insat_dir = Path("data/raw/satellite/insat_real")
    if not insat_dir.exists():
        pytest.skip("insat_real directory not found")

    h5_files = list(insat_dir.glob("*.h5"))
    # We know there are 6 distinct storms represented by 6 distinct granules
    # None have >= 3 consecutive frames (required for 3-frame ConvLSTM sequence)
    assert len(h5_files) <= 6
    # Group by cyclone year/month
    # Each storm has exactly 1 timestamp on disk
    timestamps = [f.name.split("_")[1] for f in h5_files]
    assert len(timestamps) == len(set(timestamps)), "No duplicate temporal granules exist for any single storm"


def test_isolated_database_staging_guards():
    """Verify that staging script blocks execution against production database."""
    import sys
    root_dir = str(Path(__file__).resolve().parents[2])
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    from scripts.staging.stage_fani_pilot_acceptance import stage_fani_pilot

    with pytest.raises(PermissionError) as exc_info:
        stage_fani_pilot(target_db="vayumarg")
    assert "CRITICAL SECURITY VIOLATION" in str(exc_info.value)
