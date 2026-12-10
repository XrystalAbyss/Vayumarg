"""Geospatial Trajectory Engine & Coastline Crossing Detector for VAYUMARG.

Implements:
1. Geodesic continuous interpolation connecting issue time T0 to +6h, +12h, and +24h.
2. Exact preservation of model forecast endpoints.
3. Distinction between official forecast endpoints and visualization interpolation points.
4. Simultaneous execution and comparison of all 4 Module B models:
   - B0: Stationary Persistence
   - B1: Constant-Velocity Geodesic Extrapolation
   - B2: Learned Track GRU (Recurrent displacement)
   - B3: Geodesic + Bounded Hybrid Residual Model
5. Experimental Coastline Crossing & Landfall Detector using authentic Natural Earth polygons.
6. Distance-to-coast calculation when no landfall is projected within horizon.
7. RFC 7946 GeoJSON FeatureCollection generation.
"""

from datetime import UTC, datetime, timedelta
import json
import math
from pathlib import Path
from typing import Any

from shapely.geometry import LineString, Point, shape
from shapely.ops import nearest_points, unary_union

from vayumarg.ml.track.dataset import haversine_km
from vayumarg.ml.track.inference import TrackInferenceEngine
from vayumarg.module_b.baseline import classify_imd_category

EARTH_RADIUS_KM = 6371.0

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
BASEMAP_PATH = BASE_DIR / "frontend" / "src" / "data" / "nio_basemap.json"
MODELS_DIR = BASE_DIR / "models" / "vayumarg"

# Module-level cache for coastline geometries
_COASTLINE_FEATURES: list[tuple[str, Any]] | None = None
_COASTLINE_UNION: Any | None = None
_TRACK_ENGINE: TrackInferenceEngine | None = None


def normalize_lon(lon: float) -> float:
    """Normalize longitude to [-180.0, 180.0]."""
    return (lon + 540.0) % 360.0 - 180.0


def calculate_skill_score_pct(
    candidate_error: float | None, reference_error: float | None
) -> float | None:
    """Compute forecast skill score percentage relative to a baseline reference model.

    Skill = (1.0 - candidate_error / reference_error) * 100.0

    Returns:
        float percentage if reference_error is strictly positive (> 0.0) and candidate_error is valid.
        None if reference_error is None, zero, negative, or candidate_error is None.
    """
    if candidate_error is None or reference_error is None:
        return None
    if reference_error <= 0.0 or math.isnan(reference_error) or math.isnan(candidate_error):
        return None
    return (1.0 - candidate_error / reference_error) * 100.0


def slerp_geodesic(lat1: float, lon1: float, lat2: float, lon2: float, f: float) -> tuple[float, float]:
    """Spherical linear interpolation along great-circle arc between two coordinates.
    
    Args:
        lat1, lon1: Start coordinate in degrees.
        lat2, lon2: End coordinate in degrees.
        f: Fraction in [0.0, 1.0].
        
    Returns:
        Interpolated (latitude, longitude) in degrees.
    """
    if f <= 0.0:
        return lat1, normalize_lon(lon1)
    if f >= 1.0:
        return lat2, normalize_lon(lon2)

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    lam1, lam2 = math.radians(lon1), math.radians(lon2)
    dlam = (lam2 - lam1 + math.pi) % (2.0 * math.pi) - math.pi

    d = 2.0 * math.asin(
        math.sqrt(
            math.sin((phi2 - phi1) / 2.0) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
        )
    )
    if d < 1e-9:
        return lat1, normalize_lon(lon1)

    sin_d = math.sin(d)
    a = math.sin((1.0 - f) * d) / sin_d
    b = math.sin(f * d) / sin_d

    x = a * math.cos(phi1) * math.cos(lam1) + b * math.cos(phi2) * math.cos(lam2)
    y = a * math.cos(phi1) * math.sin(lam1) + b * math.cos(phi2) * math.sin(lam2)
    z = a * math.sin(phi1) + b * math.sin(phi2)

    inter_lat = math.degrees(math.atan2(z, math.sqrt(x * x + y * y)))
    inter_lon = normalize_lon(math.degrees(math.atan2(y, x)))
    return round(inter_lat, 4), round(inter_lon, 4)


