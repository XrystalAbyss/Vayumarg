"""Unit Tests for Module A Satellite Classification & Intensity Estimation.

Team: Ishhan, Ishika, Kirti.

Tests:
1. Module A service initialization and cryptographic checksum validation.
2. Deterministic execution and reproducibility on authentic INSAT crops.
3. Multi-head output structure and dual-head discrepancy reporting.
4. Harper et al. (2010) marine turbulence conversion range calculation.
5. Input radiometric quality assessment and ISRO LUT floor detection.
6. Overland cyclone decay flagging (e.g. Cyclone Dana).
7. Negative tests: invalid sensor channels and missing asset references.
8. Checkpoint failure / unavailable state handling.
9. Pydantic request and response contract validation.
"""

from pathlib import Path

import pytest
import torch

from vayumarg.module_a import (
    ModuleAInferenceRequest,
    ModuleAInferenceResponse,
    ModuleAInferenceService,
    ModuleAInferenceStatus,
    predict_current_intensity,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CROPS_DIR = PROJECT_ROOT / "data" / "processed" / "satellite" / "crops"
BIPARJOY_T3_CROP = CROPS_DIR / "BIPARJOY_20230612_2358_MULTICHANNEL.h5"
AMPHAN_T3_CROP = CROPS_DIR / "AMPHAN_20200519_2358_MULTICHANNEL.h5"
DANA_CROP = CROPS_DIR / "DANA_20241025_2330_MULTICHANNEL.h5"


@pytest.fixture(scope="module")
def module_a_service() -> ModuleAInferenceService:
    """Fixture providing initialized Module A service."""
    return ModuleAInferenceService()


def test_module_a_service_initialization(module_a_service: ModuleAInferenceService):
    """Test that Module A service initializes, verifies SHA-256, and is ready."""
    assert module_a_service.is_ready is True
    assert module_a_service.checkpoint_path.is_file()
    assert module_a_service._checkpoint_sha256 == "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"


def test_deterministic_biparjoy_t3_inference(module_a_service: ModuleAInferenceService):
    """Test deterministic present-state inference on authentic Biparjoy T3 observation."""
    if not BIPARJOY_T3_CROP.is_file():
        pytest.skip("Biparjoy T3 crop not found on disk")

    req = ModuleAInferenceRequest(
        storm_id="BIPARJOY",
        observation_timestamp_utc="2023-06-12T23:58:00Z",
        asset_reference=str(BIPARJOY_T3_CROP),
        channel="TIR-1",
    )

    res1 = module_a_service.run_inference(req)
    res2 = module_a_service.run_inference(req)

    # Status & Metadata
    assert res1.status == ModuleAInferenceStatus.SUCCESS
    assert res1.storm_id == "BIPARJOY"
    assert res1.model_checkpoint_id == "satellite_cnn_best"
    assert res1.channel_used == "TIR-1"

    # Numerical determinism
    assert res1.native_wind_speed_knots == res2.native_wind_speed_knots
    assert res1.native_wind_speed_knots == 80.3
    assert res1.native_category_index == 5
    assert res1.native_category_name == "Extremely Severe / Super Cyclone (>=90 kt)"

    # Probabilities
    assert res1.category_probabilities is not None
    assert len(res1.category_probabilities) == 6
    assert abs(sum(res1.category_probabilities.values()) - 1.0) < 1e-3


def test_dual_head_discrepancy_reporting(module_a_service: ModuleAInferenceService):
    """Test that dual-head discrepancy between regression and classification heads is detected."""
    if not BIPARJOY_T3_CROP.is_file():
        pytest.skip("Biparjoy T3 crop not found on disk")

    req = ModuleAInferenceRequest(
        storm_id="BIPARJOY",
        observation_timestamp_utc="2023-06-12T23:58:00Z",
        asset_reference=str(BIPARJOY_T3_CROP),
        channel="TIR-1",
    )
    res = module_a_service.run_inference(req)

    # 80.3 kt implies Bin 4 (64-89 kt), while classifier predicted Bin 5 (>=90 kt)
    assert res.dual_head_agreement is False
    assert res.dual_head_discrepancy_note is not None
    assert "Dual-head discrepancy" in res.dual_head_discrepancy_note


def test_harper_marine_turbulence_bounds(module_a_service: ModuleAInferenceService):
    """Gate 4 (E2.2): Verify 0.93/0.95 scalar 1-min->3-min conversion is removed/quarantined."""
    if not BIPARJOY_T3_CROP.is_file():
        pytest.skip("Biparjoy T3 crop not found on disk")

    req = ModuleAInferenceRequest(
        storm_id="BIPARJOY",
        observation_timestamp_utc="2023-06-12T23:58:00Z",
        asset_reference=str(BIPARJOY_T3_CROP),
        channel="TIR-1",
    )
    res = module_a_service.run_inference(req)

    assert res.imd_wind_equivalent_range_knots is None
    assert "NOT_COMPARABLE" in res.imd_category_operational


def test_radiometric_lut_floor_clamping(module_a_service: ModuleAInferenceService):
    """Test detection and flagging of ISRO LUT 179.86 K floor clamping."""
    if not AMPHAN_T3_CROP.is_file():
        pytest.skip("Amphan T3 crop not found on disk")

    req = ModuleAInferenceRequest(
        storm_id="AMPHAN",
        observation_timestamp_utc="2020-05-19T23:58:00Z",
        asset_reference=str(AMPHAN_T3_CROP),
        channel="TIR-1",
    )
    res = module_a_service.run_inference(req)

    assert res.status == ModuleAInferenceStatus.SUCCESS
    assert res.input_quality.is_clamped_lut_floor is True
    assert res.input_quality.min_kelvin <= 180.0
    assert any("ISRO LUT" in note for note in res.input_quality.quality_notes)


def test_overland_dissipation_flagging(module_a_service: ModuleAInferenceService):
    """Test that overland-dissipated systems (Dana) are flagged as QUALITY_DEGRADED."""
    if not DANA_CROP.is_file():
        pytest.skip("Dana crop not found on disk")

    req = ModuleAInferenceRequest(
        storm_id="DANA",
        observation_timestamp_utc="2024-10-25T23:30:00Z",
        asset_reference=str(DANA_CROP),
        channel="TIR-1",
    )
    res = module_a_service.run_inference(req)

    assert res.status == ModuleAInferenceStatus.QUALITY_DEGRADED
    assert res.input_quality.is_overland_dissipated is True
    assert any("dissipated overland" in note for note in res.input_quality.quality_notes)


def test_incompatible_channel_error(module_a_service: ModuleAInferenceService):
    """Test graceful failure when requesting an unavailable spectral channel."""
    if not BIPARJOY_T3_CROP.is_file():
        pytest.skip("Biparjoy T3 crop not found on disk")

    req = ModuleAInferenceRequest(
        storm_id="BIPARJOY",
        observation_timestamp_utc="2023-06-12T23:58:00Z",
        asset_reference=str(BIPARJOY_T3_CROP),
        channel="MICROWAVE_89GHZ",
    )
    res = module_a_service.run_inference(req)

    assert res.status == ModuleAInferenceStatus.INPUT_INCOMPATIBLE
    assert res.native_wind_speed_knots is None
    assert "Channel 'MICROWAVE_89GHZ' not found" in str(res.error_message)


def test_missing_asset_file_error(module_a_service: ModuleAInferenceService):
    """Test graceful failure when the satellite asset path does not exist."""
    req = ModuleAInferenceRequest(
        storm_id="BIPARJOY",
        observation_timestamp_utc="2023-06-12T23:58:00Z",
        asset_reference="data/processed/satellite/crops/DOES_NOT_EXIST_CYCLONE.h5",
        channel="TIR-1",
    )
    res = module_a_service.run_inference(req)

    assert res.status == ModuleAInferenceStatus.INPUT_INCOMPATIBLE
    assert res.native_wind_speed_knots is None
    assert "Could not locate asset" in str(res.error_message)


def test_corrupted_checkpoint_service_state(tmp_path: Path):
    """Test that a service pointing to a corrupted or missing checkpoint gracefully enters MODEL_UNAVAILABLE."""
    fake_ckpt = tmp_path / "fake_model.pt"
    fake_ckpt.write_bytes(b"corrupted weights header")

    service = ModuleAInferenceService(checkpoint_path=fake_ckpt, verify_checksum=True)
    assert service.is_ready is False

    req = ModuleAInferenceRequest(
        storm_id="BIPARJOY",
        observation_timestamp_utc="2023-06-12T23:58:00Z",
        asset_reference=str(BIPARJOY_T3_CROP),
        channel="TIR-1",
    )
    res = service.run_inference(req)

    assert res.status == ModuleAInferenceStatus.MODEL_UNAVAILABLE
    assert "Checksum" in str(res.error_message) or "mismatch" in str(res.error_message)


def test_functional_predict_current_intensity():
    """Test the module-level predict_current_intensity entrypoint."""
    if not BIPARJOY_T3_CROP.is_file():
        pytest.skip("Biparjoy T3 crop not found on disk")

    raw_dict = {
        "storm_id": "BIPARJOY",
        "observation_timestamp_utc": "2023-06-12T23:58:00Z",
        "asset_reference": str(BIPARJOY_T3_CROP),
        "channel": "TIR-1",
    }
    res = predict_current_intensity(raw_dict)
    assert isinstance(res, ModuleAInferenceResponse)
    assert res.status == ModuleAInferenceStatus.SUCCESS
    assert res.native_wind_speed_knots == 80.3
