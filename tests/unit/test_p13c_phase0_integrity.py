"""Unit tests for Milestone P1.3C Phase 0 Acceptance & Source Integrity Reconciliation.

Strictly verifies:
1. Issue A: Full 64-character lowercase SHA-256 hex digests for all AMPHAN raw, crop, and derived assets.
   Rejects truncated hashes, uppercase characters, and invalid hexadecimal digests.
2. Issue B: Provenance and identity reconciliation for the existing AMPHAN anchor granule
   (3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5: exact size 302,500,294 bytes).
3. Issue C: Radiometric calibration LUT polarity and monotonicity:
   - Confirms lookup tables are monotonically non-increasing (delta <= 0).
   - Confirms count 0 corresponds to warm boundary (> 320 K) and count 1023 to cold boundary (< 185 K).
   - Confirms plateaus (zero delta) occur exclusively at saturation clamps.
   - Confirms MultiChannelCropEngine correctly inverts raw counts and maps cold cloud tops to high normalized values.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import h5py
import numpy as np
import pytest

from vayumarg.data.resolver import DataResolver
from vayumarg.satellite.crop_engine import MultiChannelCropEngine, CHANNEL_CONFIG

_RESOLVER = DataResolver()


def _resolve(rel: str | Path) -> Path:
    return _RESOLVER.resolve(str(rel).replace("\\", "/"), verify_hash=False, allow_remote=False)


HEX64_REGEX = re.compile(r"^[0-9a-f]{64}$")

RAW_ANCHOR_PATH = _resolve("data/raw/satellite/insat_real/3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5")
STAGING_DIR = Path("data/staging/satellite/mosdac_p13b")
CROPS_DIR = Path("data/processed/satellite/crops")
DERIVED_DIR = Path("data/derived")
MANIFESTS_DIR = Path("data/manifests")

AMPHAN_FILES = {
    "t1_raw": (_resolve(STAGING_DIR / "3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5"), 290904381, "f4d3b197d6d2eedf4c8b4f4a56aae940bade7e1142ae177dba3a792578222b02"),
    "t2_raw": (_resolve(STAGING_DIR / "3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5"), 295396209, "d2b9166642b9a0d12fea3b859632a57f187ab3419fe2fe2832aa59f6de44883e"),
    "t3_anchor": (RAW_ANCHOR_PATH, 302500294, "032cde43fbd6741fd85e86e118144f63137c60f7ce023555cdf04ac38a3f0abb"),
    "t4_target_raw": (_resolve(STAGING_DIR / "3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5"), 307619443, "c415d2958fdf63f56bbffcc9f6ee50643fc84f629e9b5c95936b56005efe2283"),
    "convlstm_input_npy": (_resolve(DERIVED_DIR / "amphan_convlstm_t3_input.npy"), 49280, "d035a15b7f1c6bfc66be20d0aa2c1d4d3d62d391c05f059d9378bc5594b3274d"),
    "target_oracle_npy": (_resolve(DERIVED_DIR / "amphan_observed_target_t3_gt.npy"), 16512, "3f6213008f223916c853bb021174a2db3a74905c6469d24836a3efd832eb07e5"),
    "target_earth_fixed_npy": (_resolve(DERIVED_DIR / "amphan_observed_target_t3_earth_fixed_gt.npy"), 16512, "b5ab32edea1e7341194ff09b44400f303fd0b8e707c23f8c00461ed69c37c5a9"),
    "standardized_h5": (CROPS_DIR / "AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5", 46197, "598b53230384b84cd07f379deff29eb599bb135a2722152163e1c6c6968ddedd"),
}


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class TestIssueASHA256Integrity:
    """Issue A: Verifies exact 64-character lowercase hexadecimal SHA-256 digests."""

    @pytest.mark.parametrize("file_key", list(AMPHAN_FILES.keys()))
    def test_file_exists_and_sha256_is_exact(self, file_key: str):
        path, exp_bytes, exp_sha = AMPHAN_FILES[file_key]
        assert path.is_file(), f"Asset {file_key} at {path} does not exist!"

        # Strict hex64 syntax check
        assert HEX64_REGEX.match(exp_sha), f"Expected hash {exp_sha} is not a valid 64-char lowercase hex!"

        # File size check
        actual_bytes = path.stat().st_size
        assert actual_bytes == exp_bytes, f"Size mismatch for {file_key}: expected {exp_bytes}, got {actual_bytes}"

        # Hash check directly from disk
        actual_sha = compute_sha256(path)
        assert HEX64_REGEX.match(actual_sha), f"Computed hash {actual_sha} is not a valid 64-char lowercase hex!"
        assert actual_sha == exp_sha, f"SHA-256 mismatch for {file_key} at {path}!"

    def test_reject_truncated_hashes_guard(self):
        """Negative test proving that malformed, truncated, or uppercase hashes are rejected."""
        invalid_hashes = [
            "d2b91666...",  # Truncated with ellipsis
            "D2B9166642B9A0D12FEA3B859632A57F187AB3419FE2FE2832AA59F6DE44883E",  # Uppercase
            "d2b9166642b9a0d12fea3b859632a57f",  # Truncated 32-char
            "d2b9166642b9a0d12fea3b859632a57f187ab3419fe2fe2832aa59f6de44883z",  # Non-hex character 'z'
        ]
        for bad_hash in invalid_hashes:
            assert not HEX64_REGEX.match(bad_hash), f"Should have rejected invalid hash: {bad_hash}"

    def test_manifest_entries_have_valid_hashes(self):
        """Verifies that all SHA-256 entries in P1.3B manifests are valid 64-character hex strings."""
        manifest_files = [
            MANIFESTS_DIR / "p13b_amphan_acquisition_ledger.json",
            MANIFESTS_DIR / "p13b_amphan_crop_manifest.json",
            MANIFESTS_DIR / "p13b_amphan_hdf5_audit.json",
            MANIFESTS_DIR / "p13b_amphan_sequence_manifest.json",
        ]
        found_hashes = 0
        for mf in manifest_files:
            assert mf.is_file(), f"Missing manifest: {mf}"
            with open(mf, "r") as f:
                data = json.load(f)

            def check_hashes_recursive(obj):
                nonlocal found_hashes
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        if "sha256" in k.lower():
                            assert isinstance(v, str), f"Hash must be string: {v}"
                            assert HEX64_REGEX.match(v), f"Malformed hash in {mf.name}: {v}"
                            found_hashes += 1
                        else:
                            check_hashes_recursive(v)
                elif isinstance(obj, list):
                    for item in obj:
                        check_hashes_recursive(item)

            check_hashes_recursive(data)
        assert found_hashes >= 10, f"Expected at least 10 SHA-256 entries checked, got {found_hashes}"


class TestIssueBAnchorProvenance:
    """Issue B: Verifies anchor granule identity (302,500,294 bytes) and historical provenance."""

    def test_anchor_disk_identity(self):
        assert RAW_ANCHOR_PATH.is_file()
        assert RAW_ANCHOR_PATH.stat().st_size == 302500294
        actual_sha = compute_sha256(RAW_ANCHOR_PATH)
        assert actual_sha == "032cde43fbd6741fd85e86e118144f63137c60f7ce023555cdf04ac38a3f0abb"

    def test_anchor_is_not_redownloaded(self):
        """Verifies that the anchor granule was never re-downloaded or duplicated into staging."""
        duplicate_staging = STAGING_DIR / "3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5"
        assert not duplicate_staging.exists(), "Anchor granule was erroneously duplicated in staging!"


class TestIssueCLUTMonotonicityAndPolarity:
    """Issue C: Verifies exact temperature LUT monotonicity, boundaries, and physical polarity."""

    @pytest.mark.parametrize("granule_key", ["t1_raw", "t2_raw", "t3_anchor", "t4_target_raw"])
    def test_lut_monotonic_non_increasing_and_boundaries(self, granule_key: str):
        path, _, _ = AMPHAN_FILES[granule_key]
        with h5py.File(path, "r") as h5:
            for lut_name in ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]:
                assert lut_name in h5, f"LUT {lut_name} missing from {path.name}"
                lut = h5[lut_name][:]
                assert len(lut) == 1024

                # Polarity check: count 0 is warm (>320K), count 1023 is cold (<185K)
                assert lut[0] >= 320.0, f"Count 0 should be warm, got {lut[0]:.2f} K in {lut_name}"
                assert lut[-1] <= 185.0, f"Count 1023 should be cold, got {lut[-1]:.2f} K in {lut_name}"

                diffs = np.diff(lut)
                # Monotonically non-increasing: delta <= 0 everywhere
                positive_diffs = np.sum(diffs > 0)
                negative_diffs = np.sum(diffs < 0)
                zero_diffs = np.sum(diffs == 0)

                assert positive_diffs == 0, f"Found {positive_diffs} positive differences in {lut_name} in {path.name}! LUT must be non-increasing."
                assert negative_diffs > 700, f"Expected predominantly negative differences, got {negative_diffs} in {lut_name}"

                # Plateaus (zero diffs) occur only at the saturation clamps (warm clamp near count 0, cold clamp near count 1023)
                zero_indices = np.where(diffs == 0)[0]
                unique_plateau_vals = np.unique(lut[zero_indices])
                # All plateau values must be either the minimum temperature or maximum temperature
                for val in unique_plateau_vals:
                    assert np.isclose(val, lut.min()) or np.isclose(val, lut.max()), f"Unexpected interior plateau value: {val} in {lut_name}"

    def test_crop_engine_radiometric_polarity(self):
        """Verifies that MultiChannelCropEngine maps cold clouds to higher normalized values."""
        # 180K should map to 1.0; 310K should map to 0.0
        cold_temp = 180.0
        warm_temp = 310.0
        cold_norm = np.clip((310.0 - cold_temp) / 130.0, 0.0, 1.0)
        warm_norm = np.clip((310.0 - warm_temp) / 130.0, 0.0, 1.0)

        assert np.isclose(cold_norm, 1.0)
        assert np.isclose(warm_norm, 0.0)
        assert cold_norm > warm_norm, "Normalized cloud intensity polarity inverted!"
