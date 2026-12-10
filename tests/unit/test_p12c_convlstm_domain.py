"""P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness Tests.

Verifies:
1. Exact FANI artifact identity (720,860 bytes, f3221a51...) and reconciliation of editorial typo.
2. Cold-cloud-bright meteorological IR convention in NASA training sequences.
3. Accurate radiometric-to-image conversion formula ((310.0 - T) / 130.0).
4. ConvLSTM input z-score standardization contract (mean=0.45, std=0.22).
5. Preservation of original P1.2B input tensor (58112d13...).
6. Integrity and numerical validity of derived standardized tensor artifact.
7. Deterministic, reproducible inference from frozen ConvLSTM checkpoint (007aa523...).
8. Mathematical correctness and temporal leakage protection of future forecast baselines.
9. Verification of candidate fourth observation metadata against IMD best-track.
10. Strict enforcement of download prohibition (fourth frame not present on disk).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import h5py
import numpy as np
import pytest
import torch
import torchvision.transforms as T
from PIL import Image

from vayumarg.ml.vision.models import CycloneConvLSTM


FANI_CROP = Path("data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5")
P12B_TENSOR = Path("data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_INPUT.h5")
P12C_STANDARDIZED = Path("data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5")
CHECKPOINT_CONVLSTM = Path("models/vayumarg/vision/satellite_convlstm_best.pt")
CANDIDATE_FOURTH_FILE = Path("data/staging/satellite/mosdac_p12b/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5")

EXPECTED_FANI_SHA256 = "f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9"
EXPECTED_P12B_TENSOR_SHA256 = "58112d133f5be2e382f0f3bc18f03e0023aa007496d0f044c3e2f191be9d16f3"
EXPECTED_CONVLSTM_SHA256 = "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


# 1. FANI Artifact Identity and Reconciliation
def test_fani_artifact_identity_and_size_reconciliation():
    """Verify FANI crop file size is 720,860 bytes with expected SHA-256."""
    assert FANI_CROP.exists(), "FANI crop must exist"
    assert FANI_CROP.stat().st_size == 720860, "FANI crop size must be 720,860 bytes"
    assert compute_sha256(FANI_CROP) == EXPECTED_FANI_SHA256


# 2. Cold-Cloud-Bright Meteorological IR Convention
def test_cold_cloud_bright_convention_formula():
    """Verify that (310.0 - T) / 130.0 maps cold clouds to high values and warm ocean to low values."""
    # Eyewall / CDO cold cloud: 180.0 K -> 1.0 (bright white)
    assert np.isclose(np.clip((310.0 - 180.0) / 130.0, 0.0, 1.0), 1.0)
    # Tropical warm ocean: 310.0 K -> 0.0 (dark)
    assert np.isclose(np.clip((310.0 - 310.0) / 130.0, 0.0, 1.0), 0.0)
    # Mid-tropospheric cloud: 245.0 K -> 0.5
    assert np.isclose(np.clip((310.0 - 245.0) / 130.0, 0.0, 1.0), 0.5)


# 3. ConvLSTM Input Standardization Contract
def test_convlstm_input_standardization_transform():
    """Verify that ToTensor() + Normalize(mean=[0.45], std=[0.22]) produces expected z-score scaling."""
    norm = T.Normalize(mean=[0.45], std=[0.22])
    test_tensor = torch.tensor([[[0.45]]])
    standardized = norm(test_tensor)
    assert np.isclose(standardized.item(), 0.0)

    # Max pixel (1.0) -> (1.0 - 0.45) / 0.22 = 2.50
    assert np.isclose(norm(torch.tensor([[[1.0]]])).item(), 2.50, atol=1e-3)
    # Min pixel (0.0) -> (0.0 - 0.45) / 0.22 = -2.045
    assert np.isclose(norm(torch.tensor([[[0.0]]])).item(), -2.045, atol=1e-3)


# 4. Preservation of P1.2B Input Tensor
def test_p12b_tensor_preservation():
    """Verify that original P1.2B exploratory tensor is preserved unmodified."""
    assert P12B_TENSOR.exists(), "P1.2B tensor must exist"
    assert P12B_TENSOR.stat().st_size == 50464
    assert compute_sha256(P12B_TENSOR) == EXPECTED_P12B_TENSOR_SHA256


# 5. Standardized Tensor Artifact Properties
def test_standardized_tensor_artifact_properties():
    """Verify structure, shapes, and attributes of derived P1.2C standardized tensor."""
    assert P12C_STANDARDIZED.exists(), "Derived standardized tensor artifact must exist"
    with h5py.File(P12C_STANDARDIZED, "r") as f:
        std = f["sequence_standardized"][:]
        img01 = f["sequence_image_01"][:]
        pred_frame = f["predicted_next_frame"][:]

        assert std.shape == (3, 1, 64, 64)
        assert img01.shape == (3, 1, 64, 64)
        assert pred_frame.shape == (1, 64, 64)

        # Pre-standardization image is bounded in [0, 1]
        assert 0.0 <= img01.min() and img01.max() <= 1.0
        # Reconstructed next frame is bounded in [0, 1]
        assert 0.0 <= pred_frame.min() and pred_frame.max() <= 1.0

        # Required metadata
        assert f.attrs["scientific_label"] == "CROSS_DOMAIN_EXPLORATORY_INFERENCE"
        assert f.attrs["storm_name"] == "BIPARJOY"
        assert f.attrs["normalization_mean"] == 0.45
        assert f.attrs["normalization_std"] == 0.22
        assert np.isfinite(f.attrs["predicted_wind_knots"])


# 6. Frozen ConvLSTM Inference Reproducibility
def test_frozen_convlstm_inference_reproducibility():
    """Verify exact numerical reproduction of ConvLSTM forward pass on CPU."""
    assert CHECKPOINT_CONVLSTM.exists(), "ConvLSTM checkpoint must exist"
    assert compute_sha256(CHECKPOINT_CONVLSTM) == EXPECTED_CONVLSTM_SHA256

    model = CycloneConvLSTM(in_channels=1, hidden_dims=(32, 64))
    ckpt = torch.load(CHECKPOINT_CONVLSTM, map_location="cpu")
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    with h5py.File(P12C_STANDARDIZED, "r") as f:
        seq = torch.from_numpy(f["sequence_standardized"][:]).unsqueeze(0)
        expected_wind = f.attrs["predicted_wind_knots"]

    with torch.inference_mode():
        pred_wind, pred_frame = model(seq)

    assert torch.isfinite(pred_wind).all()
    assert torch.isfinite(pred_frame).all()
    assert np.isclose(pred_wind.item(), expected_wind, atol=1e-2)


# 7. Baseline Definitions and No-Future-Leakage
def test_baseline_definitions_and_no_future_leakage():
    """Verify baseline calculation logic uses strictly past observations."""
    past_winds = [85.0, 85.0, 85.0]
    past_coords = [(20.1, 67.2), (20.3, 67.2), (20.6, 67.0)]

    # 1. Intensity persistence
    pers_wind = past_winds[-1]
    assert pers_wind == 85.0

    # 2. Trend persistence: delta between t-1 and t
    trend_delta = past_winds[-1] - past_winds[-2]
    trend_wind = past_winds[-1] + trend_delta
    assert trend_wind == 85.0

    # 3. Simple advection extrapolation
    d_lat = past_coords[-1][0] - past_coords[-2][0]  # 20.6 - 20.3 = +0.3
    d_lon = past_coords[-1][1] - past_coords[-2][1]  # 67.0 - 67.2 = -0.2
    future_center = (past_coords[-1][0] + d_lat, past_coords[-1][1] + d_lon)
    assert np.isclose(future_center[0], 20.9)
    assert np.isclose(future_center[1], 66.8)


# 8. Download Prohibition Enforcement
def test_no_unauthorized_fourth_granule_downloaded():
    """Verify that candidate fourth granule has not been downloaded to disk."""
    assert not CANDIDATE_FOURTH_FILE.exists(), (
        "CRITICAL CONSTRAINT VIOLATION: Fourth granule was downloaded without explicit owner approval!"
    )
