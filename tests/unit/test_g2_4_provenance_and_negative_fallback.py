"""Targeted Unit Tests for Milestone G2.4:

Model Training Provenance, Checkpoint Forensics & Negative Fallback.
"""

import hashlib
import json
from pathlib import Path
import pytest
import torch
from fastapi.testclient import TestClient

from vayumarg.api.server import app
from vayumarg.ml.registry import MLInferenceState, TRUSTED_CHECKSUMS, get_model_registry
from vayumarg.ml.track.dataset import load_ibtracs_storms, split_storm_disjoint
from vayumarg.ml.track.inference import TrackInferenceEngine
from vayumarg.ml.vision.inference import SatelliteInferenceEngine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models" / "vayumarg"


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def test_four_checkpoints_cryptographic_hashes():
    """Verify that all four production checkpoints exist and match authoritative digests."""
    checkpoints = {
        "satellite_cnn": MODELS_DIR / "vision" / "satellite_cnn_best.pt",
        "satellite_convlstm": MODELS_DIR / "vision" / "satellite_convlstm_best.pt",
        "track_gru": MODELS_DIR / "track_gru_best.pt",
        "track_hybrid_residual": MODELS_DIR / "track_hybrid_residual_best.pt",
    }

    expected_hashes = {
        "satellite_cnn": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
        "satellite_convlstm": "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d",
        "track_gru": "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986",
        "track_hybrid_residual": "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0",
    }

    for name, path in checkpoints.items():
        assert path.exists(), f"Missing checkpoint: {name} at {path}"
        actual = sha256_file(path)
        assert actual == expected_hashes[name], f"Hash mismatch for {name}: {actual} != {expected_hashes[name]}"


def test_deterministic_execution_parity_vision():
    """Verify that repeated evaluation of the satellite CNN produces exact bit-for-bit parity."""
    engine = SatelliteInferenceEngine()
    res1 = engine.evaluate_insat_crop("BIPARJOY", channel="TIR-1")
    res2 = engine.evaluate_insat_crop("BIPARJOY", channel="TIR-1")

    assert res1["predicted_max_sustained_wind_knots"] == res2["predicted_max_sustained_wind_knots"]
    assert res1["predicted_category_label"] == res2["predicted_category_label"]
    assert res1["domain_transfer_disclaimer"] is not None


def test_deterministic_execution_parity_track():
    """Verify that repeated TrackInferenceEngine runs produce exact bit-for-bit parity."""
    engine = TrackInferenceEngine()
    fixes = [
        {"lat": 15.0 + i * 0.2, "lon": 68.0 + i * 0.1, "wind_kt": 60.0 + i * 2}
        for i in range(8)
    ]
    res1 = engine.predict(fixes)
    res2 = engine.predict(fixes)

    h1 = res1["forecasts"][0]["hybrid_predicted"]["latitude"]
    h2 = res2["forecasts"][0]["hybrid_predicted"]["latitude"]
    assert h1 == h2


def test_negative_fallback_missing_checkpoint():
    """Verify that when a checkpoint is missing, the engine signals unavailable rather than faking."""
    fake_path = MODELS_DIR / "non_existent_model_checkpoint.pt"
    engine = TrackInferenceEngine(checkpoint_path=fake_path)
    assert engine.is_ready() is False

    sample_fixes = [
        {"lat": 15.0 + i * 0.2, "lon": 68.0 + i * 0.1, "wind_kt": 60.0 + i * 2}
        for i in range(8)
    ]
    with pytest.raises(RuntimeError) as exc_info:
        engine.predict(sample_fixes)
    assert "not loaded" in str(exc_info.value).lower()


def test_data_leakage_and_storm_partition_isolation():
    """Verify storm partition memberships and document train/val/test assignments."""
    csv_path = PROJECT_ROOT / "data" / "raw" / "ibtracs_ni_v04r01.csv"
    if not csv_path.exists():
        csv_path = (Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "ibtracs_ni_v04r01.csv")

    storms = load_ibtracs_storms(csv_path, min_year=1980)
    train, val, test = split_storm_disjoint(storms, seed=42)

    # Disjointness check
    train_sids = set(train.keys())
    val_sids = set(val.keys())
    test_sids = set(test.keys())
    assert len(train_sids.intersection(val_sids)) == 0
    assert len(train_sids.intersection(test_sids)) == 0
    assert len(val_sids.intersection(test_sids)) == 0

    # Specific cyclone partition checks
    def get_partition(target_name: str) -> str:
        for s in train.values():
            if target_name in str(s.get("name", "")).upper():
                return "TRAIN"
        for s in val.values():
            if target_name in str(s.get("name", "")).upper():
                return "VAL"
        for s in test.values():
            if target_name in str(s.get("name", "")).upper():
                return "TEST"
        return "UNKNOWN"

    assert get_partition("AMPHAN") == "TRAIN"
    assert get_partition("BIPARJOY") == "VAL"
    assert get_partition("FANI") == "TEST"


def test_hybrid_wind_head_untrained_status():
    """Verify that the hybrid model's neural wind head was omitted from training loss."""
    hybrid_script = (PROJECT_ROOT / "scripts" / "ml" / "train_hybrid_track_gru.py").read_text(encoding="utf-8")
    assert "loss = criterion_res(outputs[\"residual_km\"], res_target)" in hybrid_script
    assert "outputs[\"future_wind_kt\"]" not in hybrid_script.split("loss =")[1].split("loss.backward()")[0]
