"""Module A Inference Service: Satellite Cyclone Intensity & Classification.

Team: Ishhan, Ishika, Kirti.

Provides the callable Module A inference pipeline for present-state cyclone
intensity estimation and category classification from authentic satellite observations.
"""

import hashlib
import io
import logging
import math
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import torch
import torchvision.transforms as T
from PIL import Image

from vayumarg.ml.vision.dataset import CATEGORY_NAMES, wind_to_category_index
from vayumarg.ml.vision.models import CycloneCNNRegressor
from vayumarg.module_a.contracts import (
    InputQualityAssessment,
    ModuleAInferenceRequest,
    ModuleAInferenceResponse,
    ModuleAInferenceStatus,
)

logger = logging.getLogger("vayumarg.module_a.service")

# Resolve project root dynamically
_CURRENT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _CURRENT_DIR.parent.parent.parent
_DEFAULT_MODELS_DIR = _PROJECT_ROOT / "models" / "vayumarg" / "vision"
_DEFAULT_CHECKPOINT_PATH = _DEFAULT_MODELS_DIR / "satellite_cnn_best.pt"
_EXPECTED_CNN_SHA256 = "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"

# IMD 3-minute operational categories mapping helper
def map_wind_to_imd_operational(wind_kt_3min: float) -> str:
    """Map 3-minute sustained wind in knots to official IMD operational category."""
    if wind_kt_3min < 17.0:
        return "Low Pressure Area (LOW, <17 kt)"
    elif wind_kt_3min < 28.0:
        return "Depression (D, 17-27 kt)"
    elif wind_kt_3min < 34.0:
        return "Deep Depression (DD, 28-33 kt)"
    elif wind_kt_3min < 48.0:
        return "Cyclonic Storm (CS, 34-47 kt)"
    elif wind_kt_3min < 64.0:
        return "Severe Cyclonic Storm (SCS, 48-63 kt)"
    elif wind_kt_3min < 90.0:
        return "Very Severe Cyclonic Storm (VSCS, 64-89 kt)"
    elif wind_kt_3min < 120.0:
        return "Extremely Severe Cyclonic Storm (ESCS, 90-119 kt)"
    else:
        return "Super Cyclonic Storm (SuCS, >=120 kt)"


