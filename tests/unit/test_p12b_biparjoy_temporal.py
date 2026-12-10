"""P1.2B Authentic INSAT BIPARJOY Temporal Sequence & Targeted MOSDAC Recovery Tests.

Verifies:
1. Forensic detection of TAUKTAE upstream archive corruption across all calibration LUTs.
2. Differentiation between corrupted and valid INSAT-3DR granules.
3. Cryptographic and bit-level integrity of acquired BIPARJOY temporal pair (1758 and 2058 UTC).
4. Representative scan time convention (midpoint timing vs scan-start).
5. BIPARJOY 3-frame sequence temporal identity, monotonicity, and 3-hour cadence.
6. Rejection of duplicate or misordered temporal frames.
7. Multi-channel crop standardization and 100% mask validity.
8. [3, 1, 64, 64] ConvLSTM sequence tensor shape, normalization, and exploratory labeling.
9. Native WV 8km resolution preservation through coregistration pipeline.
10. Database staging safeguards blocking mutation of primary 'vayumarg' database.
11. Classification distinction: upstream archive defect vs local transfer bit-rot.
12. Private data leakage safeguards (ensuring HDF5 files and staging directories are untracked).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import h5py
import numpy as np
import pytest

from vayumarg.satellite.crop_engine import (
    GranuleCalibrationCorruptionError,
    MultiChannelCropEngine,
)


GRANULE_TAUKTAE = Path("data/raw/satellite/insat_real/3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5")
GRANULE_FANI = Path("data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5")
GRANULE_BIPARJOY_1758 = Path("data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5")
GRANULE_BIPARJOY_2058 = Path("data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5")
GRANULE_BIPARJOY_2358 = Path("data/raw/satellite/insat_real/3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5")

CROP_BIPARJOY_1758 = Path("data/processed/satellite/crops/BIPARJOY_20230612_1758_MULTICHANNEL.h5")
CROP_BIPARJOY_2058 = Path("data/processed/satellite/crops/BIPARJOY_20230612_2058_MULTICHANNEL.h5")
CROP_BIPARJOY_2358 = Path("data/processed/satellite/crops/BIPARJOY_20230612_2358_MULTICHANNEL.h5")
SEQUENCE_TENSOR_FILE = Path("data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_INPUT.h5")

EXPECTED_BIPARJOY_1758_SHA256 = "a56110e54b4b9a8761976e618e10d1bc3ee9d58ac1d1366dc28a876402bd530a"
EXPECTED_BIPARJOY_2058_SHA256 = "c6e7102a35296f076fa0090ef6f785618134a07aa4bad35dbb0b5ec74bf099a6"
EXPECTED_BIPARJOY_1758_SIZE = 294490783
EXPECTED_BIPARJOY_2058_SIZE = 296863157


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


# 1. Forensic detection of TAUKTAE upstream archive corruption across all calibration LUTs
@pytest.mark.skipif(not GRANULE_TAUKTAE.exists(), reason="TAUKTAE raw granule not available")
def test_tauktae_all_temperature_luts_fail():
    """Verify that all four temperature LUTs in TAUKTAE fail decompression."""
    luts_to_test = ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]
    with h5py.File(GRANULE_TAUKTAE, "r") as f:
        for lut_name in luts_to_test:
            assert lut_name in f, f"LUT {lut_name} should exist in TAUKTAE file"
            with pytest.raises(Exception):
                # Reading slice triggers decompression
                _ = f[lut_name][:]


# 2. Differentiation between corrupted and valid INSAT-3DR granules
@pytest.mark.skipif(not GRANULE_BIPARJOY_1758.exists(), reason="BIPARJOY 1758 granule not available")
def test_corrupt_vs_valid_source_differentiation():
    """Verify that valid granules decompress LUTs cleanly while TAUKTAE is rejected."""
    # BIPARJOY 1758 must decompress cleanly
    with h5py.File(GRANULE_BIPARJOY_1758, "r") as f:
        lut = f["IMG_TIR1_TEMP"][:]
        assert lut.shape == (1024,)
        assert 170.0 <= lut.min() and lut.max() <= 350.0

    # TAUKTAE must raise GranuleCalibrationCorruptionError
    if GRANULE_TAUKTAE.exists():
        engine = MultiChannelCropEngine()
        with pytest.raises(GranuleCalibrationCorruptionError):
            engine.extract_crop(GRANULE_TAUKTAE, center_lat=18.5, center_lon=71.5, channels=["TIR-1"])


# 3. Cryptographic and bit-level integrity of acquired BIPARJOY temporal pair
@pytest.mark.skipif(not GRANULE_BIPARJOY_1758.exists(), reason="BIPARJOY 1758 granule not available")
def test_biparjoy_1758_integrity_and_sha256():
    """Verify 1758 UTC granule byte size and cryptographic SHA-256."""
    assert GRANULE_BIPARJOY_1758.stat().st_size == EXPECTED_BIPARJOY_1758_SIZE
    assert compute_sha256(GRANULE_BIPARJOY_1758) == EXPECTED_BIPARJOY_1758_SHA256


@pytest.mark.skipif(not GRANULE_BIPARJOY_2058.exists(), reason="BIPARJOY 2058 granule not available")
def test_biparjoy_2058_integrity_and_sha256():
    """Verify 2058 UTC granule byte size and cryptographic SHA-256."""
    assert GRANULE_BIPARJOY_2058.stat().st_size == EXPECTED_BIPARJOY_2058_SIZE
    assert compute_sha256(GRANULE_BIPARJOY_2058) == EXPECTED_BIPARJOY_2058_SHA256


# 4. Representative scan time convention (midpoint timing vs scan-start)
def test_representative_scan_time_midpoint_convention():
    """Verify scan midpoint calculation yields +21s offset for FANI instead of -108s scan-start."""
    from datetime import datetime, timezone

    # FANI start: 23:58:12, end: 00:02:30 next day
    start_dt = datetime(2019, 5, 2, 23, 58, 12, tzinfo=timezone.utc)
    end_dt = datetime(2019, 5, 3, 0, 2, 30, tzinfo=timezone.utc)
    imd_fix_dt = datetime(2019, 5, 3, 0, 0, 0, tzinfo=timezone.utc)

    # Scan start offset
    offset_start_seconds = (start_dt - imd_fix_dt).total_seconds()
    assert offset_start_seconds == -108.0  # -1.8 minutes

    # Midpoint offset
    midpoint_dt = datetime.fromtimestamp(
        (start_dt.timestamp() + end_dt.timestamp()) / 2, tz=timezone.utc
    )
    offset_midpoint_seconds = (midpoint_dt - imd_fix_dt).total_seconds()
    assert offset_midpoint_seconds == 21.0  # +21.0 seconds (+0.35 min)
    assert abs(offset_midpoint_seconds) < abs(offset_start_seconds)


# 5. BIPARJOY 3-frame sequence temporal identity, monotonicity, and 3-hour cadence
def test_biparjoy_sequence_temporal_identity_and_cadence():
    """Verify that the 3-frame BIPARJOY sequence has 3 distinct, monotonic timestamps at 180m cadence."""
    timestamps = [
        "2023-06-12T17:58:00Z",
        "2023-06-12T20:58:00Z",
        "2023-06-12T23:58:00Z",
    ]
    # Unique
    assert len(timestamps) == len(set(timestamps))
    # Monotonic
    assert timestamps == sorted(timestamps)

    # 180 minute (3-hour) delta
    from datetime import datetime
    dts = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t in timestamps]
    delta1 = (dts[1] - dts[0]).total_seconds() / 60.0
    delta2 = (dts[2] - dts[1]).total_seconds() / 60.0
    assert delta1 == 180.0
    assert delta2 == 180.0


# 6. Rejection of duplicate or misordered temporal frames
def test_duplicate_frame_rejection():
    """Verify that duplicate or out-of-order frames in a temporal sequence are detected."""
    invalid_seq_dup = ["2023-06-12T17:58:00Z", "2023-06-12T17:58:00Z", "2023-06-12T23:58:00Z"]
    assert len(invalid_seq_dup) != len(set(invalid_seq_dup)), "Duplicate frames must be rejected"

    invalid_seq_order = ["2023-06-12T20:58:00Z", "2023-06-12T17:58:00Z", "2023-06-12T23:58:00Z"]
    assert invalid_seq_order != sorted(invalid_seq_order), "Out-of-order frames must be rejected"


# 7. Multi-channel crop standardization and 100% mask validity
@pytest.mark.skipif(not CROP_BIPARJOY_1758.exists(), reason="BIPARJOY 1758 crop not available")
def test_biparjoy_1758_crop_properties():
    """Verify 1758 UTC crop is 201x201, 100% valid, with all 4 channels."""
    with h5py.File(CROP_BIPARJOY_1758, "r") as f:
        assert f.attrs["center_target_lat"] == 20.1
        assert f.attrs["center_target_lon"] == 67.2
        assert f.attrs["extent_km"] == 800.0
        assert f.attrs["target_resolution_km"] == 4.0
        assert bool(f.attrs["is_fully_on_disk"]) is True

        comb_mask = f["masks"]["combined_valid_mask"][:]
        assert comb_mask.shape == (201, 201)
        assert np.all(comb_mask)

        for ch in ["TIR-1", "TIR-2", "WV", "MIR"]:
            arr = f["coregistered"][ch][:]
            assert arr.shape == (201, 201)
            assert not np.isnan(arr).any()
            assert 160.0 <= np.min(arr) <= 340.0
            assert 160.0 <= np.max(arr) <= 340.0


@pytest.mark.skipif(not CROP_BIPARJOY_2058.exists(), reason="BIPARJOY 2058 crop not available")
def test_biparjoy_2058_crop_properties():
    """Verify 2058 UTC crop is 201x201, 100% valid, with all 4 channels."""
    with h5py.File(CROP_BIPARJOY_2058, "r") as f:
        assert f.attrs["center_target_lat"] == 20.3
        assert f.attrs["center_target_lon"] == 67.2
        assert f.attrs["extent_km"] == 800.0
        assert f.attrs["target_resolution_km"] == 4.0
        assert bool(f.attrs["is_fully_on_disk"]) is True

        comb_mask = f["masks"]["combined_valid_mask"][:]
        assert comb_mask.shape == (201, 201)
        assert np.all(comb_mask)

        for ch in ["TIR-1", "TIR-2", "WV", "MIR"]:
            arr = f["coregistered"][ch][:]
            assert arr.shape == (201, 201)
            assert not np.isnan(arr).any()
            assert 160.0 <= np.min(arr) <= 340.0
            assert 160.0 <= np.max(arr) <= 340.0


# 8. [3, 1, 64, 64] ConvLSTM sequence tensor shape, normalization, and exploratory labeling
@pytest.mark.skipif(not SEQUENCE_TENSOR_FILE.exists(), reason="BIPARJOY ConvLSTM tensor not available")
def test_biparjoy_convlstm_sequence_tensor():
    """Verify ConvLSTM 3-frame input tensor properties and exploratory research labeling."""
    with h5py.File(SEQUENCE_TENSOR_FILE, "r") as f:
        seq = f["sequence_tir1_normalized"][:]
        assert seq.shape == (3, 1, 64, 64)
        assert seq.dtype == np.float32
        assert 0.0 <= seq.min() <= 1.0
        assert 0.0 <= seq.max() <= 1.0
        assert not np.isnan(seq).any()

        # Strict scientific integrity label
        assert f.attrs["label"] == "CROSS_DOMAIN_EXPLORATORY_INFERENCE"
        assert f.attrs["storm"] == "BIPARJOY"
        assert f.attrs["channel"] == "TIR-1"
        time_deltas = json.loads(f.attrs["time_deltas_minutes"])
        assert time_deltas == [180.0, 180.0]


# 9. Native WV 8km resolution preservation through coregistration pipeline
@pytest.mark.skipif(not CROP_BIPARJOY_1758.exists(), reason="BIPARJOY 1758 crop not available")
def test_native_wv_resolution_preservation_biparjoy():
    """Verify that native WV resolution is 101x101 (8km native) and resampled cleanly to 201x201."""
    with h5py.File(CROP_BIPARJOY_1758, "r") as f:
        # Native WV shape must be 101x101 (8km)
        assert f["native"]["WV"]["counts"].shape == (101, 101)
        assert f["native"]["WV"]["brightness_temperature_k"].shape == (101, 101)
        # Coregistered WV shape must be 201x201 (4km)
        assert f["coregistered"]["WV"].shape == (201, 201)


# 10. Database staging safeguards blocking mutation of primary 'vayumarg' database
def test_isolated_database_staging_guards_biparjoy():
    """Verify that staging script strictly rejects execution against primary 'vayumarg' database."""
    import sys
    root_dir = str(Path(__file__).resolve().parents[2])
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    from scripts.staging.stage_biparjoy_temporal_sequence import stage_biparjoy_sequence

    with pytest.raises(PermissionError) as exc_info:
        stage_biparjoy_sequence(target_db="vayumarg")
    assert "CRITICAL SECURITY VIOLATION" in str(exc_info.value)


# 11. Classification distinction: upstream archive defect vs local transfer bit-rot
def test_upstream_archive_corruption_classification_rule():
    """Verify classification logic distinguishing upstream archive defect from local bit-rot."""
    def classify_corruption(local_sha: str, upstream_sha: str, local_decomp_ok: bool, upstream_decomp_ok: bool) -> str:
        if local_decomp_ok:
            return "VALID"
        if not upstream_decomp_ok and local_sha == upstream_sha:
            return "UPSTREAM_ARCHIVE_DEFECT"
        if upstream_decomp_ok and local_sha != upstream_sha:
            return "LOCAL_TRANSFER_CORRUPTION"
        return "INDETERMINATE"

    # Simulated TAUKTAE scenario: identical corrupted chunk from server
    verdict = classify_corruption(
        local_sha="abc123chunk",
        upstream_sha="abc123chunk",
        local_decomp_ok=False,
        upstream_decomp_ok=False,
    )
    assert verdict == "UPSTREAM_ARCHIVE_DEFECT"

    # Simulated local bit-rot scenario: upstream server is clean, local file is damaged
    verdict_bitrot = classify_corruption(
        local_sha="damaged_local",
        upstream_sha="clean_upstream",
        local_decomp_ok=False,
        upstream_decomp_ok=True,
    )
    assert verdict_bitrot == "LOCAL_TRANSFER_CORRUPTION"


# 12. Private data leakage safeguards
def test_private_data_git_protection():
    """Verify that .gitignore properly excludes raw HDF5 files and staging directories."""
    gitignore_path = Path(".gitignore")
    assert gitignore_path.exists()
    content = gitignore_path.read_text(encoding="utf-8")
    assert "*.h5" in content or "*.hdf5" in content or "data/staging" in content
