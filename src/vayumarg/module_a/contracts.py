"""Module A Contracts: Satellite Current-State Classification & Intensity.

Team: Ishhan, Ishika, Kirti.

Defines typed interfaces for satellite imagery inputs, current-state Dvorak
features, physical satellite analytics, current cyclone intensity classification outputs,
and standardized Module A inference service request/response contracts.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from vayumarg.contracts.enums import IMDCategory


class ModuleAInferenceStatus(StrEnum):
    """Operational status of Module A inference execution."""

    SUCCESS = "SUCCESS"
    INPUT_INCOMPATIBLE = "INPUT_INCOMPATIBLE"
    QUALITY_DEGRADED = "QUALITY_DEGRADED"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
    INFERENCE_FAILED = "INFERENCE_FAILED"


class InputQualityAssessment(BaseModel):
    """Detailed radiometric and physical quality checks on satellite input."""

    quality_passed: bool = True
    min_kelvin: float | None = None
    max_kelvin: float | None = None
    mean_kelvin: float | None = None
    is_clamped_lut_floor: bool = False  # ISRO 179.86 K saturation
    is_overland_dissipated: bool = False  # e.g., Cyclone Dana post-landfall
    missing_pixels_fraction: float = 0.0
    quality_notes: list[str] = Field(default_factory=list)


class ModuleAInferenceRequest(BaseModel):
    """Standardized input request contract for Module A present-state inference."""

    storm_id: str = Field(..., description="Storm identifier or name (e.g. 'BIPARJOY', 'AMPHAN')")
    observation_timestamp_utc: datetime | str = Field(..., description="Observation timestamp in UTC")
    asset_reference: str = Field(..., description="Path or URI to satellite asset (HDF5 crop, image file, or directory)")
    channel: str = Field(default="TIR-1", description="Satellite spectral channel to infer on (default TIR-1)")
    model_version: str = Field(default="v3.0.0-resnet18-ir", description="Requested model version")
    preprocessing_version: str = Field(default="v1.0.0-kelvin-norm-128", description="Requested preprocessing version")
    satellite_name: str | None = Field(default=None, description="Satellite platform (e.g., INSAT-3DR, INSAT-3DS)")
    center_coordinates: tuple[float, float] | None = Field(default=None, description="(latitude, longitude) center")


class ModuleAInferenceResponse(BaseModel):
    """Standardized output response contract produced by Module A."""

    status: ModuleAInferenceStatus
    storm_id: str
    observation_timestamp_utc: str
    model_checkpoint_id: str
    model_checkpoint_sha256: str | None = None
    model_architecture: str
    source_asset_path: str
    source_domain: str
    channel_used: str

    # Native intensity prediction (knots, 1-min sustained wind)
    native_wind_speed_knots: float | None = None
    native_wind_speed_kmh: float | None = None
    native_averaging_period: str = "1-minute maximum sustained surface wind at 10m elevation (NOAA/JTWC standard)"
    native_category_index: int | None = None
    native_category_name: str | None = None
    category_probabilities: dict[str, float] | None = None

    # Mapped IMD Category and Equivalent 3-minute Range
    imd_category_operational: str | None = None
    imd_wind_equivalent_range_knots: tuple[float, float] | None = None  # Harper et al. 2010 marine ratio [0.93, 0.95]
    imd_mapping_qualification: str = "NON_EQUIVALENT_AVERAGING_PERIOD"

    # Multi-head diagnostic consistency
    dual_head_agreement: bool | None = None
    dual_head_discrepancy_note: str | None = None

    # Radiometric input quality
    input_quality: InputQualityAssessment = Field(default_factory=InputQualityAssessment)

    # Runtime metadata
    inference_latency_ms: float | None = None
    scientific_disclaimer: str
    error_message: str | None = None


class SatelliteFeatureContract(BaseModel):
    """Satellite observation input contract for Module A."""

    source_asset_id: uuid.UUID
    satellite_name: str = Field(..., max_length=50)  # e.g., INSAT-3D, INSAT-3DR, Kalpana-1
    sensor_name: str = Field(..., max_length=50)  # e.g., IMAGER
    channel_name: str = Field(..., max_length=20)  # e.g., TIR1 (10.8 um), MIR (3.9 um), VIS
    acquisition_time_utc: datetime
    center_latitude: float = Field(..., ge=-90.0, le=90.0)
    center_longitude: float = Field(..., ge=-180.0, le=180.0)
    spatial_resolution_km: float = Field(..., gt=0)
    grid_shape: tuple[int, int] = (128, 128)
    array_storage_uri: str = Field(..., max_length=1024)
    array_sha256: str = Field(..., min_length=64, max_length=64)


class ModuleAIntensityEstimationOutput(BaseModel):
    """Output contract produced by Module A models."""

    estimation_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    storm_id: uuid.UUID
    satellite_feature_id: uuid.UUID
    reference_timestamp_utc: datetime
    estimated_wind_speed_knots: float = Field(..., ge=0.0, le=250.0)
    estimated_imd_category: IMDCategory
    confidence_interval_knots: tuple[float, float]
    dvorak_t_number: float | None = Field(default=None, ge=1.0, le=8.5)
    model_version: str = Field(..., max_length=50)
    generated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SatelliteCropSummaryContract(BaseModel):
    """Summary of an authentic verified multichannel satellite crop."""

    crop_id: str
    storm_name: str
    canonical_storm_sid: str
    season_year: int
    ocean_basin: str
    satellite: str
    sensor: str
    product_code: str
    crop_filename: str
    crop_sha256: str
    verification_status: str = "REAL_VERIFIED"
    acquisition_start_utc: str
    estimated_local_scan_time_utc: str
    scan_time_uncertainty: str
    extent_km: float = 800.0
    target_grid_spacing_km: float = 4.0
    center_latitude: float
    center_longitude: float
    available_channels: list[str]
    primary_imd_eligible: bool
    dana_ineligibility_notice: str | None = None


class CurrentStateLabelsContract(BaseModel):
    """Official historical track association and ground-truth intensity labels."""

    storm_name: str
    canonical_storm_sid: str
    acquisition_time_utc: str
    primary_imd_eligible: bool
    dana_ineligibility_notice: str | None = None
    primary_imd_wind_knots: float | None = None
    primary_imd_central_pressure_hpa: float | None = None
    primary_imd_category: str | None = None
    secondary_jtwc_wind_knots: float | None = None
    secondary_jtwc_pressure_hpa: float | None = None
    secondary_jtwc_category: str | None = None
    temporal_offset_minutes: float
    spatial_offset_km: float
    model_eligibility: dict[str, bool] = Field(default_factory=dict)