class ModuleAInferenceService:
    """Callable Module A inference engine for present-state satellite analysis."""

    def __init__(
        self,
        checkpoint_path: str | Path | None = None,
        device: str | None = None,
        verify_checksum: bool = True,
    ):
        self.checkpoint_path = Path(checkpoint_path or _DEFAULT_CHECKPOINT_PATH)
        self.verify_checksum = verify_checksum
        self._device_str = device
        self._device: torch.device | None = None
        self._model: CycloneCNNRegressor | None = None
        self._checkpoint_sha256: str | None = None
        self._model_load_error: str | None = None

        self.transform = T.Compose(
            [
                T.Resize((128, 128)),
                T.ToTensor(),
                T.Normalize(mean=[0.45], std=[0.22]),
            ]
        )

        self._initialize_device()
        self._verify_and_load_checkpoint()

    def _initialize_device(self) -> None:
        if self._device_str:
            self._device = torch.device(self._device_str)
        else:
            self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def _verify_and_load_checkpoint(self) -> None:
        if not self.checkpoint_path.is_file():
            self._model_load_error = f"Checkpoint not found at {self.checkpoint_path}"
            logger.warning(self._model_load_error)
            return

        try:
            # Verify SHA-256
            h = hashlib.sha256()
            with open(self.checkpoint_path, "rb") as f:
                while chunk := f.read(1024 * 1024):
                    h.update(chunk)
            self._checkpoint_sha256 = h.hexdigest().lower()

            if self.verify_checksum and self._checkpoint_sha256 != _EXPECTED_CNN_SHA256:
                self._model_load_error = (
                    f"Checkpoint SHA-256 mismatch: {self._checkpoint_sha256} != {_EXPECTED_CNN_SHA256}"
                )
                logger.error(self._model_load_error)
                return

            # Safe load with weights_only=True
            ckpt = torch.load(self.checkpoint_path, map_location=self._device, weights_only=True)
            model = CycloneCNNRegressor(pretrained_backbone=False)
            model.load_state_dict(ckpt["model_state_dict"])
            model.to(self._device)
            model.eval()
            self._model = model
            logger.info(
                "Module A ResNet-18 model loaded successfully on %s (SHA-256: %s)",
                self._device,
                self._checkpoint_sha256[:12],
            )
        except Exception as e:
            self._model_load_error = f"Failed to load checkpoint: {e}"
            logger.error(self._model_load_error)

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    def _resolve_asset_file(self, asset_ref: str, storm_id: str, timestamp_utc: str) -> Path | None:
        """Resolve asset reference to an existing file, handling directory searches."""
        p = Path(asset_ref)
        if p.is_file():
            return p

        # If asset_ref is relative, check relative to project root
        p_rel = _PROJECT_ROOT / asset_ref
        if p_rel.is_file():
            return p_rel

        # If an explicit file path was specified with a file extension, do not fall back
        if p.suffix.lower() in [".h5", ".hdf5", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".nc"]:
            return None

        # If p is a directory or path without extension, search matching storm and timestamp
        search_dirs = [p, p_rel, _PROJECT_ROOT / "data" / "processed" / "satellite" / "crops"]
        
        # Clean timestamp token (e.g., "2023-06-12T23:58:00Z" -> "20230612_2358" or "2358")
        clean_ts = timestamp_utc.replace("-", "").replace(":", "").replace("T", "_").replace("Z", "")
        # Get date and time parts if possible
        tokens = [clean_ts[:13], clean_ts[-4:] if len(clean_ts) >= 4 else clean_ts]

        for s_dir in search_dirs:
            if s_dir.is_dir():
                # Try matching storm and timestamp tokens
                for f in s_dir.glob(f"*{storm_id.upper()}*.h5"):
                    fname = f.name
                    for tok in tokens:
                        if tok in fname:
                            return f
                # Fallback: if exactly one file matches storm
                matches = list(s_dir.glob(f"*{storm_id.upper()}*MULTICHANNEL.h5"))
                if len(matches) == 1:
                    return matches[0]

        return None

    def _extract_image_and_quality(
        self, file_path: Path, requested_channel: str, storm_id: str
    ) -> tuple[Image.Image | None, InputQualityAssessment, str | None]:
        """Extract image array, assess radiometric quality, and determine domain."""
        quality = InputQualityAssessment()

        if file_path.suffix.lower() in [".h5", ".hdf5"]:
            try:
                with h5py.File(file_path, "r") as h5:
                    # Look for coregistered group
                    c_group = h5.get("coregistered", h5)
                    
                    # Normalize channel name (e.g. "TIR-1", "TIR1", "tir_1")
                    norm_req = requested_channel.upper().replace("_", "-")
                    matched_key = None
                    for k in c_group.keys():
                        if k.upper().replace("_", "-") == norm_req or k.upper() == norm_req:
                            matched_key = k
                            break

                    if matched_key is None:
                        available = list(c_group.keys())
                        return None, quality, f"Channel '{requested_channel}' not found in {file_path.name}. Available: {available}"

                    arr = c_group[matched_key][:].astype(np.float64)
                    
                    # Check for NaNs/Infs
                    nan_count = int(np.isnan(arr).sum())
                    inf_count = int(np.isinf(arr).sum())
                    total_px = arr.size
                    if total_px > 0:
                        quality.missing_pixels_fraction = round(nan_count / total_px, 4)

                    if nan_count > 0 or inf_count > 0:
                        quality.quality_notes.append(f"Input contains {nan_count} NaNs and {inf_count} Infs; replaced with warm background.")
                        arr = np.nan_to_num(arr, nan=300.0, posinf=300.0, neginf=180.0)

                    # Temperature statistics
                    q_min = float(np.min(arr))
                    q_max = float(np.max(arr))
                    q_mean = float(np.mean(arr))
                    quality.min_kelvin = round(q_min, 2)
                    quality.max_kelvin = round(q_max, 2)
                    quality.mean_kelvin = round(q_mean, 2)

                    # Check ISRO LUT clamp (179.86 K)
                    if q_min <= 179.9:
                        quality.is_clamped_lut_floor = True
                        quality.quality_notes.append("Radiometric brightness temperature saturated at ISRO LUT lower bound (179.86 K).")

                    # Check Overland dissipation (e.g., Cyclone Dana)
                    if "DANA" in storm_id.upper() or "DANA" in file_path.name.upper():
                        quality.is_overland_dissipated = True
                        quality.quality_notes.append("Cyclone dissipated overland into a deep depression; strictly ineligible for primary maritime IMD evaluation.")

                    # Preprocessing: convert Kelvin (180K - 310K) to inverted grayscale [0, 255]
                    # Inverted IR: Cold cloud tops (180K) -> Bright white (255); Warm ocean (310K) -> Dark (0)
                    norm_ir = np.clip((310.0 - arr) / (310.0 - 180.0) * 255.0, 0, 255).astype(np.uint8)
                    img = Image.fromarray(norm_ir)
                    return img, quality, None
            except Exception as e:
                return None, quality, f"HDF5 read error: {e}"

        elif file_path.suffix.lower() in [".png", ".jpg", ".jpeg"]:
            try:
                img = Image.open(file_path).convert("L")
                quality.quality_notes.append(f"Loaded single-channel 8-bit image format from {file_path.name}.")
                return img, quality, None
            except Exception as e:
                return None, quality, f"Image read error: {e}"
        else:
            return None, quality, f"Unsupported file format '{file_path.suffix}'"

    def run_inference(self, request: ModuleAInferenceRequest) -> ModuleAInferenceResponse:
        """Execute deterministic present-state intensity estimation and classification."""
        ts_str = str(request.observation_timestamp_utc)

        # 1. Check Model Readiness
        if not self.is_ready:
            return ModuleAInferenceResponse(
                status=ModuleAInferenceStatus.MODEL_UNAVAILABLE,
                storm_id=request.storm_id,
                observation_timestamp_utc=ts_str,
                model_checkpoint_id="satellite_cnn_best",
                model_checkpoint_sha256=self._checkpoint_sha256,
                model_architecture="CycloneCNNRegressor (ResNet-18 IR Single-Channel)",
                source_asset_path=request.asset_reference,
                source_domain="UNAVAILABLE",
                channel_used=request.channel,
                scientific_disclaimer="Model unavailable. Checkpoint could not be authenticated.",
                error_message=self._model_load_error or "Model weights not loaded.",
            )

        # 2. Resolve Asset File
        resolved_file = self._resolve_asset_file(request.asset_reference, request.storm_id, ts_str)
        if resolved_file is None:
            return ModuleAInferenceResponse(
                status=ModuleAInferenceStatus.INPUT_INCOMPATIBLE,
                storm_id=request.storm_id,
                observation_timestamp_utc=ts_str,
                model_checkpoint_id="satellite_cnn_best",
                model_checkpoint_sha256=self._checkpoint_sha256,
                model_architecture="CycloneCNNRegressor (ResNet-18 IR Single-Channel)",
                source_asset_path=request.asset_reference,
                source_domain="UNRESOLVED",
                channel_used=request.channel,
                scientific_disclaimer="Input incompatible. Target observation asset could not be located on disk.",
                error_message=f"Could not locate asset '{request.asset_reference}' for storm '{request.storm_id}' at '{ts_str}'.",
            )

        # 3. Extract Image and Assess Quality
        img, quality, err = self._extract_image_and_quality(resolved_file, request.channel, request.storm_id)
        if err or img is None:
            return ModuleAInferenceResponse(
                status=ModuleAInferenceStatus.INPUT_INCOMPATIBLE,
                storm_id=request.storm_id,
                observation_timestamp_utc=ts_str,
                model_checkpoint_id="satellite_cnn_best",
                model_checkpoint_sha256=self._checkpoint_sha256,
                model_architecture="CycloneCNNRegressor (ResNet-18 IR Single-Channel)",
                source_asset_path=str(resolved_file),
                source_domain="INCOMPATIBLE_CHANNEL_OR_FORMAT",
                channel_used=request.channel,
                input_quality=quality,
                scientific_disclaimer="Input incompatible. Channel extraction or data formatting failed.",
                error_message=err or "Image extraction failed.",
            )

        # 4. Prepare Tensor and Run Deterministic Forward Pass
        start_time = time.perf_counter()
        tensor = self.transform(img).unsqueeze(0).to(self._device)

        with torch.no_grad():
            wind_tensor, cat_logits_tensor = self._model(tensor)
            probs_arr = torch.softmax(cat_logits_tensor, dim=-1).squeeze(0).cpu().numpy()

        latency_ms = (time.perf_counter() - start_time) * 1000.0

        # 5. Extract Native Wind & Multi-Head Predictions
        predicted_wind_kt = float(wind_tensor.item())
        predicted_wind_kmh = float(predicted_wind_kt * 1.852)

        classifier_cat_idx = int(cat_logits_tensor.argmax(dim=-1).item())
        classifier_cat_name = CATEGORY_NAMES[classifier_cat_idx]

        cat_probabilities = {
            CATEGORY_NAMES[i]: round(float(probs_arr[i]), 4) for i in range(len(probs_arr))
        }

        # Determine regression head implied category
        regression_implied_idx = wind_to_category_index(predicted_wind_kt)
        regression_implied_name = CATEGORY_NAMES[regression_implied_idx]

        # Multi-head diagnostic check
        dual_head_agreement = (classifier_cat_idx == regression_implied_idx)
        discrepancy_note = None
        if not dual_head_agreement:
            discrepancy_note = (
                f"Dual-head discrepancy: Classification head predicted {classifier_cat_name} "
                f"({cat_probabilities[classifier_cat_name]*100:.1f}% confidence), whereas continuous "
                f"regression head predicted {predicted_wind_kt:.1f} kt which implies {regression_implied_name}."
            )

        # 6. Do not apply scalar 1-min to 3-min wind conversions (scientifically unsupported)
        imd_wind_range = None
        imd_operational_cat = "NOT_COMPARABLE (1-min model output)"

        # 7. Status Resolution
        status = ModuleAInferenceStatus.SUCCESS
        if quality.is_overland_dissipated or quality.missing_pixels_fraction > 0.05:
            status = ModuleAInferenceStatus.QUALITY_DEGRADED

        source_domain = f"ISRO_MOSDAC_{resolved_file.stem}_{request.channel}"
        disclaimer = (
            "Model: ResNet-18 trained on NOAA GOES Clean IR Band 13 (10.3 µm) under 1-minute sustained wind standard. "
            "Evaluated on ISRO INSAT-3DR/3DS TIR-1 (10.8 µm, Δλ ≈ 0.5 µm). Universal scalar conversions between "
            "1-minute and IMD 3-minute sustained winds are scientifically invalid. Descriptive experimental output only."
        )

        return ModuleAInferenceResponse(
            status=status,
            storm_id=request.storm_id,
            observation_timestamp_utc=ts_str,
            model_checkpoint_id="satellite_cnn_best",
            model_checkpoint_sha256=self._checkpoint_sha256,
            model_architecture="CycloneCNNRegressor (ResNet-18 IR Single-Channel)",
            source_asset_path=str(resolved_file),
            source_domain=source_domain,
            channel_used=request.channel,
            native_wind_speed_knots=round(predicted_wind_kt, 1),
            native_wind_speed_kmh=round(predicted_wind_kmh, 1),
            native_averaging_period="1-minute maximum sustained surface wind at 10m elevation (NOAA/JTWC standard)",
            native_category_index=classifier_cat_idx,
            native_category_name=classifier_cat_name,
            category_probabilities=cat_probabilities,
            imd_category_operational=imd_operational_cat,
            imd_wind_equivalent_range_knots=imd_wind_range,
            imd_mapping_qualification="NON_EQUIVALENT_AVERAGING_PERIOD",
            dual_head_agreement=dual_head_agreement,
            dual_head_discrepancy_note=discrepancy_note,
            input_quality=quality,
            inference_latency_ms=round(latency_ms, 2),
            scientific_disclaimer=disclaimer,
            error_message=None,
        )


# Global singleton instance for high-throughput calls
_GLOBAL_MODULE_A_SERVICE: ModuleAInferenceService | None = None


def get_module_a_service() -> ModuleAInferenceService:
    """Retrieve or initialize the global Module A inference service."""
    global _GLOBAL_MODULE_A_SERVICE
    if _GLOBAL_MODULE_A_SERVICE is None:
        _GLOBAL_MODULE_A_SERVICE = ModuleAInferenceService()
    return _GLOBAL_MODULE_A_SERVICE


def predict_current_intensity(
    request: ModuleAInferenceRequest | dict[str, Any],
    service: ModuleAInferenceService | None = None,
) -> ModuleAInferenceResponse:
    """Callable Module A entrypoint for present-state classification and intensity estimation."""
    if isinstance(request, dict):
        request = ModuleAInferenceRequest(**request)

    srv = service or get_module_a_service()
    return srv.run_inference(request)
