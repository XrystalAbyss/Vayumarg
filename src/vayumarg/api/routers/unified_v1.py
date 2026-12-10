"""Unified Vayumarg V1 Release Contract API Router.

Implements versioned, decoupled interfaces defined in:
docs/coordination/NOV27_RELEASE_CONTRACT.md

- GET  /v1/health
- GET  /v1/storms/{id}
- POST /v1/analysis  (Module A)
- POST /v1/forecast  (Module B)
"""

from datetime import UTC, datetime
import logging
import math
from pathlib import Path
import re
import threading
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from sqlalchemy import text
from vayumarg.database.engine import get_db_session
from vayumarg.ml.registry import TRUSTED_CHECKSUMS, compute_file_sha256
from vayumarg.ml.vision.inference import SatelliteInferenceEngine
from vayumarg.module_b.baseline import classify_imd_category
from vayumarg.services.cyclone_service import (
    CROPS_DIR,
    CycloneService,
)
from vayumarg.services.replay_service import ReplayService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["Unified V1 Release Contract"])

BASE_DIR = Path(__file__).resolve().parents[4]
MODELS_DIR = BASE_DIR / "models" / "vayumarg"

_EXP_SAT_RUNNER: Any = None
_EXP_SAT_LOCK = threading.Lock()


def _get_exp_sat_runner() -> Any:
    global _EXP_SAT_RUNNER
    if _EXP_SAT_RUNNER is None:
        with _EXP_SAT_LOCK:
            if _EXP_SAT_RUNNER is None:
                from vayumarg.ml.experimental_e2 import ExperimentalSatelliteRunner

                _EXP_SAT_RUNNER = ExperimentalSatelliteRunner()
    return _EXP_SAT_RUNNER


class AnalysisRequest(BaseModel):
    storm_identifier: str = Field(..., description="Target cyclone canonical name or SID")
    observation_time_utc: str | None = Field(None, description="ISO 8601 UTC observation timestamp")
    satellite_asset_ref: str | None = Field(None, description="Filename of authentic satellite crop")
    channel: str = Field("TIR-1", description="Infrared channel (e.g. TIR-1, TIR-2)")
    model_id: str = Field("satellite_cnn", description="Module A model identifier")
    analysis_mode: Literal["RETROSPECTIVE_IMAGE_ANALYSIS", "ISSUANCE_AWARE_ANALYSIS"] = Field(
        "RETROSPECTIVE_IMAGE_ANALYSIS",
        description="RETROSPECTIVE_IMAGE_ANALYSIS (archival) or ISSUANCE_AWARE_ANALYSIS (requires issue_time_utc)",
    )
    issue_time_utc: str | None = Field(
        None,
        description="ISO 8601 UTC issuance timestamp required for ISSUANCE_AWARE_ANALYSIS",
    )


class ForecastRequestV1(BaseModel):
    storm_identifier: str = Field(..., description="Target cyclone canonical name or SID")
    issue_time_utc: str = Field(..., description="ISO 8601 UTC forecast issue timestamp")
    agency: str = Field("IMD", description="Wind reference agency: IMD (3-min) or JTWC (1-min)")
    requested_horizons_hours: list[int] = Field([6, 12, 24], description="Requested lead times")
    model_id: str = Field("constant_velocity_geodesic", description="Forecasting model or baseline")
    wind_model_id: Literal["w0_persistence", "b0_persistence", "imd_lgbm", "imd_compact_gru"] = Field(
        "w0_persistence", description="Wind model: w0_persistence (default), imd_lgbm, imd_compact_gru"
    )
    include_verification: bool = Field(
        False,
        description="Explicitly opt into retrospective post-hoc verification (default False for issuance-time causality)",
    )


_CROP_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.h5$")


