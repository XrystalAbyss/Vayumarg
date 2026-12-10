"""Deterministic Historical Cyclone Replay Service.

Synchronizes observed historical tracks, authentic Level-1B satellite crops,
Module A present-state intensity estimation, and Module B multi-horizon forecasts
with strict temporal isolation and hindsight verification.
"""

from datetime import UTC, datetime, timedelta
import math
from pathlib import Path
import threading
from typing import Any

_EXP_WIND_RUNNER: Any = None
_EXP_WIND_LOCK = threading.Lock()


def _get_exp_wind_runner() -> Any:
    global _EXP_WIND_RUNNER
    if _EXP_WIND_RUNNER is None:
        with _EXP_WIND_LOCK:
            if _EXP_WIND_RUNNER is None:
                from vayumarg.ml.experimental_e2 import ExperimentalWindRunner

                _EXP_WIND_RUNNER = ExperimentalWindRunner()
    return _EXP_WIND_RUNNER

from vayumarg.contracts.enums import IMDCategory
from vayumarg.database.engine import get_db_session
from vayumarg.ml.registry import get_model_registry
from vayumarg.ml.track.dataset import haversine_km
from vayumarg.ml.track.inference import TrackInferenceEngine
from vayumarg.ml.vision.inference import SatelliteInferenceEngine
from vayumarg.module_b.baseline import (
    classify_imd_category,
    compute_cyclone_forecast as compute_baseline_cyclone_forecast,
)
from vayumarg.module_b.trajectory_engine import (
    build_geojson_feature_collection,
    compute_all_model_trajectories,
)
from vayumarg.satellite.alignment import calculate_haversine_distance_km
from vayumarg.satellite.provenance import (
    AUTHENTIC_SATELLITE_REGISTRY,
    GroundTruthObservation,
)
from vayumarg.satellite.service import get_satellite_service
from vayumarg.services.cyclone_service import (
    CROPS_DIR,
    STORM_REGISTRY,
    TARGET_STORMS,
    CycloneService,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DEMO_CACHE_DIR = BASE_DIR / "data" / "demo_cache"

# Curated demonstration scenarios with rich historical and authentic satellite metadata
P13E_BENCHMARK_GROUND_TRUTH = {
    "BIPARJOY_20230612_1758_MULTICHANNEL.h5": {"jtwc_1min": 85.0, "imd_3min": 85.0},
    "BIPARJOY_20230612_2058_MULTICHANNEL.h5": {"jtwc_1min": 85.0, "imd_3min": 85.0},
    "BIPARJOY_20230612_2358_MULTICHANNEL.h5": {"jtwc_1min": 85.0, "imd_3min": 85.0},
    "BIPARJOY_20230613_0258_MULTICHANNEL.h5": {"jtwc_1min": 88.0, "imd_3min": 85.0},
    "AMPHAN_20200519_1758_MULTICHANNEL.h5": {"jtwc_1min": 105.0, "imd_3min": 100.0},
    "AMPHAN_20200519_2058_MULTICHANNEL.h5": {"jtwc_1min": 100.0, "imd_3min": 100.0},
    "AMPHAN_20200519_2358_MULTICHANNEL.h5": {"jtwc_1min": 98.0, "imd_3min": 95.0},
    "AMPHAN_20200520_0258_MULTICHANNEL.h5": {"jtwc_1min": 90.0, "imd_3min": 90.0},
    "REMAL_20240526_1802_MULTICHANNEL.h5": {"jtwc_1min": 60.0, "imd_3min": 60.0},
    "FANI_20190502_2358_MULTICHANNEL.h5": {"jtwc_1min": 135.0, "imd_3min": 115.0},
}

REPLAY_SCENARIOS = [
    {
        "storm_name": "BIPARJOY",
        "canonical_sid": "2023156N10067",
        "season_year": 2023,
        "ocean_basin": "Arabian Sea (AS)",
        "default_issue_time": "2023-06-13T00:00:00Z",
        "milestones": [
            {
                "time_utc": "2023-06-11T06:00:00Z",
                "label": "Open-Ocean Intensification",
                "description": "ESCS Biparjoy tracking northward over central Arabian Sea (90 kt).",
            },
            {
                "time_utc": "2023-06-12T18:00:00Z",
                "label": "Overpass 1 (17:58 UTC)",
                "description": "Authentic INSAT-3DR TIR-1 overpass during northward translation.",
            },
            {
                "time_utc": "2023-06-12T21:00:00Z",
                "label": "Overpass 2 (20:58 UTC)",
                "description": "Well-defined eye feature before northeast recurvature.",
            },
            {
                "time_utc": "2023-06-13T00:00:00Z",
                "label": "Overpass 3 (23:58 UTC — G1 Benchmark)",
                "description": "Primary validation fix. Authentic multichannel crop & 24h forecast verification.",
            },
            {
                "time_utc": "2023-06-13T03:00:00Z",
                "label": "Overpass 4 (02:58 UTC)",
                "description": "Final pre-landfall ocean sequence frame.",
            },
        ],
        "satellite_crops": [
            "BIPARJOY_20230612_1758_MULTICHANNEL.h5",
            "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "BIPARJOY_20230613_0258_MULTICHANNEL.h5",
        ],
        "completeness": "FULL VERTICAL SLICE",
    },
    {
        "storm_name": "AMPHAN",
        "canonical_sid": "2020136N10088",
        "season_year": 2020,
        "ocean_basin": "Bay of Bengal (BB)",
        "default_issue_time": "2020-05-20T00:00:00Z",
        "milestones": [
            {
                "time_utc": "2020-05-18T00:00:00Z",
                "label": "Super Cyclone Deepening",
                "description": "Explosive intensification in central Bay of Bengal (100 kt).",
            },
            {
                "time_utc": "2020-05-19T18:00:00Z",
                "label": "Overpass 1 (17:58 UTC)",
                "description": "Authentic INSAT-3DR rapid-scan observation pre-landfall.",
            },
            {
                "time_utc": "2020-05-19T21:00:00Z",
                "label": "Overpass 2 (20:58 UTC)",
                "description": "Intense convective eyewall tracking toward Bengal coastline.",
            },
            {
                "time_utc": "2020-05-20T00:00:00Z",
                "label": "Overpass 3 (23:58 UTC — G1 Benchmark)",
                "description": "Primary benchmark fix. Authentic multichannel crop & 24h forecast verification.",
            },
            {
                "time_utc": "2020-05-20T03:00:00Z",
                "label": "Overpass 4 (02:58 UTC)",
                "description": "Final maritime scan prior to Sundarbans landfall.",
            },
        ],
        "satellite_crops": [
            "AMPHAN_20200519_1758_MULTICHANNEL.h5",
            "AMPHAN_20200519_2058_MULTICHANNEL.h5",
            "AMPHAN_20200519_2358_MULTICHANNEL.h5",
            "AMPHAN_20200520_0258_MULTICHANNEL.h5",
        ],
        "completeness": "FULL VERTICAL SLICE",
    },
    {
        "storm_name": "REMAL",
        "canonical_sid": "2024145N14087",
        "season_year": 2024,
        "ocean_basin": "Bay of Bengal (BB)",
        "default_issue_time": "2024-05-26T18:02:00Z",
        "milestones": [
            {
                "time_utc": "2024-05-25T12:00:00Z",
                "label": "Deep Depression Formation",
                "description": "Cyclonic system organizing over northern Bay of Bengal.",
            },
            {
                "time_utc": "2024-05-26T18:00:00Z",
                "label": "Authentic Overpass (18:02 UTC)",
                "description": "Severe Cyclonic Storm REMAL 2 hours before Bangladesh landfall.",
            },
        ],
        "satellite_crops": ["REMAL_20240526_1802_MULTICHANNEL.h5"],
        "completeness": "PARTIAL (Single-frame satellite)",
    },
    {
        "storm_name": "FANI",
        "canonical_sid": "2019116N02090",
        "season_year": 2019,
        "ocean_basin": "Bay of Bengal (BB)",
        "default_issue_time": "2019-05-02T23:58:00Z",
        "milestones": [
            {
                "time_utc": "2019-05-02T23:58:00Z",
                "label": "Authentic Overpass (23:58 UTC)",
                "description": "Extremely Severe Cyclonic Storm Fani offshore Odisha coast.",
            },
        ],
        "satellite_crops": ["FANI_20190502_2358_MULTICHANNEL.h5"],
        "completeness": "PARTIAL (Single-frame satellite)",
    },
    {
        "storm_name": "DANA",
        "canonical_sid": "2024295N15092",
        "season_year": 2024,
        "ocean_basin": "Bay of Bengal (BB)",
        "default_issue_time": "2024-10-25T23:30:00Z",
        "milestones": [
            {
                "time_utc": "2024-10-25T23:30:00Z",
                "label": "Authentic Overpass (23:30 UTC)",
                "description": "Severe Cyclonic Storm DANA over Odisha/West Bengal coastal convergence.",
            },
        ],
        "satellite_crops": ["DANA_20241025_2330_MULTICHANNEL.h5"],
        "completeness": "PARTIAL (Single-frame satellite)",
    },
    {
        "storm_name": "TAUKTAE",
        "canonical_sid": "2021133N10071",
        "season_year": 2021,
        "ocean_basin": "Arabian Sea (AS)",
        "default_issue_time": "2021-05-17T12:00:00Z",
        "milestones": [
            {
                "time_utc": "2021-05-17T12:00:00Z",
                "label": "Peak Intensity (12:00 UTC)",
                "description": "Extremely Severe Cyclonic Storm Tauktae tracking north toward Gujarat coast.",
            },
        ],
        "satellite_crops": [],
        "completeness": "HISTORICAL TRACK REPLAY (IBTrACS)",
    },
]


def _parse_utc_datetime(val: Any) -> datetime:
    """Parse string or datetime into a UTC-aware datetime."""
    if isinstance(val, datetime):
        return val if val.tzinfo is not None else val.replace(tzinfo=UTC)
    s = str(val).strip()
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


class ReplayService:
    """Orchestrates deterministic historical cyclone replay workflows."""

    @staticmethod
    def get_scenarios() -> list[dict[str, Any]]:
        """Return list of supported demonstration scenarios."""
        return REPLAY_SCENARIOS

    @classmethod
    def get_timeline(cls, storm_name: str) -> dict[str, Any]:
        """Return chronological timeline of all track fixes and satellite overpass flags."""
        clean_name = storm_name.strip().upper()
        storm_detail = CycloneService.get_storm(clean_name)
        obs_list = storm_detail.get("observations", [])

        resolved_sid = storm_detail.get("canonical_sid") or storm_detail.get("storm_sid") or clean_name
        resolved_name = storm_detail.get("canonical_name", clean_name)
        display_name = storm_detail.get("display_name") or f"{resolved_name} ({storm_detail.get('season_year')})"

        # Match scenario metadata if available
        scenario = next(
            (
                s
                for s in REPLAY_SCENARIOS
                if s["storm_name"].upper() == clean_name
                or s["storm_name"].upper() == resolved_name.upper()
                or s.get("canonical_sid") == resolved_sid
            ),
            None,
        )

        # Inventory available crops for this storm
        crops = [
            f.name
            for f in CROPS_DIR.glob(f"{resolved_name.upper()}_*.h5")
            if f.is_file() and "CONVLSTM" not in f.name and "EARTH_FIXED" not in f.name
        ]
        if not crops and clean_name != resolved_name.upper():
            crops = [
                f.name
                for f in CROPS_DIR.glob(f"{clean_name}_*.h5")
                if f.is_file() and "CONVLSTM" not in f.name and "EARTH_FIXED" not in f.name
            ]
        crops.sort()

        if not scenario:
            scenario = {
                "storm_name": resolved_name,
                "display_name": display_name,
                "canonical_sid": resolved_sid,
                "season_year": storm_detail.get("season_year", 2024),
                "ocean_basin": storm_detail.get("primary_basin", "North Indian Ocean (NI)"),
                "default_issue_time": obs_list[len(obs_list) // 2].get("iso_time") or obs_list[len(obs_list) // 2].get("observation_time_utc") if obs_list else None,
                "milestones": [],
                "satellite_crops": crops,
                "completeness": "HISTORICAL REPLAY (IBTrACS)" if not crops else "PARTIAL (Single-frame satellite)",
            }

        # Build timeline entries
        timeline_steps = []
        for idx, obs in enumerate(obs_list):
            raw_time = obs.get("iso_time") or obs.get("observation_time_utc")
            obs_dt = _parse_utc_datetime(raw_time)
            iso_time = obs_dt.isoformat()

            # Strictly causal crop matching: crop_dt <= obs_dt and (obs_dt - crop_dt) <= 3 hours
            matched_crop = None
            freshest_crop_age = 3 * 3600
            for c in crops:
                # e.g., BIPARJOY_20230612_2358_MULTICHANNEL.h5
                parts = c.split("_")
                if len(parts) >= 3 and len(parts[1]) == 8 and len(parts[2]) == 4:
                    try:
                        crop_dt = datetime.strptime(f"{parts[1]}_{parts[2]}", "%Y%m%d_%H%M").replace(tzinfo=UTC)
                        if crop_dt <= obs_dt:
                            age_sec = (obs_dt - crop_dt).total_seconds()
                            if age_sec <= freshest_crop_age:
                                freshest_crop_age = age_sec
                                matched_crop = c
                    except Exception:
                        pass

            raw_w = obs.get("wind_kt") if obs.get("wind_kt") is not None else obs.get("wind_speed_knots")
            w_val = float(raw_w) if raw_w is not None else None
            raw_c = obs.get("category") or obs.get("imd_category")
            if not raw_c and w_val is not None:
                raw_c = classify_imd_category(w_val)
            elif not raw_c:
                raw_c = "Unknown / Insufficient observation data"

            timeline_steps.append(
                {
                    "step_index": idx,
                    "time_utc": iso_time,
                    "latitude": obs.get("lat") or obs.get("latitude"),
                    "longitude": obs.get("lon") or obs.get("longitude"),
                    "wind_knots": w_val,
                    "wind_speed_knots": w_val,
                    "central_pressure_hpa": obs.get("pressure_hpa") or obs.get("central_pressure_hpa"),
                    "category": raw_c,
                    "imd_category": raw_c,
                    "has_satellite": matched_crop is not None,
                    "matched_crop": matched_crop,
                }
            )

        return {
            "storm_name": resolved_name,
            "display_name": display_name,
            "canonical_sid": resolved_sid,
            "season_year": storm_detail.get("season_year"),
            "ocean_basin": storm_detail.get("primary_basin", "North Indian Ocean (NI)"),
            "total_steps": len(timeline_steps),
            "available_crops_count": len(crops),
            "scenario_metadata": scenario,
            "timeline": timeline_steps,
        }

    @classmethod
    def get_replay_step(
        cls,
        storm_name: str,
        issue_time_utc: str,
        model_id: str = "constant_velocity_geodesic",
        include_verification: bool = True,
        agency: str = "IMD",
        wind_model_id: str = "w0_persistence",
    ) -> dict[str, Any]:
        """Generate fully synchronized replay packet at discrete issue time T_0."""
        TRACK_MODEL_ALIAS = {
            "b0_persistence": "persistence_stationary",
            "persistence_stationary": "persistence_stationary",
            "b1_constant_motion": "constant_velocity_geodesic",
            "constant_velocity_geodesic": "constant_velocity_geodesic",
            "b2_learned_gru": "learned_track_gru",
            "learned_track_gru": "learned_track_gru",
            "track_hybrid_residual": "hybrid_residual",
            "hybrid_residual": "hybrid_residual",
        }
        WIND_MODEL_ALIAS = {
            "w0_persistence": "w0_persistence",
            "b0_persistence": "w0_persistence",
            "imd_lgbm": "imd_lgbm",
            "imd_compact_gru": "imd_compact_gru",
        }
        if model_id not in TRACK_MODEL_ALIAS:
            raise ValueError(
                f"Unsupported track model_id '{model_id}'. Supported: {sorted(TRACK_MODEL_ALIAS)}"
            )
        if wind_model_id not in WIND_MODEL_ALIAS:
            raise ValueError(
                f"Unsupported wind_model_id '{wind_model_id}'. Supported: {sorted(WIND_MODEL_ALIAS)}"
            )
        canonical_wind_model_id = WIND_MODEL_ALIAS[wind_model_id]

        clean_name = storm_name.strip().upper()
        storm_detail = CycloneService.get_storm(clean_name)
        all_obs = storm_detail.get("observations", [])

        # Parse target issue time
        issue_dt = _parse_utc_datetime(issue_time_utc)

        resolved_sid = storm_detail.get("canonical_sid") or storm_detail.get("storm_sid") or clean_name
        resolved_name = storm_detail.get("canonical_name", clean_name)
        display_name = storm_detail.get("display_name") or f"{resolved_name} ({storm_detail.get('season_year')})"

        # 1. STRICT LEAKAGE SHIELD: Historical observations up to issue time
        historical_obs = []
        retrospective_obs = []

        for obs in all_obs:
            raw_time = obs.get("iso_time") or obs.get("observation_time_utc")
            t_dt = _parse_utc_datetime(raw_time)
            t_str = t_dt.isoformat()

            raw_w = obs.get("wind_kt") if obs.get("wind_kt") is not None else obs.get("wind_speed_knots")
            w_val = float(raw_w) if raw_w is not None else None

            raw_cat = obs.get("category") or obs.get("imd_category")
            if not raw_cat and w_val is not None:
                raw_cat = classify_imd_category(w_val)

            src_agency = str(obs.get("source_agency") or "UNKNOWN").upper()
            avg_period = str(obs.get("wind_averaging_period") or obs.get("averaging_period") or "unknown")
            src_col = obs.get("source_column") or (
                "NEWDELHI_WIND" if (src_agency == "IMD" and avg_period == "3-min") else (
                    "USA_WIND" if src_agency == "JTWC" else "UNKNOWN"
                )
            )
            norm_obs = {
                "storm_id": resolved_sid,
                "source_dataset": obs.get("source_dataset") or "IBTrACS_v04r01",
                "source_column": src_col,
                "source_agency": src_agency,
                "observation_time_utc": t_str,
                "latitude": float(obs.get("lat") or obs.get("latitude")),
                "longitude": float(obs.get("lon") or obs.get("longitude")),
                "target_variable": "max_sustained_surface_wind",
                "wind_speed_knots": w_val,
                "wind_knots": w_val,
                "central_pressure_hpa": float(obs.get("pressure_hpa") or obs.get("central_pressure_hpa"))
                if (obs.get("pressure_hpa") is not None or obs.get("central_pressure_hpa") is not None)
                else None,
                "category": raw_cat,
                "imd_category": raw_cat,
                "averaging_period": avg_period,
                "wind_averaging_period": avg_period,
                "subbasin": obs.get("subbasin") or ("BB" if "Bay of Bengal" in str(storm_detail.get("primary_basin", "")) else ("AS" if "Arabian Sea" in str(storm_detail.get("primary_basin", "")) else "NI")),
                "track_type": obs.get("track_type") or "main",
                "interpolation_status": obs.get("interpolation_status") or "OBSERVED",
                "epistemic_status": "OBSERVED",
            }

            if t_dt <= issue_dt:
                historical_obs.append(norm_obs)
            else:
                retrospective_obs.append(norm_obs)

        if not historical_obs:
            raise ValueError(f"No historical fixes exist for {clean_name} at or before {issue_time_utc}")

        origin_fix = dict(historical_obs[-1])
        # Category safeguard for origin fix:
        if not origin_fix.get("category") or origin_fix.get("category") == "Unknown":
            # Search backwards for latest-known category
            latest_known = None
            for prev in reversed(historical_obs[:-1]):
                if prev.get("category") and prev.get("category") != "Unknown":
                    latest_known = prev.get("category")
                    break
            origin_fix["category"] = latest_known or "Unknown / Insufficient observation data"
            origin_fix["imd_category"] = origin_fix["category"]

        # 2. Authentic Satellite Association (Strictly Causal Selection)
        # Invariants: crop_acquisition_time <= issue_time and 0 <= (issue_time - crop_time) <= max_frame_age
        active_crop_info = None
        satellite_causal_status = "NO_SATELLITE_AVAILABLE"
        rejected_future_crops = []
        max_frame_age_sec = 6 * 3600  # maximum 6-hour archival lookback
        
        crops = [
            f.name
            for f in CROPS_DIR.glob(f"{clean_name}_*.h5")
            if f.is_file() and "CONVLSTM" not in f.name and "EARTH_FIXED" not in f.name
        ]
        crops.sort()

        eligible_crops = []
        from vayumarg.ml.experimental_e2 import get_insat_scan_metadata
        for c in crops:
            parts = c.split("_")
            if len(parts) >= 3 and len(parts[1]) == 8 and len(parts[2]) == 4:
                try:
                    c_dt = datetime.strptime(f"{parts[1]}_{parts[2]}", "%Y%m%d_%H%M").replace(tzinfo=UTC)
                    scan_meta = get_insat_scan_metadata(CROPS_DIR / c, c_dt)
                    scan_end_dt = scan_meta["scan_end_time_utc"]
                    if scan_end_dt is None or scan_meta.get("metadata_provenance_status") != "MEASURED_SOURCE":
                        rejected_future_crops.append({
                            "crop_filename": c,
                            "acquisition_time_utc": c_dt.isoformat(),
                            "scan_start_time_utc": None,
                            "scan_end_time_utc": None,
                            "metadata_provenance_status": scan_meta.get("metadata_provenance_status"),
                            "rejection_reason": "SCAN_END_UNVERIFIED",
                        })
                    elif scan_end_dt <= issue_dt:
                        age_sec = (issue_dt - scan_end_dt).total_seconds()
                        if age_sec <= max_frame_age_sec:
                            eligible_crops.append((c, c_dt, age_sec, scan_meta))
                    else:
                        # Future or incomplete-at-T0 frame strictly rejected by causal shield
                        rejected_future_crops.append({
                            "crop_filename": c,
                            "acquisition_time_utc": c_dt.isoformat(),
                            "scan_start_time_utc": scan_meta["scan_start_time_utc"].isoformat() if scan_meta["scan_start_time_utc"] else None,
                            "scan_end_time_utc": scan_end_dt.isoformat(),
                            "product_creation_time_utc": scan_meta["product_creation_time_utc"].isoformat() if scan_meta["product_creation_time_utc"] else None,
                            "seconds_ahead_of_t0": (scan_end_dt - issue_dt).total_seconds(),
                            "rejection_reason": "FUTURE_OR_INCOMPLETE_SCAN_AT_T0",
                        })
                except Exception:
                    pass

        if eligible_crops:
            # Select the freshest eligible frame (minimum age_sec >= 0), preferring MULTICHANNEL over single-channel TIR1
            eligible_crops.sort(key=lambda x: (x[2], 0 if "MULTICHANNEL" in x[0] else 1))
            best_crop = eligible_crops[0]
            crop_name, crop_time, age_sec, scan_meta = best_crop
            scan_end_dt = scan_meta["scan_end_time_utc"]
            prod_created_dt = scan_meta["product_creation_time_utc"]
            availability_status = "RETROSPECTIVE_HINDCAST"
            crop_path = CROPS_DIR / crop_name
            actual_channels = []
            try:
                import h5py
                with h5py.File(crop_path, "r") as hf:
                    for ch_name, keys in (
                        ("TIR-1", ("coregistered/TIR-1", "native/TIR-1/brightness_temperature_k", "TIR1_brightness_temp_k")),
                        ("TIR-2", ("coregistered/TIR-2", "native/TIR-2/brightness_temperature_k")),
                        ("WV", ("coregistered/WV", "native/WV/brightness_temperature_k")),
                        ("MIR", ("coregistered/MIR", "native/MIR/brightness_temperature_k")),
                    ):
                        if any(k in hf for k in keys):
                            actual_channels.append(ch_name)
            except Exception:
                actual_channels = ["TIR-1"]
            if not actual_channels:
                actual_channels = ["TIR-1"]
            channel_degradation_status = (
                "MULTICHANNEL_COMPLETE"
                if ("TIR-1" in actual_channels and "WV" in actual_channels)
                else "SINGLE_CHANNEL_TIR1_DEGRADED"
            )
            active_crop_info = {
                "storm_id": resolved_sid,
                "crop_filename": crop_name,
                "acquisition_time_utc": crop_time.isoformat(),
                "timestamp_utc": crop_time.isoformat(),
                "time_offset_minutes": -round(age_sec / 60.0, 1),
                "satellite_sensor": "INSAT-3DR",
                "source_dataset": "ISRO_MOSDAC_L1B",
                "source_agency": "ISRO",
                "target_variable": "calibrated_top_of_atmosphere_brightness_temperature",
                "spatial_resolution_km": 4.0,
                "grid_resolution_km": 4.0,
                "physical_extent_km": 804.0,
                "grid_shape": [201, 201],
                "available_channels": actual_channels,
                "supported_channels": actual_channels,
                "channel_degradation_status": channel_degradation_status,
                "scan_start_time_utc": scan_meta["scan_start_time_utc"].isoformat(),
                "scan_end_time_utc": scan_end_dt.isoformat(),
                "product_creation_time_utc": prod_created_dt.isoformat() if prod_created_dt else None,
                "ingestion_time_utc": None,
                "ingestion_availability": "UNVERIFIED",
                "availability_status": availability_status,
                "file_size_bytes": crop_path.stat().st_size,
                "provenance": "ISRO MOSDAC Level-1B Imager (Authentic HDF5)" if len(actual_channels) == 1 else "ISRO MOSDAC Level-1B Imager (Authentic HDF5 Multichannel)",
                "epistemic_status": "OBSERVED",
                "causal_status": "AVAILABLE_HISTORICAL_FRAME",
                "operational_ingest_status": "RETROSPECTIVE_HINDCAST",
            }
            satellite_causal_status = "AVAILABLE_HISTORICAL_FRAME"
        elif rejected_future_crops:
            satellite_causal_status = "FUTURE_FRAME_REJECTED"
        else:
            satellite_causal_status = "NO_SATELLITE_AVAILABLE"

        # 3. Module A: Present-State Satellite Intensity Estimation
        module_a_result = None
        if active_crop_info:
            try:
                engine = SatelliteInferenceEngine()
                crop_fname = active_crop_info["crop_filename"]
                pred = engine.evaluate_insat_crop(clean_name, channel="TIR-1", crop_filename=crop_fname)
                raw_1min = pred.get("predicted_max_sustained_wind_knots", 75.0)
                raw_cat = pred.get("predicted_category_label", "Extremely Severe / Super Cyclone (>=90 kt)")

                # Dual-head discrepancy evaluation
                dual_head_discrepancy = (
                    raw_cat == "Extremely Severe / Super Cyclone (>=90 kt)" and raw_1min < 90.0
                ) or (raw_cat != "Extremely Severe / Super Cyclone (>=90 kt)" and raw_1min >= 90.0)
                dual_head_note = (
                    f"Dual-head discrepancy: Classification head predicted '{raw_cat}', "
                    f"whereas continuous regression head predicted {round(raw_1min, 1)} kt."
                ) if dual_head_discrepancy else None

                # Do not inject hardcoded P13E demonstration ground-truth fixtures into normal replay output
                obs_1min_ref = None
                obs_3min_ref = origin_fix.get("wind_speed_knots")
                native_err = None

                module_a_result = {
                    "status": "SUCCESS",
                    "causal_status": "AVAILABLE_HISTORICAL_FRAME",
                    "rejected_future_crops": rejected_future_crops,
                    "frame_age_seconds": round(age_sec, 1),
                    "operational_ingest_status": "RETROSPECTIVE_ARCHIVAL_ANALYSIS",
                    "storm_id": resolved_sid,
                    "model_id": "satellite_cnn",
                    "architecture": "ResNet-18 IR Single-Channel Dual-Head",
                    "checkpoint_file": "satellite_cnn_best.pt",
                    "source_dataset": "NASA_TC_IR_RETRAINED",
                    "source_agency": "VAYUMARG_AI",
                    "epistemic_status": "EXPERIMENTAL_CROSS_DOMAIN_ESTIMATE",
                    "cross_domain_experimental_flag": True,
                    "cross_domain_status": "EXPERIMENTAL_CROSS_SENSOR_ESTIMATE",
                    "observation_time_utc": active_crop_info["acquisition_time_utc"],
                    "crop_filename": crop_fname,
                    "target_variable": "max_sustained_surface_wind",
                    "wind_averaging_period": "1-min",
                    "wind_unit": "knots",
                    "imd_category_status": "NOT_COMPARABLE",
                    "limitations": (
                        "Model trained on NOAA GOES/Himawari 8-bit IR JPEGs; evaluating on uncalibrated INSAT-3DR HDF5 "
                        "introduces sensor domain shift. Continuous estimate (e.g. 80.3 kt or 95.5 kt) is an experimental "
                        "1-minute sustained wind prediction and must never be interpreted as an official IMD 3-minute sustained wind advisory."
                    ),
                    "intensity": {
                        "predicted_wind_knots": round(raw_1min, 1),
                        "native_averaging_period": "1-min",
                        "wind_unit": "kt",
                        "target_variable": "max_sustained_surface_wind",
                        "predicted_category_name": raw_cat,
                        "imd_category_status": "NOT_COMPARABLE",
                        "category_probabilities": pred.get("category_probabilities", {}),
                        "confidence_interval_knots": None,
                        "confidence_interval_status": "UNAVAILABLE_UNCALIBRATED",
                        "dual_head_discrepancy": dual_head_discrepancy,
                        "dual_head_discrepancy_note": dual_head_note,
                    },
                    "ground_truth_reference": {
                        "available": obs_1min_ref is not None,
                        "jtwc_1min_wind_knots": obs_1min_ref,
                        "imd_3min_wind_knots": obs_3min_ref,
                        "native_error_knots": round(native_err, 1) if native_err is not None else None,
                        "comparability_flag": "DIRECTLY_COMPARABLE_JTWC_ONLY",
                        "scientific_note": (
                            "Model trained on NOAA/JTWC 1-minute sustained wind. "
                            "Direct comparison with IMD 3-minute sustained wind is scientifically unsupported; "
                            "universal scalar conversion (such as 0.88 or 0.94) is invalid across turbulent boundary layers."
                        ),
                        "attribution_correction": (
                            "Verified Model Attribution: The -10.31 kt (Biparjoy) and -23.45 kt (Amphan) errors previously "
                            "cited originated from ConvLSTM auxiliary intensity evaluation. P1.3E CNN T3 benchmark errors are "
                            "-4.7 kt (Biparjoy: 80.3 vs 85.0 kt) and -21.9 kt (Amphan: 76.1 vs 98.0 kt)."
                        ),
                    },
                    "quality_flags": {
                        "cross_sensor_shift": "NASA_GOES_TRAINED_TO_INSAT_EVALUATED",
                        "channel": "TIR-1 (10.8 um)",
                    },
                }
                module_a_result["quality_flags"]["scan_end_time_utc"] = active_crop_info["scan_end_time_utc"]
                try:
                    from vayumarg.ml.experimental_e2 import ExperimentalSatelliteRunner
                    exp_runner = ExperimentalSatelliteRunner()
                    module_a_result["experimental_candidates"] = {
                        cid: exp_runner.predict_insat_crop(cid, CROPS_DIR / crop_fname, ground_truth_jtwc_1min=obs_1min_ref)
                        for cid in ("a1_resnet18_ir1", "a3_resnet18_ir1_wv")
                    }
                except Exception as exp_exc:
                    module_a_result["experimental_candidates_error"] = str(exp_exc)
            except Exception as e:
                module_a_result = {
                    "status": "DEGRADED",
                    "storm_id": resolved_sid,
                    "model_id": "satellite_cnn",
                    "epistemic_status": "UNAVAILABLE",
                    "error_message": str(e),
                }
        else:
            if satellite_causal_status == "FUTURE_FRAME_REJECTED":
                module_a_result = {
                    "status": "NO_CAUSAL_SATELLITE_FRAME",
                    "causal_status": "FUTURE_FRAME_REJECTED",
                    "storm_id": resolved_sid,
                    "epistemic_status": "UNAVAILABLE",
                    "message": "Authentic satellite frames exist for this cyclone but were acquired AFTER forecast issue time T0. Strictly rejected by temporal causal shield.",
                    "rejected_future_crops": rejected_future_crops,
                    "operational_ingest_status": "RETROSPECTIVE_ARCHIVAL_ANALYSIS",
                }
            else:
                module_a_result = {
                    "status": "NO_CAUSAL_SATELLITE_FRAME",
                    "causal_status": "NO_SATELLITE_AVAILABLE",
                    "storm_id": resolved_sid,
                    "epistemic_status": "UNAVAILABLE",
                    "message": "No authentic INSAT Level-1B overpass exists at or before this issue timestamp.",
                    "operational_ingest_status": "RETROSPECTIVE_ARCHIVAL_ANALYSIS",
                }

        # 4. Module B: Trajectory & Future Wind Forecast (+6h, +12h, +24h)
        module_b_result = None
        all_models = {}
        if len(historical_obs) >= 2:
            # Baseline B1: Geodesic Constant-Velocity Extrapolation
            p_prev = historical_obs[-2]
            p_curr = historical_obs[-1]
            dt_hours = max(
                1.0,
                (
                    _parse_utc_datetime(p_curr["observation_time_utc"])
                    - _parse_utc_datetime(p_prev["observation_time_utc"])
                ).total_seconds()
                / 3600.0,
            )

            # Velocity vector
            dx, dy = p_curr["longitude"] - p_prev["longitude"], p_curr["latitude"] - p_prev["latitude"]
            dist_prev_curr = calculate_haversine_distance_km(
                p_prev["latitude"], p_prev["longitude"], p_curr["latitude"], p_curr["longitude"]
            )
            speed_kmh = dist_prev_curr / dt_hours

            # Bearing
            d_lon_rad = math.radians(dx)
            lat1_rad = math.radians(p_prev["latitude"])
            lat2_rad = math.radians(p_curr["latitude"])
            y = math.sin(d_lon_rad) * math.cos(lat2_rad)
            x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(d_lon_rad)
            bearing_deg = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0

            # Compute all models (B0, B1, B2, B3) with continuous trajectories and coastline intersection
            all_models = compute_all_model_trajectories(historical_obs, issue_dt, origin_fix)

            primary_model_key = TRACK_MODEL_ALIAS[model_id]
            if primary_model_key not in all_models:
                raise RuntimeError(
                    f"Requested track model '{model_id}' (resolved '{primary_model_key}') is not available in computed trajectories ({sorted(all_models.keys())})."
                )
            primary_data = all_models[primary_model_key]
            track_ckpt_sha = (
                "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"
                if primary_model_key == "hybrid_residual"
                else (
                    "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986"
                    if primary_model_key == "learned_track_gru"
                    else None
                )
            )

            geojson_fc = build_geojson_feature_collection(all_models, primary_model_id=primary_model_key)

            origin_avg_period = str(origin_fix.get("wind_averaging_period") or ("3-min" if agency.upper() == "IMD" else ("1-min" if agency.upper() == "JTWC" else "unknown")))

            def _format_persistence_wind(req_id: str, pred_source: str, sci_status: str, fb_reason: str | None) -> list[dict[str, Any]]:
                out = []
                for wp in primary_data.get("wind_forecast", []):
                    w_val = wp.get("predicted_wind_knots")
                    out.append({
                        **wp,
                        "wind_model_id": "w0_persistence",
                        "requested_wind_model_id": req_id,
                        "executed_wind_model_id": "w0_persistence",
                        "prediction_source": pred_source,
                        "checkpoint_sha256": None,
                        "target_wind_convention": origin_avg_period,
                        "wind_averaging_period": origin_avg_period,
                        "forecast_valid_time_utc": wp.get("valid_time_utc"),
                        "prediction_kt": w_val,
                        "fallback_reason": fb_reason,
                        "scientific_status": sci_status,
                    })
                return out

            forecast_pts_copy = [dict(p) for p in primary_data["forecast_points"]]
            model_comp_copy = dict(primary_data.get("model_composition") or {})
            if model_comp_copy.get("wind_model_id") == "b0_persistence":
                model_comp_copy["wind_model_id"] = "w0_persistence"

            module_b_result = {
                "status": "SUCCESS",
                "storm_id": resolved_sid,
                "model_id": primary_model_key,
                "requested_model_id": model_id,
                "resolved_model_id": primary_model_key,
                "executed_model_id": primary_model_key,
                "checkpoint_sha256": primary_data.get("checkpoint_sha256") or track_ckpt_sha,
                "model_name": primary_data["model_name"],
                "model_type": primary_data["model_name"],
                "model_composition": model_comp_copy,
                "epistemic_status": primary_data["epistemic_status"],
                "issue_time_utc": issue_time_utc,
                "origin_fix": origin_fix,
                "motion_vector": {
                    "speed_kmh": round(speed_kmh, 1),
                    "bearing_deg": round(bearing_deg, 1),
                    "delta_hours": round(dt_hours, 1),
                },
                "forecast_points": forecast_pts_copy,
                "track_forecast": primary_data.get("track_forecast", []),
                "wind_forecast": _format_persistence_wind("w0_persistence", "PERSISTENCE", "BASELINE", None),
                "continuous_trajectory": primary_data["continuous_trajectory"],
                "landfall_candidate": primary_data["landfall"],
                "all_models": all_models,
                "geojson_trajectories": geojson_fc,
                "wind_model_id": canonical_wind_model_id,
                "requested_wind_model_id": canonical_wind_model_id,
                "executed_wind_model_id": "w0_persistence" if canonical_wind_model_id == "w0_persistence" else None,
                "wind_status": "SUCCESS" if canonical_wind_model_id == "w0_persistence" else "PENDING",
                "wind_checkpoint_sha256": None,
                "wind_model_fallback_reason": None,
            }
            try:
                w_runner = _get_exp_wind_runner()
                imd_only = [
                    o for o in historical_obs
                    if o.get("source_agency") == "IMD" and o.get("wind_averaging_period") == "3-min"
                ]
                wind_input_obs = imd_only if (agency.upper() == "IMD" and imd_only) else historical_obs
                exp_wind = {
                    w_id: w_runner.predict(w_id, wind_input_obs, issue_dt, agency=agency)
                    for w_id in ("imd_lgbm", "imd_compact_gru")
                }
                module_b_result["experimental_wind_comparisons"] = exp_wind
                if canonical_wind_model_id in exp_wind:
                    exp_res = exp_wind[canonical_wind_model_id]
                    if exp_res.get("status") == "SUCCESS":
                        exp_horizons = exp_res.get("horizons", [])
                        exp_ckpt = exp_res.get("checkpoint_sha256")
                        exp_ident = exp_res.get("model_identity", canonical_wind_model_id)
                        primary_wind = []
                        by_lead: dict[int, dict[str, Any]] = {}
                        for h_pt in exp_horizons:
                            w_kt = h_pt["predicted_wind_knots"]
                            imd_cat = classify_imd_category(w_kt)
                            w_entry = {
                                "lead_time_hours": h_pt["lead_time_hours"],
                                "valid_time_utc": h_pt["valid_time_utc"],
                                "forecast_valid_time_utc": h_pt["valid_time_utc"],
                                "predicted_wind_knots": w_kt,
                                "prediction_kt": w_kt,
                                "predicted_imd_category": imd_cat,
                                "wind_model_id": canonical_wind_model_id,
                                "wind_model_name": exp_ident,
                                "wind_model_source": "EXPERIMENTAL_CHECKPOINT",
                                "requested_wind_model_id": canonical_wind_model_id,
                                "executed_wind_model_id": canonical_wind_model_id,
                                "prediction_source": "EXPERIMENTAL_CHECKPOINT",
                                "checkpoint_sha256": exp_ckpt,
                                "target_wind_convention": "3-min",
                                "wind_averaging_period": "3-min",
                                "fallback_reason": None,
                                "scientific_status": "EXPERIMENTAL_CANDIDATE",
                            }
                            primary_wind.append(w_entry)
                            by_lead[int(h_pt["lead_time_hours"])] = w_entry
                        for fp in forecast_pts_copy:
                            matched_w = by_lead.get(int(fp["lead_time_hours"]))
                            if matched_w:
                                fp["predicted_wind_knots"] = matched_w["prediction_kt"]
                                fp["predicted_imd_category"] = matched_w["predicted_imd_category"]
                                fp["wind_model_id"] = canonical_wind_model_id
                        model_comp_copy["wind_model_id"] = canonical_wind_model_id
                        model_comp_copy["wind_model_name"] = exp_ident
                        module_b_result["wind_forecast"] = primary_wind
                        module_b_result["selected_experimental_wind"] = exp_res
                        module_b_result["executed_wind_model_id"] = canonical_wind_model_id
                        module_b_result["wind_checkpoint_sha256"] = exp_ckpt
                        module_b_result["wind_status"] = "SUCCESS"
                    else:
                        reason = exp_res.get("message") or exp_res.get("status", "EXPERIMENTAL_WIND_FAILED")
                        module_b_result["wind_status"] = exp_res.get("status", "EXPERIMENTAL_WIND_FAILED")
                        module_b_result["executed_wind_model_id"] = None
                        module_b_result["wind_forecast"] = []
                        module_b_result["wind_error_message"] = reason
                        module_b_result["wind_model_fallback_reason"] = reason
                        module_b_result["fallback_wind_forecast"] = _format_persistence_wind(
                            canonical_wind_model_id,
                            "FALLBACK_PERSISTENCE",
                            "FALLBACK_BASELINE",
                            reason,
                        )
            except Exception as w_exc:
                err_msg = str(w_exc)
                module_b_result["experimental_wind_error"] = err_msg
                if canonical_wind_model_id in ("imd_lgbm", "imd_compact_gru"):
                    module_b_result["wind_status"] = "EXPERIMENTAL_WIND_ERROR"
                    module_b_result["executed_wind_model_id"] = None
                    module_b_result["wind_forecast"] = []
                    module_b_result["wind_error_message"] = err_msg
                    module_b_result["wind_model_fallback_reason"] = err_msg
                    module_b_result["fallback_wind_forecast"] = _format_persistence_wind(
                        canonical_wind_model_id,
                        "FALLBACK_PERSISTENCE",
                        "FALLBACK_BASELINE",
                        err_msg,
                    )
        else:
            module_b_result = {
                "status": "INSUFFICIENT_HISTORY",
                "storm_id": resolved_sid,
                "epistemic_status": "UNAVAILABLE",
                "message": "At least 2 historical fixes required to calculate forward translational velocity.",
            }

        # 5. Retrospective Verification & Hindsight Errors
        verification_data = None
        if include_verification and module_b_result and module_b_result.get("status") == "SUCCESS":
            v_horizons = []
            model_scorecard = {m_id: {"total_track_error_km": 0.0, "count": 0} for m_id in all_models}

            for f_pt in module_b_result["forecast_points"]:
                h_lead = f_pt["lead_time_hours"]
                target_dt = issue_dt + timedelta(hours=h_lead)

                # Find closest retrospective fix within 3 hours
                matched_gt = None
                min_diff = 3.0 * 3600
                for r_obs in retrospective_obs:
                    r_dt = _parse_utc_datetime(r_obs["observation_time_utc"])
                    diff = abs((r_dt - target_dt).total_seconds())
                    if diff < min_diff:
                        min_diff = diff
                        matched_gt = r_obs

                if matched_gt:
                    t_err = calculate_haversine_distance_km(
                        f_pt["predicted_latitude"],
                        f_pt["predicted_longitude"],
                        matched_gt["latitude"],
                        matched_gt["longitude"],
                    )
                    w_err = None
                    if matched_gt.get("wind_speed_knots") is not None:
                        w_err = f_pt["predicted_wind_knots"] - matched_gt["wind_speed_knots"]

                    # Model comparison for this horizon
                    horizon_comparison = {}
                    best_model_this_lead = None
                    min_lead_err = float("inf")

                    for m_id, m_dict in all_models.items():
                        m_pt = next((p for p in m_dict["forecast_points"] if p["lead_time_hours"] == h_lead), None)
                        if m_pt:
                            m_terr = calculate_haversine_distance_km(
                                m_pt["predicted_latitude"],
                                m_pt["predicted_longitude"],
                                matched_gt["latitude"],
                                matched_gt["longitude"],
                            )
                            m_werr = (m_pt["predicted_wind_knots"] - matched_gt["wind_speed_knots"]) if matched_gt.get("wind_speed_knots") is not None else None
                            horizon_comparison[m_id] = {
                                "model_name": m_dict["model_name"],
                                "track_error_km": round(m_terr, 2),
                                "wind_error_knots": round(m_werr, 2) if m_werr is not None else None,
                            }
                            model_scorecard[m_id]["total_track_error_km"] += m_terr
                            model_scorecard[m_id]["count"] += 1
                            if m_terr < min_lead_err:
                                min_lead_err = m_terr
                                best_model_this_lead = m_id

                    v_horizons.append(
                        {
                            "lead_time_hours": h_lead,
                            "valid_time_utc": f_pt["valid_time_utc"],
                            "observed_status": "OBSERVED",
                            "observed_latitude": matched_gt["latitude"],
                            "observed_longitude": matched_gt["longitude"],
                            "observed_wind_knots": matched_gt.get("wind_speed_knots"),
                            "observed_category": matched_gt.get("imd_category"),
                            "track_error_km": round(t_err, 2),
                            "wind_error_knots": round(w_err, 2) if w_err is not None else None,
                            "model_comparison": horizon_comparison,
                            "best_model": best_model_this_lead,
                            "epistemic_status": "RETROSPECTIVE_VERIFICATION",
                        }
                    )
                else:
                    v_horizons.append(
                        {
                            "lead_time_hours": h_lead,
                            "valid_time_utc": f_pt["valid_time_utc"],
                            "observed_status": "MISSING",
                            "observed_latitude": None,
                            "observed_longitude": None,
                            "observed_wind_knots": None,
                            "observed_category": None,
                            "track_error_km": None,
                            "wind_error_knots": None,
                            "model_comparison": {},
                            "best_model": None,
                            "epistemic_status": "RETROSPECTIVE_VERIFICATION_UNAVAILABLE",
                            "note": "No ground-truth observation available within +/- 3 hours of valid time (storm dissipation or unobserved interval).",
                        }
                    )

            # Determine best overall model across horizons
            best_overall = None
            lowest_mean = float("inf")
            model_summary = {}
            for m_id, sc in model_scorecard.items():
                if sc["count"] > 0:
                    mean_e = sc["total_track_error_km"] / sc["count"]
                    model_summary[m_id] = {
                        "model_name": all_models[m_id]["model_name"],
                        "mean_track_error_km": round(mean_e, 2),
                        "eval_points": sc["count"],
                    }
                    if mean_e < lowest_mean:
                        lowest_mean = mean_e
                        best_overall = m_id

            verification_data = {
                "evaluation_mode": "RETROSPECTIVE_VERIFICATION",
                "epistemic_status": "RETROSPECTIVE_VERIFICATION",
                "verification_agency": agency,
                "disclaimer": (
                    "Retrospective verification scores measure historical hindsight error against best-track records. "
                    "They are diagnostic and do not represent a calibrated forward predictive guarantee."
                ),
                "horizons": v_horizons,
                "model_summary": model_summary,
                "best_overall_model": best_overall,
            }

        return {
            "storm_name": resolved_name,
            "storm_id": resolved_sid,
            "display_name": display_name,
            "canonical_sid": resolved_sid,
            "season_year": storm_detail.get("season_year"),
            "ocean_basin": storm_detail.get("primary_basin", "North Indian Ocean (NI)"),
            "issue_time_utc": issue_time_utc,
            "origin_fix": origin_fix,
            "historical_observations_count": len(historical_obs),
            "historical_track": historical_obs,
            "active_satellite_frame": active_crop_info,
            "module_a": module_a_result,
            "module_b": module_b_result,
            "verification": verification_data,
        }
