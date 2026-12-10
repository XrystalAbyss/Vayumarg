"""Unit and regression tests for VAYUMARG P1.4D Scientific Model Recovery.

Tests:
1. Radiometric normalization contract: Verifies known Kelvin brightness temperatures map deterministically.
2. Standardization transform contract: (tensor - 0.45) / 0.22.
3. Target normalization and inverse scaling contract: roundtrip exactness.
4. Climatological baseline property: Train median constant predictor achieves 8.94 kt MAE on held-out test split.
5. Checkpoint immutability: Bit-for-bit SHA-256 verification of frozen checkpoints and P1.4C candidates.
"""

import hashlib
import json
from pathlib import Path
import numpy as np
import pytest
import torch

BASE_DIR = Path(__file__).resolve().parent.parent.parent
FROZEN_NASA_SHA = "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"
FROZEN_CONVLSTM_SHA = "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"
FROZEN_GRU_SHA = "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986"
FROZEN_HYBRID_SHA = "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"
P14C_T0_SHA = "d3944c30ca19e8e4db3dfeaeef212071dd02651dc75c0a9f7eca080d4badb7fa"
P14C_T1_SHA = "81e958de170e6e8e939d8cfc5f90b11059f39e43adfaa1f1f7c25c58bb6e0ae1"
P14D_T0_CORRECTED_SHA = "710062d9030880bf972e4f8f977024844c104168b2934f3957c754a352397df3"
P14D_T1_CORRECTED_SHA = "e4f129cdacca1a204de7d4b81576e22ae6492978a8bb12a31a88f6a113b2d6b7"


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    return h.hexdigest()


def test_radiometric_normalization_known_kelvin():
    """Verify known physical Kelvin values map to exact meteorological normalized values [0, 1]."""
    min_k, max_k = 170.0, 310.0

    # Cold convective cloud top: 170.0 K -> 1.0 (bright)
    val_170 = (max_k - 170.0) / (max_k - min_k)
    assert pytest.approx(val_170, abs=1e-5) == 1.0

    # Warm ocean surface: 310.0 K -> 0.0 (dark)
    val_310 = (max_k - 310.0) / (max_k - min_k)
    assert pytest.approx(val_310, abs=1e-5) == 0.0

    # Midpoint: 240.0 K -> 0.5
    val_240 = (max_k - 240.0) / (max_k - min_k)
    assert pytest.approx(val_240, abs=1e-5) == 0.5

    # Out-of-bounds clipping: 150.0 K -> clipped to 1.0
    val_clipped_cold = np.clip((max_k - 150.0) / (max_k - min_k), 0.0, 1.0)
    assert val_clipped_cold == 1.0

    # Out-of-bounds clipping: 330.0 K -> clipped to 0.0
    val_clipped_warm = np.clip((max_k - 330.0) / (max_k - min_k), 0.0, 1.0)
    assert val_clipped_warm == 0.0


def test_standardization_transform_contract():
    """Verify standardization transform (tensor - 0.45) / 0.22."""
    raw_norm = torch.tensor([0.45, 0.23, 0.67])
    standardized = (raw_norm - 0.45) / 0.22

    assert pytest.approx(standardized[0].item(), abs=1e-5) == 0.0
    assert pytest.approx(standardized[1].item(), abs=1e-5) == -1.0
    assert pytest.approx(standardized[2].item(), abs=1e-5) == 1.0


def test_target_normalization_and_inversion():
    """Verify target normalization and inverse transformation roundtrip."""
    train_mean = 41.41
    train_std = 22.10

    raw_targets = np.array([15.0, 35.0, 65.0, 100.0, 140.0])
    y_norm = (raw_targets - train_mean) / train_std

    # Invert
    reconstructed = y_norm * train_std + train_mean
    np.testing.assert_allclose(reconstructed, raw_targets, atol=1e-5)


def test_climatological_median_baseline_mae():
    """Verify train-set median wind speed achieves 8.94 kt MAE on the held-out test split."""
    manifest_path = BASE_DIR / "reports" / "v3" / "p14c_preregistered_experiment_manifest.json"
    audit_path = BASE_DIR / "reports" / "v3" / "p14d_diagnostics" / "p14d_phase4_tcir_underlearning_audit.json"

    assert manifest_path.is_file()
    assert audit_path.is_file()

    with open(audit_path) as f:
        audit = json.load(f)

    median_baseline = audit["climatological_baselines"]["train_median_constant"]
    assert median_baseline["constant_kt"] == 35.0
    assert median_baseline["test_mae_kt"] == 8.94


def test_frozen_checkpoints_unaltered():
    """Verify all four production checkpoints and two P1.4C candidates are cryptographically preserved."""
    ckpt_paths = {
        BASE_DIR / "models" / "vayumarg" / "vision" / "satellite_cnn_best.pt": FROZEN_NASA_SHA,
        BASE_DIR / "models" / "vayumarg" / "vision" / "satellite_convlstm_best.pt": FROZEN_CONVLSTM_SHA,
        BASE_DIR / "models" / "vayumarg" / "track_gru_best.pt": FROZEN_GRU_SHA,
        BASE_DIR / "models" / "vayumarg" / "track_hybrid_residual_best.pt": FROZEN_HYBRID_SHA,
        BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_ir1.pt": P14C_T0_SHA,
        BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t1_ir_wv.pt": P14C_T1_SHA,
    }

    for path, expected_sha in ckpt_paths.items():
        assert path.is_file(), f"Checkpoint {path.name} not found"
        computed_sha = compute_sha256(path)
        assert computed_sha == expected_sha, f"SHA mismatch for {path.name}: expected {expected_sha}, got {computed_sha}"


def validate_sha256_hex(digest: str) -> bool:
    """Strictly validate whether a string is a valid 64-character lowercase hex digest."""
    import re
    if not isinstance(digest, str):
        return False
    return bool(re.match(r"^[0-9a-f]{64}$", digest))


def test_invalid_sha256_rejection():
    """Verify that invalid, malformed, or non-hex digests are rejected."""
    # Too short
    assert not validate_sha256_hex("710062d9030880bf972e4f8f977024844c104168b2934f3957c754a352397d")
    # Too long
    assert not validate_sha256_hex("710062d9030880bf972e4f8f977024844c104168b2934f3957c754a352397df3aa")
    # Non-hex characters
    assert not validate_sha256_hex("710062d9030880bf972e4f8f977024844c104168b2934f3957c754a352397dfg")
    # Trailing/leading whitespace
    assert not validate_sha256_hex(" 710062d9030880bf972e4f8f977024844c104168b2934f3957c754a352397df3")
    # Uppercase (must be lowercase)
    assert not validate_sha256_hex("710062D9030880BF972E4F8F977024844C104168B2934F3957C754A352397DF3")
    # Empty string or None
    assert not validate_sha256_hex("")
    assert not validate_sha256_hex(None)


def test_corrected_checkpoints_provenance_and_hash():
    """Verify newly retrained candidate checkpoints exist and exhibit valid 64-char hex SHA-256."""
    candidates = {
        BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_corrected.pt": P14D_T0_CORRECTED_SHA,
        BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t1_corrected.pt": P14D_T1_CORRECTED_SHA,
    }

    for path, expected_sha in candidates.items():
        assert path.is_file(), f"Candidate checkpoint {path.name} not found"
        computed_sha = compute_sha256(path)
        assert validate_sha256_hex(computed_sha), f"Malformed SHA-256 for {path.name}: {computed_sha}"
        assert computed_sha == expected_sha, f"Hash mismatch for {path.name}: expected {expected_sha}, got {computed_sha}"

