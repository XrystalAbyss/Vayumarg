"""Unit test suite for VAYUMARG P1.4 Multispectral Satellite Pipeline.

Verifies:
1. Channel validation and anti-channel-swapping guards.
2. Dataset loading and physically calibrated preprocessing across A0, A1, A2, A3 configurations.
3. Multispectral model architectures (modular and monolithic stems).
4. Forward pass, backward pass, and multi-task loss computation.
5. Checkpoint saving and reloading with architecture provenance metadata.
6. Error handling for channel mismatch and disallowed cross-sensor mapping.
"""

import json
from pathlib import Path
import tempfile
import pytest
import torch
import numpy as np
import h5py

from vayumarg.ml.vision.multispectral_dataset import (
    ABLATION_CONFIGS,
    CHANNEL_PHYSICAL_BOUNDS,
    DISALLOWED_SENSOR_MAPPINGS,
    INSATMultispectralDataset,
    validate_channel_selection,
)
from vayumarg.ml.vision.multispectral_models import (
    ModalitySpecificStem,
    MultispectralCycloneCNN,
)


@pytest.fixture
def sample_crop_metadata():
    """Locate authentic INSAT multichannel crops for testing."""
    crops_dir = Path(__file__).resolve().parent.parent.parent / "data" / "processed" / "satellite" / "crops"
    biparjoy_files = list(crops_dir.glob("BIPARJOY*MULTICHANNEL.h5"))
    if not biparjoy_files:
        pytest.skip("Authentic INSAT multichannel crops not available.")
    
    samples = []
    for f in biparjoy_files:
        samples.append({
            "sample_id": f.stem,
            "crop_path": str(f),
            "cyclone_name": "BIPARJOY",
            "canonical_sid": "2023160N12067",
            "observation_time_utc": "2023-06-12T17:58:00Z",
            "ground_truth_wind_kt": 85.0,
        })
    return samples


def test_channel_selection_validation():
    """Verify channel selection and anti-swapping guards."""
    assert validate_channel_selection(["TIR-1"]) == ["TIR-1"]
    assert validate_channel_selection(["tir-1", "wv"]) == ["TIR-1", "WV"]
    assert validate_channel_selection(["TIR-1", "TIR-2", "WV", "MIR"]) == ["TIR-1", "TIR-2", "WV", "MIR"]

    # Rejects invalid channel
    with pytest.raises(ValueError, match="Invalid satellite channel"):
        validate_channel_selection(["TIR-1", "VIS_REFLECTANCE"])

    # Rejects duplicate channels
    with pytest.raises(ValueError, match="Duplicate channel"):
        validate_channel_selection(["TIR-1", "TIR-1"])


def test_disallowed_cross_sensor_mappings():
    """Verify that disallowed sensor mappings are explicitly registered and explained."""
    assert ("TCIR_VIS", "INSAT_TIR2") in DISALLOWED_SENSOR_MAPPINGS
    assert ("TCIR_PMW", "INSAT_MIR") in DISALLOWED_SENSOR_MAPPINGS
    assert "0.65 µm" in DISALLOWED_SENSOR_MAPPINGS[("TCIR_VIS", "INSAT_TIR2")]


def test_multispectral_dataset_loading(sample_crop_metadata):
    """Test dataset creation and tensor extraction across all 4 ablations."""
    for ablation, expected_channels in ABLATION_CONFIGS.items():
        ds = INSATMultispectralDataset(
            samples=sample_crop_metadata,
            channels=ablation,
            target_size=128,
            augment=False,
            standardize=True,
        )
        assert len(ds) == len(sample_crop_metadata)
        item = ds[0]

        assert item["tensor"].shape == (len(expected_channels), 128, 128)
        assert item["valid_mask"].shape == (len(expected_channels), 128, 128)
        assert item["wind_kt"].item() == 85.0
        assert item["category_idx"].item() == 4  # VSCS (64-89 kt)
        assert item["channels"] == expected_channels


def test_multispectral_model_forward_pass():
    """Test forward pass of MultispectralCycloneCNN across A0, A1, A2, A3 configurations."""
    for ablation, channels in ABLATION_CONFIGS.items():
        model = MultispectralCycloneCNN(ablation_id=ablation, stem_type="modular")
        model.eval()

        batch_size = 2
        in_c = len(channels)
        dummy_x = torch.randn(batch_size, in_c, 128, 128)

        with torch.no_grad():
            wind_pred, cat_logits = model(dummy_x)

        assert wind_pred.shape == (batch_size, 1)
        assert cat_logits.shape == (batch_size, 6)

        # Check metadata
        meta = model.get_metadata()
        assert meta["ablation_id"] == ablation
        assert meta["in_channels"] == in_c
        assert meta["channels_used"] == channels


def test_multispectral_model_backward_and_loss():
    """Test loss computation and backward gradient flow through all stems and layers."""
    model = MultispectralCycloneCNN(ablation_id="A3", stem_type="modular")
    model.train()

    batch_size = 2
    dummy_x = torch.randn(batch_size, 4, 128, 128, requires_grad=True)
    target_wind = torch.tensor([75.0, 95.0])
    target_cat = torch.tensor([4, 5])

    wind_pred, cat_logits = model(dummy_x)
    loss_dict = model.compute_loss(wind_pred, cat_logits, target_wind, target_cat)

    assert "loss" in loss_dict
    assert "loss_regression" in loss_dict
    assert "loss_classification" in loss_dict

    total_loss = loss_dict["loss"]
    assert total_loss.item() > 0.0

    # Backpropagation
    total_loss.backward()

    # Verify gradients exist in all modality stems
    for i, stem in enumerate(model.stems):
        assert stem.conv1.weight.grad is not None, f"Stem {i} conv1 has no gradient"
        assert stem.conv1.weight.grad.abs().sum().item() > 0.0

    # Verify gradients in projector and heads
    assert model.regressor_head[-1].weight.grad is not None
    assert model.classifier_head[-1].weight.grad is not None


def test_multispectral_model_checkpoint_roundtrip():
    """Test checkpoint saving, state_dict integrity, and loading."""
    model = MultispectralCycloneCNN(ablation_id="A1", stem_type="modular")
    model.eval()
    meta = model.get_metadata()

    with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        torch.save({
            "model_state_dict": model.state_dict(),
            "metadata": meta,
        }, tmp_path)

        loaded_ckpt = torch.load(tmp_path, map_location="cpu")
        loaded_model = MultispectralCycloneCNN(ablation_id="A1", stem_type="modular")
        loaded_model.load_state_dict(loaded_ckpt["model_state_dict"])
        loaded_model.eval()

        dummy_x = torch.randn(1, 2, 128, 128)
        with torch.no_grad():
            orig_wind, orig_cat = model(dummy_x)
            load_wind, load_cat = loaded_model(dummy_x)

        torch.testing.assert_close(orig_wind, load_wind)
        torch.testing.assert_close(orig_cat, load_cat)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def test_multispectral_channel_mismatch_guard():
    """Verify that model raises explicit ValueError if input tensor channel count does not match."""
    model = MultispectralCycloneCNN(ablation_id="A1")  # Expects 2 channels
    wrong_input = torch.randn(1, 4, 128, 128)  # 4 channels provided

    with pytest.raises(ValueError, match="Model configured for 2 channels"):
        model(wrong_input)