def _resolve_approved_crop_path(crop_name: str) -> Path:
    """Validate and resolve a satellite crop filename strictly within CROPS_DIR."""
    if not crop_name or not _CROP_FILENAME_RE.fullmatch(crop_name) or ".." in crop_name:
        raise HTTPException(
            status_code=422,
            detail={
                "status": "INVALID_SATELLITE_ASSET_REF",
                "message": "satellite_asset_ref must be a plain approved .h5 filename without path separators or traversal.",
            },
        )
    crops_root = CROPS_DIR.resolve()
    candidate = CROPS_DIR / crop_name
    if candidate.is_symlink():
        raise HTTPException(
            status_code=422,
            detail={
                "status": "INVALID_SATELLITE_ASSET_REF",
                "message": "Symlinked satellite assets are not permitted.",
            },
        )
    resolved = candidate.resolve()
    if not resolved.is_relative_to(crops_root) or resolved.parent != crops_root:
        raise HTTPException(
            status_code=422,
            detail={
                "status": "INVALID_SATELLITE_ASSET_REF",
                "message": "satellite_asset_ref must resolve strictly inside the approved crop directory.",
            },
        )
    if not resolved.is_file():
        raise HTTPException(status_code=404, detail=f"Satellite crop '{crop_name}' not found.")
    return resolved


def _parse_utc_iso(raw_ts: str, field_name: str) -> datetime:
    """Parse an ISO 8601 UTC timestamp strictly, raising 422 on invalid input."""
    try:
        dt = datetime.fromisoformat(str(raw_ts).strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "status": "INVALID_UTC_TIMESTAMP",
                "message": f"Invalid ISO-8601 timestamp for '{field_name}'.",
            },
        ) from exc
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


@router.get("/health", summary="V1 Operational Readiness & Module Status")
def get_v1_health() -> dict[str, Any]:
    """Operational readiness probe for services, databases, and model checkpoints."""
    crops = [f.name for f in CROPS_DIR.glob("*.h5") if f.is_file()] if CROPS_DIR.is_dir() else []

    # Check Module A model checkpoint (existence + SHA-256)
    cnn_ckpt = MODELS_DIR / "vision" / "satellite_cnn_best.pt"
    cnn_ok = cnn_ckpt.is_file() and (
        compute_file_sha256(cnn_ckpt) == TRUSTED_CHECKSUMS.get("satellite_cnn")
    )

    # Check Module B model checkpoints (existence + SHA-256)
    gru_ckpt = MODELS_DIR / "track_gru_best.pt"
    gru_ok = gru_ckpt.is_file() and (
        compute_file_sha256(gru_ckpt) == TRUSTED_CHECKSUMS.get("track_gru")
    )
    hybrid_ckpt = MODELS_DIR / "track_hybrid_residual_best.pt"
    hybrid_ok = hybrid_ckpt.is_file() and (
        compute_file_sha256(hybrid_ckpt) == TRUSTED_CHECKSUMS.get("track_hybrid_residual")
    )

    # Dynamic database connectivity probe
    db_connected = False
    try:
        with get_db_session() as session:
            session.execute(text("SELECT 1"))
            db_connected = True
    except Exception:
        db_connected = False

    overall_status = "OPERATIONAL" if (cnn_ok and gru_ok and hybrid_ok) else "DEGRADED"
    ml_models = []
    if gru_ok:
        ml_models.append("track_gru")
    if hybrid_ok:
        ml_models.append("track_hybrid_residual")

    return {
        "status": overall_status,
        "version": "4.0.0",
        "system_time_utc": datetime.now(UTC).isoformat(),
        "database_backend": "PostgreSQL 16.4 / PostGIS 3.4.3" if db_connected else "Offline Demo Cache (PostgreSQL unreachable)",
        "database_connected": db_connected,
        "offline_demo_mode": not db_connected,
        "modules": {
            "module_a": {
                "status": "READY" if cnn_ok else "DEGRADED",
                "model_id": "satellite_cnn",
                "checkpoint_verified": cnn_ok,
                "supported_sensor": "INSAT-3DR / INSAT-3DS Imager TIR-1",
                "registered_experimental_models": [
                    "a1_resnet18_ir1",
                    "a3_resnet18_ir1_wv",
                    "ExpC_ResNet18_IR_WV_BoundedFullFT",
                ],
            },
            "module_b": {
                "status": "READY" if (gru_ok and hybrid_ok) else "DEGRADED",
                "primary_baseline": "constant_velocity_geodesic",
                "ml_models_available": ml_models,
                "checkpoints_verified": {"track_gru": gru_ok, "track_hybrid_residual": hybrid_ok},
                "supported_horizons": [6, 12, 24],
            },
        },
        "available_satellite_crops": len(crops),
        "satellite_crops_scope": "DEMO_AND_REPLAY_SHOWCASE_INVENTORY",
        "license": "WMO / Open Science / Non-commercial Research",
    }


