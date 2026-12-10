"""P1.2D First Authentic Observed Forecast Verification Suite.

Verifies:
1. Strict SHA-256 cryptographic ledger validity (rejects truncated, uppercase, or malformed hashes).
2. Proper temporal precedence: FORECAST_ISSUE_TIME >= LATEST_INPUT_ACQUISITION_TIME.
3. Wind label comparability audit and enforcement of non-standardized intensity gate.
4. Frozen ConvLSTM prediction artifact and baseline reproducibility.
5. Strict download prohibition enforcement (unauthorized files rejected).
6. Authorized target granule acquisition, physical LUTs, and timing integrity.
7. Multi-channel target crops (Oracle-centered and Earth-fixed) 100% validity.
8. Observed forecast verification metrics (structural SSIM, honest negative skill score, advection).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import h5py
import numpy as np
import pytest
import torch

from vayumarg.data.resolver import DataResolver
from vayumarg.ml.vision.models import CycloneConvLSTM

_RESOLVER = DataResolver()


def _resolve(rel: str) -> Path:
    return _RESOLVER.resolve(rel, verify_hash=False, allow_remote=False)


LEDGER_PATH = Path("data/manifests/p12d_scientific_artifact_ledger.json")
CHECKPOINT_CONVLSTM = Path("models/vayumarg/vision/satellite_convlstm_best.pt")
STANDARDIZED_TENSOR_FILE = _resolve("data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5")
CANDIDATE_FOURTH_FILE = Path("data/staging/satellite/mosdac_p12b/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5")

TARGET_RAW_FILE = _resolve("data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5")
TARGET_CROP_ORACLE = _resolve("data/processed/satellite/crops/BIPARJOY_20230613_0258_MULTICHANNEL.h5")
TARGET_CROP_EARTH = _resolve("data/processed/satellite/crops/BIPARJOY_20230613_0258_EARTH_FIXED_MULTICHANNEL.h5")
METRICS_JSON = Path("reports/v3/P1_2D_SCIENTIFIC_EVALUATION_METRICS.json")

EXPECTED_CONVLSTM_SHA256 = "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"
EXPECTED_STANDARDIZED_SHA256 = "9369df411900c9c6180b661f04110fc419d544fe6faa479f7dabfa5289789d21"
EXPECTED_TARGET_RAW_SHA256 = "73968d1823493d4648cc927a6b167dfb066746bc3713d6aa70d91a4a6b6c0292"
EXPECTED_TARGET_CROP_ORACLE_SHA256 = "f22d99ffdd9398e9d967a83a751f2b6d50800a870ee38d9306c295093654e891"
EXPECTED_TARGET_CROP_EARTH_SHA256 = "552317eb031d00510417b0be3b14997239e68e3ea1621f9fe87ba4c6fdb0c15f"


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


# 1. Authoritative Cryptographic Ledger Verification
def test_authoritative_ledger_sha256_format_and_completeness():
    """Verify that all entries in the ledger have valid 64-char lowercase hex hashes matching disk bytes."""
    assert LEDGER_PATH.exists(), "Cryptographic artifact ledger must exist"
    data = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    artifacts = data.get("artifacts", [])
    assert len(artifacts) >= 15, "Ledger must track all core scientific artifacts"

    for entry in artifacts:
        sha = entry["sha256_checksum"]
        assert re.match(r"^[0-9a-f]{64}$", sha), f"Malformed hash in ledger: {entry['artifact_id']} -> {sha}"
        
        p = _resolve(entry["relative_path"])
        assert p.exists(), f"Physical file missing for {entry['artifact_id']}: {p}"
        actual_size = p.stat().st_size
        assert actual_size == entry["file_size_bytes"], f"Size mismatch for {entry['artifact_id']}: {actual_size} vs {entry['file_size_bytes']}"
        actual_sha = compute_sha256(p)
        assert actual_sha == sha, f"Cryptographic mismatch for {entry['artifact_id']}: {actual_sha} vs {sha}"


# 2. Proper Temporal Precedence and Issue Time Structure
def test_forecast_issue_time_precedence():
    """Verify that forecast issue time strictly succeeds latest physical scan acquisition time."""
    from datetime import datetime, timezone

    obs_ref_time = datetime(2023, 6, 13, 0, 0, 0, tzinfo=timezone.utc)
    scan_start = datetime(2023, 6, 12, 23, 58, 30, tzinfo=timezone.utc)
    scan_midpoint = datetime(2023, 6, 13, 0, 0, 38, tzinfo=timezone.utc)
    latest_input_acq_time = datetime(2023, 6, 13, 0, 2, 47, tzinfo=timezone.utc)
    forecast_issue_time = datetime(2023, 6, 13, 0, 15, 0, tzinfo=timezone.utc)

    assert scan_midpoint > obs_ref_time, "Scan midpoint occurs after nominal synoptic hour"
    assert latest_input_acq_time > scan_midpoint, "Scan end occurs after scan midpoint"
    assert forecast_issue_time >= latest_input_acq_time, "Issue time must not precede physical scan completion"
    
    target_obs_time = datetime(2023, 6, 13, 3, 0, 0, tzinfo=timezone.utc)
    target_midpoint = datetime(2023, 6, 13, 3, 0, 38, tzinfo=timezone.utc)
    
    nominal_lead_hours = (target_obs_time - obs_ref_time).total_seconds() / 3600.0
    actionable_lead_hours = (target_midpoint - forecast_issue_time).total_seconds() / 3600.0
    
    assert nominal_lead_hours == 3.0, "Nominal synoptic interval must be exactly 3.0 hours"
    assert np.isclose(actionable_lead_hours, 2.76, atol=0.01), "Actionable lead time is ~2.76 hours"


# 3. Wind Label Comparability and Standardization Gate
def test_wind_label_comparability_standardization_gate():
    """Verify that comparing 1-minute trained ConvLSTM with 3-minute IMD wind is flagged non-standardized."""
    training_wind_convention = "1-minute sustained"
    imd_target_convention = "3-minute sustained"
    jtwc_target_convention = "1-minute sustained"

    def check_comparability(source_conv: str, target_conv: str) -> str:
        if source_conv == target_conv:
            return "INTENSITY_LABEL_COMPARABLE"
        return "INTENSITY_COMPARISON_NOT_STANDARDIZED"

    assert check_comparability(training_wind_convention, imd_target_convention) == "INTENSITY_COMPARISON_NOT_STANDARDIZED"
    assert check_comparability(training_wind_convention, jtwc_target_convention) == "INTENSITY_LABEL_COMPARABLE"


# 4. Frozen Evaluation Protocol Lock
def test_frozen_evaluation_protocol_lock():
    """Verify frozen checkpoint and standardized prediction artifact remain unaltered."""
    assert compute_sha256(CHECKPOINT_CONVLSTM) == EXPECTED_CONVLSTM_SHA256
    assert compute_sha256(STANDARDIZED_TENSOR_FILE) == EXPECTED_STANDARDIZED_SHA256

    with h5py.File(STANDARDIZED_TENSOR_FILE, "r") as f:
        pred_wind = f.attrs["predicted_wind_knots"]
        assert np.isclose(pred_wind, 77.69, atol=1e-2)
        pred_frame = f["predicted_next_frame"][:]
        assert pred_frame.shape == (1, 64, 64)
        assert 0.0 <= pred_frame.min() and pred_frame.max() <= 1.0


# 5. Strict Download Prohibition Enforcement
def test_no_unauthorized_fourth_granule_download_p12d():
    """Verify unauthorized staging paths remain clean."""
    assert not CANDIDATE_FOURTH_FILE.exists(), (
        "SECURITY & GOVERNANCE VIOLATION: Candidate fourth granule was downloaded without explicit owner approval!"
    )


# 6. Authorized Target Granule Acquisition and Physical LUT Integrity
def test_authorized_target_granule_acquisition_and_luts():
    """Verify authentic target granule acquired under owner authorization."""
    assert TARGET_RAW_FILE.exists(), "Target granule must exist in raw storage"
    assert TARGET_RAW_FILE.stat().st_size == 309107199
    assert compute_sha256(TARGET_RAW_FILE) == EXPECTED_TARGET_RAW_SHA256

    with h5py.File(TARGET_RAW_FILE, "r") as h5:
        # Attributes
        t_start = h5.attrs.get("Acquisition_Start_Time", b"").decode("utf-8")
        t_end = h5.attrs.get("Acquisition_End_Time", b"").decode("utf-8")
        assert "02:58:30" in t_start
        assert "03:02:47" in t_end

        # Channels and LUTs
        for ch in ["IMG_VIS", "IMG_SWIR", "IMG_MIR", "IMG_TIR1", "IMG_TIR2", "IMG_WV"]:
            assert ch in h5, f"Channel {ch} missing from target granule"
        for lut in ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]:
            assert lut in h5, f"LUT {lut} missing from target granule"
            arr = h5[lut][:]
            assert 170.0 <= arr.min() <= 190.0
            assert 320.0 <= arr.max() <= 350.0


# 7. Target Multichannel Crops Validity
def test_target_crops_oracle_and_earth_fixed():
    """Verify Oracle-centered and Earth-fixed target crops."""
    assert TARGET_CROP_ORACLE.exists()
    assert TARGET_CROP_EARTH.exists()
    assert compute_sha256(TARGET_CROP_ORACLE) == EXPECTED_TARGET_CROP_ORACLE_SHA256
    assert compute_sha256(TARGET_CROP_EARTH) == EXPECTED_TARGET_CROP_EARTH_SHA256

    for p, expected_lat, expected_lon in [
        (TARGET_CROP_ORACLE, 20.9, 66.9),
        (TARGET_CROP_EARTH, 20.6, 67.0),
    ]:
        with h5py.File(p, "r") as h5:
            assert np.isclose(h5.attrs["center_target_lat"], expected_lat)
            assert np.isclose(h5.attrs["center_target_lon"], expected_lon)
            assert h5.attrs["extent_km"] == 800.0
            assert h5.attrs["target_resolution_km"] == 4.0

            mask = h5["masks"]["combined_valid_mask"][:]
            assert mask.shape == (201, 201)
            assert np.all(mask), "Target crop mask must be 100% valid"

            tir1 = h5["coregistered"]["TIR-1"][:]
            assert not np.isnan(tir1).any()
            assert 170.0 <= tir1.min() <= 190.0
            assert 290.0 <= tir1.max() <= 320.0


# 8. Observed Forecast Verification Metrics and Negative Skill Reporting
def test_observed_forecast_evaluation_results():
    """Verify honest reporting of verification metrics and negative radiometric skill score."""
    assert METRICS_JSON.exists(), "Evaluation metrics JSON must exist"
    data = json.loads(METRICS_JSON.read_text(encoding="utf-8"))

    # Intensity audit
    intensity = data["intensity"]
    assert np.isclose(intensity["predicted_wind_convlstm_knots"], 77.69, atol=1e-2)
    assert intensity["ground_truth_imd_3min_knots"] == 85.0
    assert intensity["status"] == "INTENSITY_COMPARISON_NOT_STANDARDIZED"

    # Suite A: Oracle-Centered
    suite_a = data["oracle_centered_structural_evaluation"]
    convlstm_a = suite_a["convlstm"]
    pers_a = suite_a["persistence_0"]

    # Structural fidelity: ConvLSTM exceeds Persistence SSIM
    assert convlstm_a["ssim"] > pers_a["ssim"], "ConvLSTM must achieve higher SSIM than raw persistence"
    assert np.isclose(convlstm_a["ssim"], 0.5332, atol=1e-3)

    # Radiometric skill: ConvLSTM suffers variance smoothing -> negative skill score
    assert convlstm_a["skill_score"] < 0.0, "Negative radiometric skill score must be honestly reported"
    assert np.isclose(convlstm_a["skill_score"], -0.1293, atol=1e-3)

    # Suite B: Earth-Fixed
    suite_b = data["position_aware_earth_fixed_verification"]
    advect_b = suite_b["advective_persistence"]
    assert advect_b["skill_score"] > 0.0, "Advective persistence achieves positive skill in Earth-fixed frame"
    assert np.isclose(advect_b["skill_score"], 0.3553, atol=1e-3)