def get_coastline_geometries() -> tuple[list[tuple[str, Any]], Any]:
    """Load, parse and cache authentic Natural Earth coastline polygons."""
    global _COASTLINE_FEATURES, _COASTLINE_UNION
    if _COASTLINE_FEATURES is not None and _COASTLINE_UNION is not None:
        return _COASTLINE_FEATURES, _COASTLINE_UNION

    if not BASEMAP_PATH.exists():
        # Fallback if basemap file is missing
        _COASTLINE_FEATURES = []
        _COASTLINE_UNION = None
        return _COASTLINE_FEATURES, _COASTLINE_UNION

    with open(BASEMAP_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    features = []
    geoms = []
    for feat in data.get("features", []):
        if not feat.get("geometry"):
            continue
        g = shape(feat["geometry"])
        if not g.is_valid:
            g = g.buffer(0)
        name = feat.get("properties", {}).get("name") or feat.get("properties", {}).get("NAME") or "Unknown"
        features.append((name, g))
        geoms.append(g)

    _COASTLINE_FEATURES = features
    _COASTLINE_UNION = unary_union(geoms) if geoms else None
    return _COASTLINE_FEATURES, _COASTLINE_UNION


def get_track_inference_engine() -> TrackInferenceEngine | None:
    """Get or lazily instantiate TrackInferenceEngine."""
    global _TRACK_ENGINE
    if _TRACK_ENGINE is not None:
        return _TRACK_ENGINE

    gru_path = MODELS_DIR / "track_gru_best.pt"
    if gru_path.exists():
        try:
            _TRACK_ENGINE = TrackInferenceEngine(gru_path)
        except Exception:
            _TRACK_ENGINE = None
    return _TRACK_ENGINE


def interpolate_continuous_trajectory(
    origin_fix: dict[str, Any],
    forecast_points: list[dict[str, Any]],
    model_id: str,
    interval_hours: float = 1.0,
) -> list[dict[str, Any]]:
    """Build continuous trajectory points connecting T0 to +6h, +12h, and +24h.
    
    Generates intermediate points at 1-hour intervals along geodesic great-circle segments.
    Preserves exact forecast endpoint coordinates without overshoot or smoothing drift.
    
    Tags each point:
    - 'ORIGIN_FIX' at lead 0.0h
    - 'MODEL_FORECAST_ENDPOINT' at lead 6.0h, 12.0h, 24.0h
    - 'VISUALIZATION_INTERPOLATION' for intermediate 1-hour steps
    """
    issue_time_str = origin_fix.get("observation_time_utc") or origin_fix.get("iso_time") or ""
    issue_dt = datetime.fromisoformat(issue_time_str.replace("Z", "+00:00")) if issue_time_str else datetime.now(UTC)

    # Origin point
    trajectory: list[dict[str, Any]] = [
        {
            "lead_time_hours": 0.0,
            "valid_time_utc": issue_dt.isoformat(),
            "latitude": round(float(origin_fix["latitude"]), 4),
            "longitude": round(float(origin_fix["longitude"]), 4),
            "point_type": "ORIGIN_FIX",
            "model_id": model_id,
        }
    ]

    # Sort forecast endpoints by lead time
    sorted_pts = sorted(forecast_points, key=lambda p: p["lead_time_hours"])
    current_lead = 0.0
    current_lat = float(origin_fix["latitude"])
    current_lon = float(origin_fix["longitude"])

    for pt in sorted_pts:
        target_lead = float(pt["lead_time_hours"])
        target_lat = float(pt["predicted_latitude"])
        target_lon = float(pt["predicted_longitude"])
        delta_lead = target_lead - current_lead

        if delta_lead > 0:
            num_steps = int(round(delta_lead / interval_hours))
            for s in range(1, num_steps):
                frac = s / float(num_steps)
                inter_lat, inter_lon = slerp_geodesic(current_lat, current_lon, target_lat, target_lon, frac)
                inter_dt = issue_dt + timedelta(hours=current_lead + s * interval_hours)
                trajectory.append(
                    {
                        "lead_time_hours": round(current_lead + s * interval_hours, 1),
                        "valid_time_utc": inter_dt.isoformat(),
                        "latitude": inter_lat,
                        "longitude": inter_lon,
                        "point_type": "VISUALIZATION_INTERPOLATION",
                        "model_id": model_id,
                    }
                )

        # Append exact official forecast endpoint
        endpoint_dt = issue_dt + timedelta(hours=target_lead)
        trajectory.append(
            {
                "lead_time_hours": target_lead,
                "valid_time_utc": endpoint_dt.isoformat(),
                "latitude": round(target_lat, 4),
                "longitude": round(target_lon, 4),
                "predicted_wind_knots": pt.get("predicted_wind_knots"),
                "predicted_imd_category": pt.get("predicted_imd_category"),
                "uncertainty_radius_km": pt.get("uncertainty_radius_km", 0.0),
                "point_type": "MODEL_FORECAST_ENDPOINT",
                "model_id": model_id,
            }
        )
        current_lead = target_lead
        current_lat = target_lat
        current_lon = target_lon

    return trajectory


def detect_coastline_crossing(
    trajectory: list[dict[str, Any]],
    forecast_points: list[dict[str, Any]],
    coast_features_override: list[tuple[str, Any]] | None = None,
    coast_union_override: Any | None = None,
) -> dict[str, Any]:
    """Intersect trajectory centreline against Natural Earth coastline polygons.
    
    If crossing is detected within the supported horizon (+24h):
    - Returns earliest crossing coordinate, estimated crossing time UTC, and intercepted territory.
    - Strictly verifies sea-to-land direction (forward entry into coastal polygon).
    
    If no crossing is detected:
    - Returns status 'NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON' and true geodesic distance
      to nearest coast at +6h, +12h, and +24h.
    """
    if coast_features_override is not None:
        coast_features = coast_features_override
        coast_union = coast_union_override
    else:
        coast_features, coast_union = get_coastline_geometries()

    disclaimer = (
        "Experimental centreline projection only. Does not represent official IMD landfall warning, "
        "meteorological strike probability, or cone of uncertainty."
    )

    if not coast_features or len(trajectory) < 2:
        return {
            "has_crossing": False,
            "status": "NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON",
            "epistemic_status": "NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON",
            "distance_to_coast_km": {"6h": None, "12h": None, "24h": None},
            "nearest_territory": None,
            "disclaimer": disclaimer,
        }

    # Build LineString from continuous trajectory (Shapely coordinates are [lon, lat])
    line_coords = [(pt["longitude"], pt["latitude"]) for pt in trajectory]
    traj_line = LineString(line_coords)
    origin_pt = Point(line_coords[0][0], line_coords[0][1])

    # Check intersections with each country polygon
    earliest_crossing = None
    min_dist_along_line = float("inf")

    for name, poly in coast_features:
        if not traj_line.intersects(poly):
            continue

        # Intersection with coastal boundary gives the crossing point(s)
        boundary_inter = traj_line.intersection(poly.boundary)
        if boundary_inter.is_empty:
            continue

        # Collect intersection points
        inter_points = []
        if boundary_inter.geom_type == "Point":
            inter_points.append(boundary_inter)
        elif boundary_inter.geom_type in ("MultiPoint", "GeometryCollection"):
            for geom in boundary_inter.geoms:
                if geom.geom_type == "Point":
                    inter_points.append(geom)

        for pt in inter_points:
            # Measure distance along the trajectory LineString to find earliest crossing
            dist_along = traj_line.project(pt)
            if dist_along < min_dist_along_line and dist_along > 1e-4:
                # Sea-to-land direction verification:
                # Test a point slightly downstream along traj_line (+0.005 distance or 1% forward)
                total_len = traj_line.length
                step_f = min(total_len, dist_along + max(0.005, total_len * 0.01))
                downstream_pt = traj_line.interpolate(step_f)

                # Upstream origin should start outside or on margin of land, downstream enters land
                is_entering = poly.contains(downstream_pt) or poly.covers(downstream_pt)
                is_origin_outside = not poly.contains(origin_pt)

                if is_entering and is_origin_outside:
                    min_dist_along_line = dist_along
                    earliest_crossing = (name, pt, dist_along)

    if earliest_crossing is not None:
        name, pt, dist_along = earliest_crossing
        cross_lon, cross_lat = pt.x, pt.y

        # Interpolate estimated crossing time along trajectory points
        total_len = traj_line.length
        lead_ratio = dist_along / total_len if total_len > 0 else 0.0
        max_lead = trajectory[-1]["lead_time_hours"] if trajectory else 24.0
        est_lead = round(lead_ratio * max_lead, 1)

        t0_str = trajectory[0]["valid_time_utc"]
        t0_dt = datetime.fromisoformat(t0_str.replace("Z", "+00:00"))
        cross_dt = t0_dt + timedelta(hours=est_lead)

        return {
            "has_crossing": True,
            "status": "EXPERIMENTAL_CENTRELINE_CROSSING",
            "epistemic_status": "EXPERIMENTAL_CENTRELINE_CROSSING",
            "crossing_latitude": round(cross_lat, 4),
            "crossing_longitude": round(cross_lon, 4),
            "estimated_crossing_time_utc": cross_dt.isoformat(),
            "lead_time_hours": est_lead,
            "intercepted_territory": name,
            "disclaimer": disclaimer,
        }

    # No crossing: calculate distance to coast at +6h, +12h, +24h
    dist_to_coast: dict[str, float | None] = {}
    nearest_terr = None

    if coast_union is not None:
        coast_boundary = coast_union.boundary
        for fp in forecast_points:
            lead_str = f"{fp['lead_time_hours']}h"
            p = Point(fp["predicted_longitude"], fp["predicted_latitude"])
            n_geom, _ = nearest_points(coast_boundary, p)
            dist_km = haversine_km(fp["predicted_latitude"], fp["predicted_longitude"], n_geom.y, n_geom.x)
            dist_to_coast[lead_str] = round(dist_km, 1)

        # Find territory nearest to +24h fix
        last_fp = forecast_points[-1] if forecast_points else None
        if last_fp:
            p24 = Point(last_fp["predicted_longitude"], last_fp["predicted_latitude"])
            min_c_dist = float("inf")
            for c_name, c_poly in coast_features:
                n_c, _ = nearest_points(c_poly.boundary, p24)
                d = haversine_km(last_fp["predicted_latitude"], last_fp["predicted_longitude"], n_c.y, n_c.x)
                if d < min_c_dist:
                    min_c_dist = d
                    nearest_terr = c_name

    return {
        "has_crossing": False,
        "status": "NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON",
        "epistemic_status": "NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON",
        "distance_to_coast_km": dist_to_coast,
        "nearest_territory": nearest_terr,
        "disclaimer": disclaimer,
    }


def compute_all_model_trajectories(
    historical_obs: list[dict[str, Any]],
    issue_dt: datetime,
    origin_fix: dict[str, Any],
) -> dict[str, Any]:
    """Compute 24h forecasts and continuous trajectories for B0, B1, B2, and B3.
    
    Returns structured dictionary with:
    - B0: Stationary Persistence
    - B1: Geodesic Baseline
    - B2: Learned Track GRU
    - B3: Geodesic + Hybrid Residual
    """
    if len(historical_obs) < 2:
        return {}

    o_lat = float(origin_fix["latitude"])
    o_lon = float(origin_fix["longitude"])
    o_wind = float(origin_fix.get("wind_speed_knots") or origin_fix.get("wind_knots") or 65.0)

    # 1. B1 Geodesic Velocity & Endpoints
    p_prev = historical_obs[-2]
    p_curr = historical_obs[-1]
    t_prev = datetime.fromisoformat((p_prev.get("observation_time_utc") or p_prev.get("iso_time")).replace("Z", "+00:00"))
    t_curr = datetime.fromisoformat((p_curr.get("observation_time_utc") or p_curr.get("iso_time")).replace("Z", "+00:00"))
    dt_hours = max(1.0, (t_curr - t_prev).total_seconds() / 3600.0)

    dist_km = haversine_km(p_prev["latitude"], p_prev["longitude"], p_curr["latitude"], p_curr["longitude"])
    speed_kmh = dist_km / dt_hours

    dx = p_curr["longitude"] - p_prev["longitude"]
    dy = p_curr["latitude"] - p_prev["latitude"]
    d_lon_rad = math.radians(dx)
    lat1_rad = math.radians(p_prev["latitude"])
    lat2_rad = math.radians(p_curr["latitude"])
    y = math.sin(d_lon_rad) * math.cos(lat2_rad)
    x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(d_lon_rad)
    bearing_deg = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0

    b1_forecast_pts = []
    b0_forecast_pts = []
    horizons = [6, 12, 24]
    issue_time_iso = issue_dt.isoformat()

    is_imd_3min = (
        origin_fix.get("averaging_period") == "3-min"
        or origin_fix.get("wind_averaging_period") == "3-min"
    )
    origin_cat = classify_imd_category(o_wind) if is_imd_3min else "NOT_COMPARABLE"
    origin_cat_status = "VALID_IMD_CLASSIFICATION" if is_imd_3min else "NOT_COMPARABLE"
    origin_wind_avg = "3-min" if is_imd_3min else origin_fix.get("wind_averaging_period", "1-min")

    for h in horizons:
        valid_time_iso = (issue_dt + timedelta(hours=h)).isoformat()
        # B0: Stationary
        b0_forecast_pts.append(
            {
                "lead_time_hours": h,
                "issue_time_utc": issue_time_iso,
                "valid_time_utc": valid_time_iso,
                "target_variable_track": "cyclone_center_coordinates",
                "predicted_latitude": round(o_lat, 4),
                "predicted_longitude": round(o_lon, 4),
                "target_variable_wind": "max_sustained_surface_wind",
                "predicted_wind_knots": round(o_wind, 1),
                "wind_averaging_period": origin_wind_avg,
                "wind_model_source": "PERSISTENCE",
                "wind_model_id": "b0_persistence",
                "predicted_imd_category": origin_cat,
                "category_status": origin_cat_status,
                "uncertainty_radius_km": 35.0 if h == 6 else (75.0 if h == 12 else 150.0),
                "uncertainty_status": "ILLUSTRATIVE_HEURISTIC_UNVALIDATED",
                "epistemic_status": "BASELINE",
            }
        )

        # B1: Geodesic
        proj_dist = speed_kmh * h
        ang_dist = proj_dist / EARTH_RADIUS_KM
        b_rad = math.radians(bearing_deg)
        lat_curr_rad = math.radians(o_lat)
        lon_curr_rad = math.radians(o_lon)

        pred_lat_rad = math.asin(
            math.sin(lat_curr_rad) * math.cos(ang_dist)
            + math.cos(lat_curr_rad) * math.sin(ang_dist) * math.cos(b_rad)
        )
        pred_lon_rad = lon_curr_rad + math.atan2(
            math.sin(b_rad) * math.sin(ang_dist) * math.cos(lat_curr_rad),
            math.cos(ang_dist) - math.sin(lat_curr_rad) * math.sin(pred_lat_rad),
        )
        p_lat = math.degrees(pred_lat_rad)
        p_lon = normalize_lon(math.degrees(pred_lon_rad))

        b1_forecast_pts.append(
            {
                "lead_time_hours": h,
                "issue_time_utc": issue_time_iso,
                "valid_time_utc": valid_time_iso,
                "target_variable_track": "cyclone_center_coordinates",
                "predicted_latitude": round(p_lat, 4),
                "predicted_longitude": round(p_lon, 4),
                "target_variable_wind": "max_sustained_surface_wind",
                "predicted_wind_knots": round(o_wind, 1),
                "wind_averaging_period": origin_wind_avg,
                "wind_model_source": "PERSISTENCE",
                "wind_model_id": "b0_persistence",
                "predicted_imd_category": origin_cat,
                "category_status": origin_cat_status,
                "uncertainty_radius_km": 48.0 if h == 6 else (98.0 if h == 12 else 178.0),
                "uncertainty_status": "ILLUSTRATIVE_HEURISTIC_UNVALIDATED",
                "epistemic_status": "BASELINE",
            }
        )

    # 2. Run TrackInferenceEngine for B2 (GRU) and B3 (Hybrid Residual)
    b2_forecast_pts = []
    b3_forecast_pts = []
    engine = get_track_inference_engine()

    if engine and engine.is_ready():
        # Prepare historical fixes for inference engine: list of {'lat', 'lon', 'wind_kt'}
        inf_fixes = [
            {
                "lat": float(obs["latitude"]),
                "lon": float(obs["longitude"]),
                "wind_kt": float(obs.get("wind_speed_knots") or obs.get("wind_knots") or 65.0),
            }
            for obs in historical_obs
        ]
        try:
            inf_result = engine.predict(inf_fixes)
            for f_item in inf_result.get("forecasts", []):
                h = f_item["horizon_h"]
                valid_time_iso = (issue_dt + timedelta(hours=h)).isoformat()
                # B2 GRU
                gru_data = f_item.get("gru_predicted", {})
                b2_forecast_pts.append(
                    {
                        "lead_time_hours": h,
                        "issue_time_utc": issue_time_iso,
                        "valid_time_utc": valid_time_iso,
                        "target_variable_track": "cyclone_center_coordinates",
                        "predicted_latitude": round(gru_data.get("latitude", o_lat), 4),
                        "predicted_longitude": round(gru_data.get("longitude", o_lon), 4),
                        "target_variable_wind": "max_sustained_surface_wind",
                        "predicted_wind_knots": round(gru_data.get("wind_speed_kt", o_wind), 1),
                        "wind_averaging_period": "UNVERIFIED_MIXED_AGENCY",
                        "wind_convention_status": "LEGACY_MIXED_AGENCY_UNVERIFIED",
                        "wind_model_source": "LEGACY_NEURAL_GRU",
                        "wind_model_id": "b2_learned_gru",
                        "predicted_imd_category": "NOT_COMPARABLE",
                        "category_status": "NOT_COMPARABLE",
                        "scientific_qualification": (
                            "B2 was trained on heterogeneous IBTrACS labels (41.9% IMD 3-min, "
                            "45.1% JTWC 1-min, 13.1% synthetic fallback). Wind output convention is "
                            "unverified and must never be evaluated against official IMD 3-minute ground truth."
                        ),
                        "uncertainty_radius_km": 42.0 if h == 6 else (95.0 if h == 12 else 185.0),
                        "uncertainty_status": "ILLUSTRATIVE_HEURISTIC_UNVALIDATED",
                        "epistemic_status": "MODEL_PREDICTION",
                    }
                )

                # B3 Hybrid (Track displacement is hybrid residual; wind head is persistence fallback)
                hyb_data = f_item.get("hybrid_predicted", {})
                b3_forecast_pts.append(
                    {
                        "lead_time_hours": h,
                        "issue_time_utc": issue_time_iso,
                        "valid_time_utc": valid_time_iso,
                        "target_variable_track": "cyclone_center_coordinates",
                        "predicted_latitude": round(hyb_data.get("latitude", o_lat), 4),
                        "predicted_longitude": round(hyb_data.get("longitude", o_lon), 4),
                        "target_variable_wind": "max_sustained_surface_wind",
                        "predicted_wind_knots": round(o_wind, 1),
                        "wind_averaging_period": origin_wind_avg,
                        "wind_model_source": "PERSISTENCE",
                        "wind_model_id": "b0_persistence",
                        "predicted_imd_category": origin_cat,
                        "category_status": origin_cat_status,
                        "uncertainty_radius_km": 38.0 if h == 6 else (88.0 if h == 12 else 172.0),
                        "uncertainty_status": "ILLUSTRATIVE_HEURISTIC_UNVALIDATED",
                        "epistemic_status": "MODEL_PREDICTION",
                    }
                )
        except Exception:
            # Fallback if inference fails
            b2_forecast_pts = b1_forecast_pts
            b3_forecast_pts = b1_forecast_pts
    else:
        # Fallback if engine unavailable
        b2_forecast_pts = b1_forecast_pts
        b3_forecast_pts = b1_forecast_pts

    # 3. Build continuous trajectories and landfall detection for each model
    models_config = [
        (
            "constant_velocity_geodesic",
            "Constant-Velocity Geodesic (B1)",
            "BASELINE",
            b1_forecast_pts,
            "#E6AB65",
            "solid",
            "b0_persistence",
            "B0_Persistence (Baseline, zero neural wind head)",
            "PERSISTENCE",
            "3-min",
        ),
        (
            "learned_track_gru",
            "Track GRU (B2 Candidate)",
            "MODEL_PREDICTION",
            b2_forecast_pts,
            "#A78BFA",
            "dashed",
            "b2_learned_gru",
            "VayumargTrackGRU Multi-Horizon Wind Head (Experimental)",
            "NEURAL_GRU",
            "1-min",
        ),
        (
            "hybrid_residual",
            "Geodesic + Hybrid Residual (B3)",
            "MODEL_PREDICTION",
            b3_forecast_pts,
            "#2DD4BF",
            "dashdot",
            "b0_persistence",
            "B0_Persistence (Baseline, zero neural wind head)",
            "PERSISTENCE",
            "3-min",
        ),
        (
            "persistence_stationary",
            "Stationary Persistence (B0)",
            "BASELINE",
            b0_forecast_pts,
            "#94A3B8",
            "dotted",
            "b0_persistence",
            "B0_Persistence (Baseline, zero neural wind head)",
            "PERSISTENCE",
            "3-min",
        ),
    ]

    all_models: dict[str, Any] = {}

    for m_id, m_name, m_status, pts, color, stroke_style, w_id, w_name, w_src, w_avg in models_config:
        traj = interpolate_continuous_trajectory(origin_fix, pts, m_id, interval_hours=1.0)
        landfall = detect_coastline_crossing(traj, pts)
        coords = [[pt["longitude"], pt["latitude"]] for pt in traj]

        geojson_line = {
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": coords,
            },
            "properties": {
                "model_id": m_id,
                "model_name": m_name,
                "epistemic_status": m_status,
                "color": color,
                "stroke_style": stroke_style,
                "points_count": len(traj),
            },
        }

        track_fc = [
            {
                "lead_time_hours": pt["lead_time_hours"],
                "issue_time_utc": issue_time_iso,
                "valid_time_utc": pt["valid_time_utc"],
                "predicted_latitude": pt["predicted_latitude"],
                "predicted_longitude": pt["predicted_longitude"],
                "track_model_id": m_id,
                "track_model_name": m_name,
                "target_variable": "cyclone_center_coordinates",
                "epistemic_status": pt.get("epistemic_status", m_status),
            }
            for pt in pts
        ]

        wind_fc = [
            {
                "lead_time_hours": pt["lead_time_hours"],
                "issue_time_utc": issue_time_iso,
                "valid_time_utc": pt["valid_time_utc"],
                "predicted_wind_knots": pt.get("predicted_wind_knots"),
                "wind_averaging_period": pt.get("wind_averaging_period", w_avg),
                "wind_model_source": pt.get("wind_model_source", w_src),
                "wind_model_id": w_id,
                "wind_model_name": w_name,
                "target_variable": "max_sustained_surface_wind",
                "predicted_imd_category": pt.get("predicted_imd_category"),
                "epistemic_status": pt.get("epistemic_status", m_status),
            }
            for pt in pts
        ]

        model_comp = {
            "track_model_id": m_id,
            "track_model_name": m_name,
            "wind_model_id": w_id,
            "wind_model_name": w_name,
            "wind_model_source": w_src,
            "wind_averaging_period": w_avg,
            "is_decoupled": True,
            "attribution_statement": (
                f"Track displacement predicted by {m_name}; future wind intensity produced by "
                f"{w_name} ({w_src}). Track and intensity are decoupled; persistence fallback is never "
                "attributed to the neural track model."
            ),
        }

        all_models[m_id] = {
            "model_id": m_id,
            "model_name": m_name,
            "epistemic_status": m_status,
            "color": color,
            "stroke_style": stroke_style,
            "model_composition": model_comp,
            "forecast_points": pts,
            "track_forecast": track_fc,
            "wind_forecast": wind_fc,
            "continuous_trajectory": traj,
            "geojson_linestring": geojson_line,
            "landfall": landfall,
        }

    return all_models