@router.get("/storms/{storm_identifier}", summary="V1 Canonical Storm Profile and Trajectory")
def get_v1_storm(
    storm_identifier: str,
    up_to_time_utc: str | None = Query(default=None, description="Temporal leakage shield filter"),
) -> dict[str, Any]:
    """Retrieve canonical storm profile and chronological fixes with strict causal summary when up_to_time_utc is supplied."""
    try:
        storm = CycloneService.get_storm(storm_identifier)
        obs_list = storm.get("observations", [])
        canonical_name = str(storm.get("canonical_name") or storm_identifier.strip().upper()).upper()
        has_crops = CROPS_DIR.is_dir() and any(
            f.is_file() and "CONVLSTM" not in f.name and "EARTH_FIXED" not in f.name
            for f in CROPS_DIR.glob(f"{canonical_name}_*.h5")
        )

        def _summarize_obs(observations: list[dict[str, Any]]) -> tuple[str | None, float | None, str | None]:
            if not observations:
                return None, None, None
            last_raw = observations[-1].get("iso_time") or observations[-1].get("observation_time_utc")
            end_ts = last_raw.isoformat() if isinstance(last_raw, datetime) else str(last_raw)
            imd_winds = [
                float(o["wind_speed_knots"])
                for o in observations
                if o.get("wind_speed_knots") is not None
                and (o.get("source_agency") == "IMD" or o.get("averaging_period") == "3-min")
            ]
            if not imd_winds:
                return end_ts, None, None
            peak_w = max(imd_winds)
            return end_ts, peak_w, classify_imd_category(peak_w)

        if up_to_time_utc:
            cutoff_dt = _parse_utc_iso(up_to_time_utc, "up_to_time_utc")
            filtered_obs = []
            for obs in obs_list:
                raw_t = obs.get("iso_time") or obs.get("observation_time_utc")
                t_dt = raw_t if isinstance(raw_t, datetime) else _parse_utc_iso(str(raw_t), "observation_time_utc")
                if t_dt.tzinfo is None:
                    t_dt = t_dt.replace(tzinfo=UTC)
                if t_dt <= cutoff_dt:
                    filtered_obs.append(obs)
            obs_list = filtered_obs
            causal_end, causal_max_wind, causal_peak_cat = _summarize_obs(obs_list)

            return {
                "canonical_sid": storm.get("canonical_sid") or storm.get("storm_sid"),
                "canonical_name": storm.get("canonical_name"),
                "season_year": storm.get("season_year"),
                "ocean_basin": storm.get("ocean_basin") or storm.get("primary_basin"),
                "summary_scope": "CAUSAL_PREFIX",
                "causal_cutoff_utc": cutoff_dt.isoformat(),
                "start_time_utc": storm.get("start_time_utc") if obs_list else None,
                "end_time_utc": causal_end,
                "max_wind_observed_knots": causal_max_wind,
                "max_wind_averaging_period": "3-min",
                "peak_imd_category": causal_peak_cat,
                "has_authentic_satellite_crops": has_crops,
                "observations_count": len(obs_list),
                "observations": obs_list,
            }

        full_end, full_max_wind, full_peak_cat = _summarize_obs(obs_list)
        return {
            "canonical_sid": storm.get("canonical_sid") or storm.get("storm_sid"),
            "canonical_name": storm.get("canonical_name"),
            "season_year": storm.get("season_year"),
            "ocean_basin": storm.get("ocean_basin") or storm.get("primary_basin"),
            "summary_scope": "FULL_RETROSPECTIVE_STORM",
            "causal_cutoff_utc": None,
            "start_time_utc": storm.get("start_time_utc"),
            "end_time_utc": storm.get("end_time_utc") or full_end,
            "max_wind_observed_knots": storm.get("max_wind_observed_knots") or full_max_wind,
            "max_wind_averaging_period": "3-min",
            "peak_imd_category": storm.get("peak_category") or full_peak_cat,
            "has_authentic_satellite_crops": has_crops,
            "observations_count": len(obs_list),
            "observations": obs_list,
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Storm '{storm_identifier}' not found.") from exc


def _parse_crop_nominal_utc(crop_name: str) -> datetime | None:
    import re
    m = re.search(r"(\d{8})_(\d{4})", crop_name)
    if not m:
        return None
    return datetime.strptime(f"{m.group(1)}_{m.group(2)}", "%Y%m%d_%H%M").replace(tzinfo=UTC)


@router.post("/analysis", summary="V1 Module A Present-State Satellite Intensity Estimation")
def analyze_satellite_intensity(req: AnalysisRequest) -> dict[str, Any]:
    """Estimate present-state cyclone intensity and structural classification from satellite imagery."""
    clean_name = req.storm_identifier.strip().upper()
    try:
        from vayumarg.ml.experimental_e2 import ExperimentalSatelliteRunner, get_insat_scan_metadata

        crop_name = req.satellite_asset_ref
        if not crop_name:
            crops = sorted(
                f.name for f in CROPS_DIR.glob(f"{clean_name}_*.h5")
                if f.is_file() and "CONVLSTM" not in f.name and "EARTH_FIXED" not in f.name
            )
            if not crops:
                raise HTTPException(status_code=404, detail=f"No authentic INSAT crop available for {clean_name}.")
            crop_name = crops[-1]

        crop_path = _resolve_approved_crop_path(crop_name)

        nominal_dt = _parse_crop_nominal_utc(crop_name)
        scan_meta = get_insat_scan_metadata(crop_path, nominal_dt)
        scan_end_raw = scan_meta.get("scan_end_time_utc")
        scan_start_raw = scan_meta.get("scan_start_time_utc")
        nominal_raw = scan_meta.get("nominal_filename_time_utc")
        prod_raw = scan_meta.get("product_creation_time_utc")
        provenance_status = str(scan_meta.get("metadata_provenance_status") or "UNVERIFIED")

        def _to_dt(val: Any) -> datetime | None:
            if val is None:
                return None
            if isinstance(val, datetime):
                return val if val.tzinfo is not None else val.replace(tzinfo=UTC)
            dt = datetime.fromisoformat(str(val).replace("Z", "+00:00"))
            return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)

        scan_end_dt = _to_dt(scan_end_raw)
        scan_start_dt = _to_dt(scan_start_raw)
        nominal_str = nominal_raw.isoformat() if isinstance(nominal_raw, datetime) else None
        prod_dt = _to_dt(prod_raw)
        scan_end_str = scan_end_dt.isoformat() if scan_end_dt else None
        scan_start_str = scan_start_dt.isoformat() if scan_start_dt else None
        prod_str = prod_dt.isoformat() if prod_dt else None
        ingestion_time_utc = None  # Archival HDF5 crops do not carry operational ingest timestamps

        from vayumarg.ml.experimental_e2 import (
            EXPC_MODEL_ID,
            IncompatibleSatelliteInputError,
        )

        allowed_models = ("satellite_cnn", "a1_resnet18_ir1", "a3_resnet18_ir1_wv", EXPC_MODEL_ID)
        if req.model_id not in allowed_models:
            raise HTTPException(
                status_code=422,
                detail={
                    "status": "UNKNOWN_MODEL_ID",
                    "message": f"Unsupported Module A model_id '{req.model_id}'. Allowed: {list(allowed_models)}",
                    "requested_model_id": req.model_id,
                },
            )

        if req.analysis_mode == "ISSUANCE_AWARE_ANALYSIS":
            if not req.issue_time_utc:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "status": "MISSING_ISSUE_TIME",
                        "message": "ISSUANCE_AWARE_ANALYSIS requires 'issue_time_utc'.",
                        "requested_model_id": req.model_id,
                        "satellite_asset_ref": crop_name,
                        "analysis_mode": req.analysis_mode,
                    },
                )
            issue_dt = _parse_utc_iso(req.issue_time_utc, "issue_time_utc")
            if provenance_status != "MEASURED_SOURCE" or scan_end_dt is None:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "status": "SCAN_END_UNVERIFIED",
                        "requested_model_id": req.model_id,
                        "satellite_asset_ref": crop_name,
                        "analysis_mode": req.analysis_mode,
                        "metadata_provenance_status": provenance_status,
                        "reason": (
                            f"Verified measured scan_end_time_utc is unavailable for '{crop_name}' "
                            f"(provenance={provenance_status}). Nominal filename timestamps or synthetic "
                            f"durations cannot be used for issuance-time causality."
                        ),
                        "recommended_action": (
                            "Use RETROSPECTIVE_IMAGE_ANALYSIS for archival L1B demonstrations, or select a "
                            "granule with MEASURED_SOURCE scan-end metadata (e.g., ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5)."
                        ),
                    },
                )
            if scan_end_dt > issue_dt:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "status": "FUTURE_FRAME_REJECTED",
                        "causal_status": "FUTURE_FRAME_REJECTED",
                        "message": (
                            f"Satellite crop '{crop_name}' scan_end_time_utc ({scan_end_dt.isoformat()}) "
                            f"is after issue_time_utc ({issue_dt.isoformat()})."
                        ),
                        "requested_model_id": req.model_id,
                        "satellite_asset_ref": crop_name,
                        "metadata_provenance_status": provenance_status,
                        "scan_start_time_utc": scan_start_str,
                        "scan_end_time_utc": scan_end_str,
                        "product_creation_time_utc": prod_str,
                        "issue_time_utc": issue_dt.isoformat(),
                    },
                )
            availability_status = "RETROSPECTIVE_HINDCAST"
            ingestion_availability = "UNVERIFIED"
            availability_note = (
                "MEASURED_SOURCE scan_end_time_utc <= issue_time_utc verified; operational ingestion availability "
                "remains UNVERIFIED. Marked RETROSPECTIVE_HINDCAST."
            )
        else:
            availability_status = "RETROSPECTIVE_ARCHIVAL_ANALYSIS"
            ingestion_availability = "UNVERIFIED"
            availability_note = (
                "Archival retrospective image analysis with no operational issuance claim."
            )

        # Never trust client-supplied observation_time_utc as measured acquisition evidence
        obs_time_resolved = scan_end_str or scan_start_str or nominal_str
        acquisition_meta = {
            "satellite_asset_ref": crop_name,
            "analysis_mode": req.analysis_mode,
            "issue_time_utc": req.issue_time_utc,
            "nominal_filename_time_utc": nominal_str,
            "scan_start_time_utc": scan_start_str,
            "scan_end_time_utc": scan_end_str,
            "metadata_provenance_status": provenance_status,
            "metadata_provenance_status": provenance_status,
            "product_creation_time_utc": prod_str,
            "ingestion_time_utc": ingestion_time_utc,
            "ingestion_availability": ingestion_availability,
            "availability_status": availability_status,
            "availability_note": availability_note,
        }

        if req.model_id in ("a1_resnet18_ir1", "a3_resnet18_ir1_wv", EXPC_MODEL_ID):
            try:
                exp_res = _get_exp_sat_runner().predict_insat_crop(
                    req.model_id, crop_path, ground_truth_jtwc_1min=None
                )
            except IncompatibleSatelliteInputError as inc_exc:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "status": "INCOMPATIBLE_INPUT",
                        "message": str(inc_exc),
                        "requested_model_id": req.model_id,
                        "source_granule": crop_name,
                        "compatible_sample_suggestion": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
                    },
                ) from inc_exc

            sci_limits = (
                "Experimental 3-seed ResNet-18 IR+WV bounded full fine-tuning candidate (M4B/M5B). "
                "Outputs JTWC-compatible 1-minute sustained wind (knots) ONLY — never convert or compare directly with IMD 3-minute wind. "
                "M5B 5-storm test MAE: 16.18 kt overall, 23.28 kt at >=64 kt (ARNAB labels provisional; retrospective only). "
                "Historical MAE is not a calibrated confidence interval for a new image."
                if req.model_id == EXPC_MODEL_ID
                else "Experimental TCIR-trained ResNet-18 candidate; cross-sensor domain shift on INSAT L1C. JTWC 1-min convention only."
            )
            return {
                "storm_identifier": clean_name,
                "observation_time_utc": obs_time_resolved,
                "requested_model_id": req.model_id,
                "executed_model_id": exp_res["model_id"],
                "model_status": "EXPERIMENTAL_CANDIDATE",
                "epistemic_status": "EXPERIMENTAL_CANDIDATE",
                "checkpoint_sha256s": exp_res["checkpoint_sha256s"],
                "ensemble_method": exp_res["ensemble_method"],
                "seed_predictions_knots": exp_res.get("seed_predictions_knots"),
                "source_satellite": exp_res["input_sensor"],
                "product_level": exp_res.get("product_level", "UNKNOWN"),
                "source_granule": scan_meta.get("source_granule") or crop_name,
                "scan_start_time_utc": scan_start_str,
                "scan_end_time_utc": scan_end_str,
                "metadata_provenance_status": provenance_status,
                "wind_averaging_period": exp_res["target_wind_convention"],
                "wind_convention": "JTWC_1min",
                "prediction_knots": exp_res["predicted_wind_knots"],
                "confidence_interval_status": "UNAVAILABLE_UNCALIBRATED",
                "analysis_mode": req.analysis_mode,
                "availability_status": availability_status,
                "scientific_limitations": sci_limits,
                "acquisition_metadata": acquisition_meta,
                "model": {
                    "model_id": exp_res["model_id"],
                    "checkpoint_sha256": exp_res["checkpoint_sha256"],
                    "checkpoint_sha256s": exp_res["checkpoint_sha256s"],
                    "ensemble_method": exp_res["ensemble_method"],
                    "architecture": exp_res["model_identity"],
                },
                "intensity": {
                    "predicted_wind_knots": exp_res["predicted_wind_knots"],
                    "native_averaging_period": exp_res["target_wind_convention"],
                    "wind_convention": "JTWC_1min",
                    "wind_unit": "kt",
                    "confidence_interval_knots": None,
                    "confidence_interval_status": "UNAVAILABLE_UNCALIBRATED",
                },
                "ground_truth_reference": {
                    "available": False,
                    "jtwc_1min_wind_knots": None,
                    "absolute_error_knots": None,
                    "comparability_flag": "NO_LIVE_REFERENCE_FIXTURE",
                },
                "quality_flags": {
                    "domain_compatibility_status": exp_res["domain_compatibility_status"],
                    "input_sensor": exp_res["input_sensor"],
                    "missing_pixel_fraction": exp_res["missing_pixel_fraction"],
                    "device": exp_res["device"],
                },
                "status": "SUCCESS",
            }

        engine = SatelliteInferenceEngine()
        pred = engine.evaluate_insat_crop(
            clean_name,
            channel=req.channel,
            crop_filename=crop_name,
        )
        if not isinstance(pred, dict):
            raise HTTPException(
                status_code=502,
                detail={"status": "INVALID_MODEL_OUTPUT", "message": "Model returned non-dictionary output."},
            )
        raw_val = pred.get("predicted_max_sustained_wind_knots")
        if (
            raw_val is None
            or isinstance(raw_val, bool)
            or not isinstance(raw_val, (int, float))
            or not math.isfinite(float(raw_val))
            or float(raw_val) < 0.0
            or float(raw_val) > 200.0
        ):
            raise HTTPException(
                status_code=502,
                detail={
                    "status": "INVALID_MODEL_OUTPUT",
                    "message": "Model did not return a finite physical wind intensity in [0, 200] kt.",
                },
            )
        raw_1min = float(raw_val)
        raw_cat = pred.get("predicted_category_label")
        if not isinstance(raw_cat, str) or not raw_cat.strip():
            raw_cat = None
        prod_sha = TRUSTED_CHECKSUMS.get("satellite_cnn")

        return {
            "storm_identifier": clean_name,
            "observation_time_utc": obs_time_resolved,
            "requested_model_id": req.model_id,
            "executed_model_id": "satellite_cnn",
            "model_status": "PRODUCTION_BASELINE",
            "epistemic_status": "MODEL_PREDICTION",
            "checkpoint_sha256s": [prod_sha] if prod_sha else [],
            "ensemble_method": "single_checkpoint",
            "source_satellite": "INSAT-3DR / INSAT-3DS Imager (TIR-1)",
            "source_granule": scan_meta.get("source_granule") or crop_name,
            "scan_start_time_utc": scan_start_str,
            "scan_end_time_utc": scan_end_str,
            "metadata_provenance_status": provenance_status,
            "wind_averaging_period": "1-min",
            "wind_convention": "JTWC_1min",
            "prediction_knots": round(raw_1min, 1),
            "confidence_interval_status": "UNAVAILABLE_UNCALIBRATED",
            "analysis_mode": req.analysis_mode,
            "availability_status": availability_status,
            "scientific_limitations": (
                "Production baseline trained on NOAA/JTWC 1-minute sustained wind. "
                "Direct comparison with IMD 3-minute best track is scientifically unsupported; "
                "no calibrated confidence interval is available."
            ),
            "acquisition_metadata": acquisition_meta,
            "model": {
                "model_id": "satellite_cnn",
                "checkpoint_version": "satellite_cnn_best.pt",
                "checkpoint_sha256": prod_sha,
                "architecture": "ResNet-18 IR Dual-Head Regressor",
            },
            "intensity": {
                "predicted_wind_knots": round(raw_1min, 1),
                "native_averaging_period": "1-min",
                "wind_unit": "kt",
                "predicted_category_name": raw_cat,
                "category_classification_basis": "Native 1-min wind threshold mapping (6 bins)",
                "category_probabilities": pred.get("category_probabilities", {}),
                "confidence_interval_knots": None,
                "confidence_interval_status": "UNAVAILABLE_UNCALIBRATED",
            },
            "ground_truth_reference": {
                "available": False,
                "jtwc_1min_wind_knots": None,
                "native_error_knots": None,
                "comparability_flag": "NO_LIVE_REFERENCE_FIXTURE",
                "scientific_note": (
                    "Model trained on NOAA/JTWC 1-minute sustained wind. "
                    "Direct comparison with IMD 3-minute best track is scientifically unsupported; "
                    "universal scalar conversion (such as 0.88 or 0.94) is invalid across turbulent boundary layers."
                ),
            },
            "quality_flags": {
                "cross_sensor_shift": "NASA_GOES_TRAINED_TO_INSAT_EVALUATED",
                "channel": req.channel,
            },
            "status": "SUCCESS",
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unhandled Module A analysis error for storm=%s", clean_name)
        raise HTTPException(
            status_code=500,
            detail={"status": "INTERNAL_ERROR", "message": "Module A analysis failed due to an internal error."},
        ) from exc


@router.post("/forecast", summary="V1 Module B Cyclone Trajectory & Intensity Forecast")
def generate_v1_forecast(req: ForecastRequestV1) -> dict[str, Any]:
    """Generate forward trajectory and intensity forecasts across supported horizons (+6h, +12h, +24h)."""
    try:
        _parse_utc_iso(req.issue_time_utc, "issue_time_utc")
        supported_horizons = {6, 12, 24}
        if not req.requested_horizons_hours or any(h not in supported_horizons for h in req.requested_horizons_hours):
            raise HTTPException(
                status_code=422,
                detail={
                    "status": "INVALID_HORIZONS",
                    "message": "requested_horizons_hours must be a non-empty subset of [6, 12, 24].",
                },
            )
        agency_norm = req.agency.strip().upper()
        if agency_norm not in ("IMD", "JTWC"):
            raise HTTPException(
                status_code=422,
                detail={"status": "INVALID_AGENCY", "message": "agency must be 'IMD' or 'JTWC'."},
            )
        if req.wind_model_id in ("imd_lgbm", "imd_compact_gru") and agency_norm != "IMD":
            raise HTTPException(
                status_code=422,
                detail={
                    "status": "INCOMPATIBLE_AGENCY_MODEL",
                    "message": f"Wind model '{req.wind_model_id}' requires IMD 3-minute agency input.",
                },
            )

        step_result = ReplayService.get_replay_step(
            storm_name=req.storm_identifier,
            issue_time_utc=req.issue_time_utc,
            model_id=req.model_id,
            include_verification=req.include_verification,
            agency=agency_norm,
            wind_model_id=req.wind_model_id,
        )

        mod_b = step_result.get("module_b")
        if not mod_b or mod_b.get("status") != "SUCCESS":
            raise HTTPException(
                status_code=400,
                detail=mod_b.get("message") if mod_b else "Forecast generation failed.",
            )

        # Filter requested horizons
        pts = [
            p
            for p in mod_b["forecast_points"]
            if p["lead_time_hours"] in req.requested_horizons_hours
        ]

        return {
            "forecast_id": f"vayumarg-v1-{req.storm_identifier}-{req.issue_time_utc}",
            "storm_identifier": req.storm_identifier.strip().upper(),
            "storm_id": step_result.get("canonical_sid") or step_result.get("storm_id"),
            "issue_time_utc": req.issue_time_utc,
            "model_id": req.model_id,
            "requested_model_id": mod_b.get("requested_model_id", req.model_id),
            "resolved_model_id": mod_b.get("resolved_model_id", req.model_id),
            "executed_model_id": mod_b.get("executed_model_id", req.model_id),
            "checkpoint_sha256": mod_b.get("checkpoint_sha256"),
            "wind_model_id": mod_b.get("wind_model_id", req.wind_model_id),
            "requested_wind_model_id": mod_b.get("requested_wind_model_id", req.wind_model_id),
            "executed_wind_model_id": mod_b.get("executed_wind_model_id"),
            "wind_status": mod_b.get("wind_status"),
            "wind_checkpoint_sha256": mod_b.get("wind_checkpoint_sha256"),
            "wind_model_fallback_reason": mod_b.get("wind_model_fallback_reason"),
            "fallback_wind_forecast": mod_b.get("fallback_wind_forecast"),
            "model_name": mod_b.get("model_name"),
            "model_composition": mod_b.get("model_composition"),
            "epistemic_status": mod_b.get("epistemic_status", "BASELINE"),
            "origin_fix": mod_b.get("origin_fix"),
            "motion_vector": mod_b.get("motion_vector"),
            "forecast_points": pts,
            "track_forecast": [p for p in mod_b.get("track_forecast", []) if p["lead_time_hours"] in req.requested_horizons_hours],
            "wind_forecast": [p for p in mod_b.get("wind_forecast", []) if p["lead_time_hours"] in req.requested_horizons_hours],
            "continuous_trajectory": mod_b.get("continuous_trajectory"),
            "landfall_candidate": mod_b.get("landfall_candidate"),
            "geojson_trajectories": mod_b.get("geojson_trajectories"),
            "experimental_wind_comparisons": mod_b.get("experimental_wind_comparisons"),
            "all_models": {
                k: {
                    "model_id": v["model_id"],
                    "model_name": v["model_name"],
                    "epistemic_status": v["epistemic_status"],
                    "color": v.get("color"),
                    "model_composition": v.get("model_composition"),
                    "forecast_points": v["forecast_points"],
                    "track_forecast": v.get("track_forecast"),
                    "wind_forecast": v.get("wind_forecast"),
                    "landfall": v.get("landfall"),
                }
                for k, v in mod_b.get("all_models", {}).items()
            },
            "forecast_mode": "RETROSPECTIVE_VERIFICATION" if req.include_verification else "ISSUANCE_TIME",
            "retrospective_verification": step_result.get("verification") if req.include_verification else None,
            "status": "SUCCESS",
        }
    except HTTPException:
        raise
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Storm '{req.storm_identifier}' not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unhandled Module B forecast error for storm=%s", req.storm_identifier)
        raise HTTPException(
            status_code=500,
            detail={"status": "INTERNAL_ERROR", "message": "Module B forecast failed due to an internal error."},
        ) from exc