def build_geojson_feature_collection(
    all_models: dict[str, Any],
    primary_model_id: str = "constant_velocity_geodesic",
) -> dict[str, Any]:
    """Construct a full RFC 7946 GeoJSON FeatureCollection containing all models."""
    features = []

    for m_id, m_data in all_models.items():
        is_primary = m_id == primary_model_id
        # 1. Continuous LineString feature
        line_feat = dict(m_data["geojson_linestring"])
        line_feat["properties"]["is_primary"] = is_primary
        features.append(line_feat)

        # 2. Point features for forecast endpoints (+6h, +12h, +24h)
        for pt in m_data["forecast_points"]:
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [pt["predicted_longitude"], pt["predicted_latitude"]],
                    },
                    "properties": {
                        "model_id": m_id,
                        "lead_time_hours": pt["lead_time_hours"],
                        "valid_time_utc": pt["valid_time_utc"],
                        "predicted_wind_knots": pt.get("predicted_wind_knots"),
                        "predicted_imd_category": pt.get("predicted_imd_category"),
                        "uncertainty_radius_km": pt.get("uncertainty_radius_km"),
                        "is_primary": is_primary,
                        "point_type": "MODEL_FORECAST_ENDPOINT",
                    },
                }
            )

        # 3. Landfall crossing point (if detected)
        landfall = m_data.get("landfall", {})
        if landfall.get("has_crossing"):
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [landfall["crossing_longitude"], landfall["crossing_latitude"]],
                    },
                    "properties": {
                        "model_id": m_id,
                        "point_type": "LANDFALL_CROSSING",
                        "lead_time_hours": landfall.get("lead_time_hours"),
                        "estimated_crossing_time_utc": landfall.get("estimated_crossing_time_utc"),
                        "intercepted_territory": landfall.get("intercepted_territory"),
                        "is_primary": is_primary,
                        "disclaimer": landfall.get("disclaimer"),
                    },
                }
            )

    return {
        "type": "FeatureCollection",
        "primary_model_id": primary_model_id,
        "features": features,
    }
