"""Cyclone metadata, track queries, and catalog service.

Provides robust multi-agency historical observations with automatic fallback to offline demonstration caches.
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import func, select

from vayumarg.database.engine import get_db_session
from vayumarg.database.schema import Storm, StormAlias, TrackObservation
from vayumarg.services.nio_basin import refine_basin
from vayumarg.module_b.forecast_engine import (
    resolve_storm_in_database,
    validate_and_clean_observations,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DATA_DIR = BASE_DIR / "data"
CROPS_DIR = DATA_DIR / "processed" / "satellite" / "crops"
DEMO_CACHE_DIR = DATA_DIR / "demo_cache"

# Curated reference cyclones
TARGET_STORMS = [
    {
        "name": "AMPHAN",
        "sid": "2020136N10088",
        "year": 2020,
        "crop": "AMPHAN_20200519_2358_MULTICHANNEL.h5",
        "sensor": "INSAT-3DR",
        "basin": "Bay of Bengal (BB)",
    },
    {
        "name": "BIPARJOY",
        "sid": "2023156N10067",
        "year": 2023,
        "crop": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
        "sensor": "INSAT-3DR",
        "basin": "Arabian Sea (AS)",
    },
    {
        "name": "REMAL",
        "sid": "2024145N14087",
        "year": 2024,
        "crop": "REMAL_20240526_1802_MULTICHANNEL.h5",
        "sensor": "INSAT-3DR",
        "basin": "Bay of Bengal (BB)",
    },
    {
        "name": "DANA",
        "sid": "2024295N15092",
        "year": 2024,
        "crop": "DANA_20241025_2330_MULTICHANNEL.h5",
        "sensor": "INSAT-3DS",
        "basin": "Bay of Bengal (BB)",
    },
    {
        "name": "MOCHA",
        "sid": "2023129N08091",
        "year": 2023,
        "crop": None,
        "sensor": "INSAT-3DR",
        "basin": "Bay of Bengal (BB)",
    },
    {
        "name": "TAUKTAE",
        "sid": "2021133N10071",
        "year": 2021,
        "crop": None,
        "sensor": "INSAT-3D",
        "basin": "Arabian Sea (AS)",
    },
    {
        "name": "YAAS",
        "sid": "2021143N15090",
        "year": 2021,
        "crop": None,
        "sensor": "INSAT-3D",
        "basin": "Bay of Bengal (BB)",
    },
    {
        "name": "FANI",
        "sid": "2019116N02090",
        "year": 2019,
        "crop": "FANI_20190502_2358_MULTICHANNEL.h5",
        "sensor": "INSAT-3D",
        "basin": "Bay of Bengal (BB)",
    },
    {
        "name": "FENGAL",
        "sid": "2024329N04089",
        "year": 2024,
        "crop": None,
        "sensor": "INSAT-3DS",
        "basin": "Bay of Bengal (BB)",
    },
]

STORM_REGISTRY: dict[str, dict[str, Any]] = {}
ACTIVE_TEST_COHORT_SIDS: set[str] = set()
MANIFEST_DATA: dict[str, Any] = {}

MANIFEST_PATH = DATA_DIR / "manifests" / "g24_historical_coverage_manifest.json"
IBTRACS_CSV_PATH = DATA_DIR / "raw" / "ibtracs_ni_v04r01.csv"
if not IBTRACS_CSV_PATH.exists():
    IBTRACS_CSV_PATH = BASE_DIR.parent / "Vayumarg" / "data" / "raw" / "ibtracs_ni_v04r01.csv"


def format_storm_display_name(
    canonical_name: str | None,
    season_year: int | None,
    sid: str | None,
) -> str:
    """Format canonical display name following VAYUMARG scientific guidelines.

    - Named: 'FANI (2019)', 'REMAL (2024)'
    - Unnamed: 'Unnamed Cyclone — 2019 — [verified SID]'
    - Unresolved: 'Identity unresolved — [source SID]'
    - Never 'UNKNOWN STORM'
    """
    c_name = (canonical_name or "").strip()
    year_str = str(season_year) if season_year else "Unknown"
    sid_str = (sid or "").strip()

    if not sid_str and not c_name:
        return "Identity unresolved — [NO_SID]"

    if c_name and c_name.upper() != "UNNAMED":
        return f"{c_name.upper()} ({year_str})"
    elif sid_str:
        return f"Unnamed Cyclone — {year_str} — {sid_str}"
    else:
        return f"Identity unresolved — [{sid_str}]"


def populate_initial_registry():
    """Build fast in-memory directory for satellite crops and test cohort."""
    global MANIFEST_DATA, ACTIVE_TEST_COHORT_SIDS

    # 1. Load coverage manifest if present
    if MANIFEST_PATH.is_file():
        try:
            with open(MANIFEST_PATH, encoding="utf-8") as f:
                MANIFEST_DATA = json.load(f)
            ACTIVE_TEST_COHORT_SIDS = set(MANIFEST_DATA.get("active_test_cohort_sids", []))
        except Exception:
            pass

    # 2. Register target storms
    for item in TARGET_STORMS:
        name = item["name"]
        crop_file = CROPS_DIR / item["crop"] if item["crop"] else None
        has_crop = crop_file is not None and crop_file.is_file()

        STORM_REGISTRY[name] = {
            "storm_id": item["sid"],
            "canonical_name": name,
            "season_year": item["year"],
            "primary_basin": item["basin"],
            "has_satellite_crop": has_crop,
            "crop_filename": item["crop"] if has_crop else None,
            "satellite_sensor": item["sensor"],
        }
        if item["sid"]:
            STORM_REGISTRY[item["sid"]] = STORM_REGISTRY[name]

    # 3. Auto-discover all multichannel HDF5 crops in crops dir
    if CROPS_DIR.is_dir():
        for cf in CROPS_DIR.glob("*_MULTICHANNEL.h5"):
            parts = cf.name.split("_")
            prefix = parts[0].upper()
            if prefix not in STORM_REGISTRY or not STORM_REGISTRY[prefix].get("crop_filename"):
                STORM_REGISTRY[prefix] = {
                    "storm_id": prefix,
                    "canonical_name": prefix,
                    "season_year": int(parts[1][:4]) if len(parts) > 1 and len(parts[1]) >= 4 and parts[1][:4].isdigit() else 2024,
                    "primary_basin": "North Indian Ocean (NI)",
                    "has_satellite_crop": True,
                    "crop_filename": cf.name,
                    "satellite_sensor": "INSAT-3DR",
                }


populate_initial_registry()


def load_storm_from_ibtracs_csv(storm_identifier: str) -> dict[str, Any] | None:
    """Fallback reader directly from NOAA IBTrACS v04r01 NI CSV for offline zero-database operation."""
    if not IBTRACS_CSV_PATH.is_file():
        return None
    import csv

    ident = storm_identifier.strip().upper()
    clean_name = ident.split("(")[0].strip()

    matching_fixes = []
    sid_found = None
    name_found = None
    season_found = None

    with open(IBTRACS_CSV_PATH, encoding="utf-8") as f:
        reader = csv.reader(f)
        _ = next(reader, None)  # header
        _ = next(reader, None)  # units
        for row in reader:
            if len(row) < 24:
                continue
            r_sid = row[0].strip().upper()
            r_season = int(row[1].strip()) if row[1].strip().isdigit() else 0
            r_name = row[5].strip().upper()

            if r_sid == ident or r_name == clean_name or (ident.startswith(r_sid) and len(r_sid) >= 10):
                sid_found = row[0].strip()
                name_found = row[5].strip()
                season_found = r_season
                iso_t = row[6].strip()
                try:
                    lat_f = float(row[8].strip())
                    lon_f = float(row[9].strip())
                    subbasin = row[4].strip() if len(row) > 4 and row[4].strip() else "NI"
                    track_type = row[13].strip() if len(row) > 13 and row[13].strip() else "main"
                    iflag = row[16].strip() if len(row) > 16 else ""
                    interp_status = "INTERPOLATED" if iflag.startswith("I") else "OBSERVED"

                    nd_raw = row[78].strip() if len(row) > 78 else ""
                    nd_w = float(nd_raw) if nd_raw and nd_raw != " " else None
                    wmo_w = float(row[10].strip()) if row[10].strip() and row[10].strip() != " " else None
                    wmo_ag = row[12].strip().upper() if len(row) > 12 and row[12].strip() else ""
                    usa_w = float(row[23].strip()) if row[23].strip() and row[23].strip() != " " else None

                    if nd_w is not None and nd_w > 0:
                        w_final = nd_w
                        src_col = "NEWDELHI_WIND"
                        src_ag = "IMD"
                        avg_period = "3-min"
                    elif wmo_w is not None and wmo_w > 0:
                        w_final = wmo_w
                        src_col = "WMO_WIND"
                        src_ag = "IMD" if wmo_ag == "NEWDELHI" else (wmo_ag or "WMO")
                        avg_period = "3-min" if wmo_ag == "NEWDELHI" else "10-min"
                    elif usa_w is not None and usa_w > 0:
                        w_final = usa_w
                        src_col = "USA_WIND"
                        src_ag = "JTWC"
                        avg_period = "1-min"
                    else:
                        w_final = None
                        src_col = "NONE"
                        src_ag = "UNKNOWN"
                        avg_period = "unknown"

                    nd_pres = row[79].strip() if len(row) > 79 else ""
                    pres = float(nd_pres) if nd_pres and nd_pres != " " else (
                        float(row[11].strip()) if len(row) > 11 and row[11].strip() and row[11].strip() != " " else None
                    )
                    iso_clean = iso_t.replace(" ", "T")
                    if not iso_clean.endswith("+00:00") and not iso_clean.endswith("Z"):
                        iso_clean += "+00:00"

                    matching_fixes.append(
                        {
                            "observation_time_utc": iso_clean,
                            "iso_time": iso_clean,
                            "latitude": lat_f,
                            "longitude": lon_f,
                            "wind_speed_knots": w_final,
                            "wind_knots": w_final,
                            "central_pressure_hpa": pres,
                            "category": "Depression (D)" if w_final is None else ("Cyclonic Storm" if w_final < 64 else "Severe Cyclonic Storm"),
                            "imd_category": "Depression (D)" if w_final is None else ("Cyclonic Storm" if w_final < 64 else "Severe Cyclonic Storm"),
                            "source": "NOAA IBTrACS v04r01 (NI)",
                            "source_dataset": "IBTrACS_v04r01",
                            "source_column": src_col,
                            "source_agency": src_ag,
                            "wind_averaging_period": avg_period,
                            "averaging_period": avg_period,
                            "subbasin": subbasin,
                            "track_type": track_type,
                            "interpolation_status": interp_status,
                        }
                    )
                except Exception:
                    continue

    if not sid_found or not matching_fixes:
        return None

    matching_fixes.sort(key=lambda x: x["observation_time_utc"])
    display_name = format_storm_display_name(name_found, season_found, sid_found)
    prof = {
        "storm_id": sid_found,
        "canonical_sid": sid_found,
        "storm_sid": sid_found,
        "canonical_name": name_found or f"UNNAMED_{season_found}_{sid_found}",
        "display_name": display_name,
        "season_year": season_found,
        "primary_basin": "North Indian Ocean (NI)",
        "nature": "TS",
        "total_observations": len(matching_fixes),
        "start_time_utc": matching_fixes[0]["observation_time_utc"] if matching_fixes else None,
        "end_time_utc": matching_fixes[-1]["observation_time_utc"] if matching_fixes else None,
        "track_ready": True,
    }
    return {"profile": prof, "observations": matching_fixes, **prof}


class CycloneService:
    """Encapsulates storm queries, track extraction, and offline cache fallbacks."""

    @staticmethod
    def list_storms(
        search: str | None = None,
        basin: str | None = None,
        season_year: int | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List storms with a fine NIO sub-basin resolved from IBTrACS SUBBASIN.

        The archive stores ``primary_basin`` coarsely as "North Indian Ocean
        (NI)"; without refinement the Arabian Sea / Bay of Bengal filter can
        never match.  The authoritative sub-basin comes from the IBTrACS
        source, never from a longitude heuristic.
        """
        rows = CycloneService._list_storms_raw(
            search=search, basin=basin, season_year=season_year, limit=limit
        )
        for row in rows:
            sid = row.get("canonical_sid") or row.get("storm_sid") or row.get("storm_id")
            row["primary_basin"] = refine_basin(row.get("primary_basin"), sid)
        return rows

    @staticmethod
    def _list_storms_raw(
        search: str | None = None,
        basin: str | None = None,
        season_year: int | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Return storms from PostgreSQL vayumarg database with canonical SID and compatibility alias."""
        try:
            with get_db_session() as session:
                stmt = select(Storm, StormAlias.agency_storm_id).join(
                    StormAlias,
                    (StormAlias.storm_id == Storm.id) & (StormAlias.source_agency == "IBTRACS"),
                    isouter=True,
                )

                if search:
                    s_pat = f"%{search.strip()}%"
                    stmt = stmt.where(
                        (Storm.canonical_name.ilike(s_pat))
                        | (StormAlias.agency_storm_id.ilike(s_pat))
                    )

                if basin:
                    stmt = stmt.where(Storm.primary_basin == basin.upper())

                if season_year:
                    stmt = stmt.where(Storm.season_year == season_year)

                stmt = stmt.order_by(Storm.season_year.desc(), Storm.canonical_name).limit(limit)
                rows = session.execute(stmt).all()

                results = []
                for storm, sid in rows:
                    resolved_sid = sid or str(storm.id)
                    reg_entry = STORM_REGISTRY.get(storm.canonical_name.upper()) or STORM_REGISTRY.get(resolved_sid, {})
                    has_crop = bool(reg_entry.get("has_satellite_crop", False))
                    crop_fn = reg_entry.get("crop_filename")
                    sensor = reg_entry.get("satellite_sensor", "INSAT-3DR")
                    display_name = format_storm_display_name(storm.canonical_name, storm.season_year, resolved_sid)
                    is_cohort = resolved_sid in ACTIVE_TEST_COHORT_SIDS

                    results.append(
                        {
                            "storm_id": str(storm.id),
                            "canonical_sid": resolved_sid,
                            "storm_sid": resolved_sid,
                            "canonical_name": storm.canonical_name,
                            "display_name": display_name,
                            "season_year": storm.season_year,
                            "primary_basin": storm.primary_basin,
                            "nature": storm.nature,
                            "has_satellite_crop": has_crop,
                            "crop_filename": crop_fn,
                            "satellite_sensor": sensor,
                            "is_test_cohort": is_cohort,
                            "track_ready": True,
                        }
                    )
                return results
        except Exception:
            # Fallback to manifest or local target storms if DB is unavailable
            if MANIFEST_DATA and "storms" in MANIFEST_DATA:
                manifest_storms = list(MANIFEST_DATA["storms"].values())
                if search:
                    q = search.strip().upper()
                    manifest_storms = [
                        s for s in manifest_storms
                        if q in s["canonical_name"].upper() or q in s["storm_sid"].upper()
                    ]
                if season_year:
                    manifest_storms = [s for s in manifest_storms if s["season_year"] == season_year]
                # The offline fallback must expose the SAME schema as the
                # PostgreSQL path.  Without this the demo (which runs offline)
                # returned manifest dicts lacking canonical_sid, so any caller
                # using the documented contract broke.
                normalised = []
                for item in manifest_storms[:limit]:
                    sid = item.get("storm_sid") or item.get("canonical_sid")
                    reg_entry = STORM_REGISTRY.get(item["canonical_name"].upper()) or STORM_REGISTRY.get(sid, {})
                    normalised.append(
                        {
                            "storm_id": sid,
                            "canonical_sid": sid,
                            "storm_sid": sid,
                            "canonical_name": item["canonical_name"],
                            "display_name": item.get("display_name")
                            or format_storm_display_name(item["canonical_name"], item["season_year"], sid),
                            "season_year": item["season_year"],
                            "primary_basin": item.get("primary_basin"),
                            "nature": item.get("nature", "TS"),
                            "has_satellite_crop": bool(reg_entry.get("has_satellite_crop", item.get("crop"))),
                            "crop_filename": reg_entry.get("crop_filename") or item.get("crop"),
                            "satellite_sensor": reg_entry.get("satellite_sensor", "INSAT-3DR"),
                            "is_test_cohort": sid in ACTIVE_TEST_COHORT_SIDS,
                            "track_ready": bool((item.get("track") or {}).get("available", True)),
                        }
                    )
                return normalised

            return [
                {
                    "storm_id": item["sid"],
                    "canonical_sid": item["sid"],
                    "storm_sid": item["sid"],
                    "canonical_name": item["name"],
                    "display_name": format_storm_display_name(item["name"], item["year"], item["sid"]),
                    "season_year": item["year"],
                    "primary_basin": item["basin"],
                    "nature": "TS",
                    "has_satellite_crop": bool(item["crop"]),
                    "crop_filename": item["crop"],
                    "satellite_sensor": item["sensor"],
                    "is_test_cohort": item["sid"] in ACTIVE_TEST_COHORT_SIDS,
                    "track_ready": True,
                }
                for item in TARGET_STORMS
            ]

    @staticmethod
    def get_storm(storm_identifier: str) -> dict[str, Any]:
        """Retrieve full storm details by canonical SID, name, or UUID with automatic cache fallback."""
        clean_name = storm_identifier.strip().upper()
        cache_prof: Path | None = None
        cache_track: Path | None = None
        for p_file in (DEMO_CACHE_DIR / "storms").glob("*_profile.json"):
            if clean_name in p_file.name.upper():
                cache_prof = p_file
                t_candidate = p_file.parent / p_file.name.replace("_profile.json", "_track.json")
                if t_candidate.is_file():
                    cache_track = t_candidate
                break

        try:
            with get_db_session() as session:
                storm, sid = resolve_storm_in_database(session, storm_identifier)

                aliases = (
                    session.execute(select(StormAlias).where(StormAlias.storm_id == storm.id))
                    .scalars()
                    .all()
                )

                agency_counts = session.execute(
                    select(TrackObservation.source_agency, func.count(TrackObservation.id))
                    .where(TrackObservation.storm_id == storm.id)
                    .group_by(TrackObservation.source_agency)
                ).all()

                min_t, max_t = session.execute(
                    select(
                        func.min(TrackObservation.observation_time_utc),
                        func.max(TrackObservation.observation_time_utc),
                    ).where(TrackObservation.storm_id == storm.id)
                ).one()

                raw_obs = (
                    session.execute(
                        select(TrackObservation)
                        .where(TrackObservation.storm_id == storm.id)
                        .order_by(TrackObservation.observation_time_utc)
                    )
                    .scalars()
                    .all()
                )
                # Prioritize IMD 3-min rows when multiple agencies exist at the same timestamp
                # so validate_and_clean_observations does not drop IMD NEWDELHI_WIND history.
                agency_priority = {"IMD": 0, "WMO": 1, "JTWC": 2, "IBTRACS": 3}
                raw_sorted = sorted(
                    raw_obs,
                    key=lambda r: (
                        r.observation_time_utc,
                        0 if (r.source_agency == "IMD" and r.averaging_period == "3-min") else 1,
                        agency_priority.get((r.source_agency or "").upper(), 9),
                    ),
                )
                clean_obs = validate_and_clean_observations(
                    raw_sorted, datetime(2100, 1, 1, tzinfo=UTC)
                )

                display_name = format_storm_display_name(storm.canonical_name, storm.season_year, sid)
                prof = {
                    "storm_id": str(storm.id),
                    "canonical_sid": sid,
                    "storm_sid": sid,
                    "canonical_name": storm.canonical_name,
                    "display_name": display_name,
                    "season_year": storm.season_year,
                    "primary_basin": storm.primary_basin,
                    "nature": storm.nature,
                    "start_time_utc": min_t.isoformat() if min_t else None,
                    "end_time_utc": max_t.isoformat() if max_t else None,
                    "total_observations": sum(c for _, c in agency_counts),
                    "agencies_available": dict(agency_counts),
                    "aliases": [
                        {
                            "source_agency": a.source_agency,
                            "agency_storm_id": a.agency_storm_id,
                            "agency_storm_name": a.agency_storm_name,
                        }
                        for a in aliases
                    ],
                }
                obs_dicts = []
                raw_by_key: dict[tuple[str, str], TrackObservation] = {}
                for ro in raw_sorted:
                    raw_by_key.setdefault((ro.observation_time_utc.isoformat(), ro.averaging_period), ro)
                subbasin_code = "AS" if storm.primary_basin == "ARB" else ("BB" if storm.primary_basin == "BOB" else "NI")
                for p in clean_obs:
                    d = p.model_dump()
                    ro = raw_by_key.get((p.observation_time_utc.isoformat(), p.averaging_period))
                    if ro is not None:
                        d["source_agency"] = ro.source_agency
                        d["wind_averaging_period"] = ro.averaging_period
                        d["source_column"] = (
                            "NEWDELHI_WIND"
                            if (ro.source_agency == "IMD" and ro.averaging_period == "3-min")
                            else ("USA_WIND" if ro.source_agency == "JTWC" else "UNKNOWN")
                        )
                        d["source_dataset"] = "IBTrACS_v04r01"
                        d["source_dataset_mode"] = "postgresql_db"
                        d["subbasin"] = subbasin_code
                        d["track_type"] = "main"
                        d["interpolation_status"] = "OBSERVED"
                    obs_dicts.append(d)
                return {
                    "profile": prof,
                    "observations": obs_dicts,
                    **prof,
                }
        except Exception:
            if cache_prof and cache_prof.is_file():
                with open(cache_prof, encoding="utf-8") as f:
                    prof_data = json.load(f)
                track_data = []
                if cache_track and cache_track.is_file():
                    with open(cache_track, encoding="utf-8") as f:
                        track_data = json.load(f)
                if "canonical_sid" not in prof_data:
                    prof_data["canonical_sid"] = prof_data.get("storm_id", clean_name)
                if "storm_sid" not in prof_data:
                    prof_data["storm_sid"] = prof_data["canonical_sid"]
                prof_data["display_name"] = format_storm_display_name(
                    prof_data.get("canonical_name"),
                    prof_data.get("season_year"),
                    prof_data.get("canonical_sid"),
                )
                return {
                    "profile": prof_data,
                    "observations": track_data,
                    **prof_data,
                }

            # Direct IBTrACS CSV fallback for offline catalog exploration
            csv_result = load_storm_from_ibtracs_csv(storm_identifier)
            if csv_result:
                return csv_result

            for t in TARGET_STORMS:
                if t["name"].upper() == clean_name or t["sid"].upper() == clean_name:
                    display_name = format_storm_display_name(t["name"], t["year"], t["sid"])
                    prof_data = {
                        "storm_id": t["sid"],
                        "canonical_sid": t["sid"],
                        "storm_sid": t["sid"],
                        "canonical_name": t["name"],
                        "display_name": display_name,
                        "season_year": t["year"],
                        "primary_basin": t["basin"],
                        "nature": "TS",
                    }
                    return {"profile": prof_data, "observations": [], **prof_data}
            raise KeyError(f"Storm '{storm_identifier}' not found.") from None

    @staticmethod
    def get_storm_track(
        storm_identifier: str,
        agency: str = "IMD",
        up_to_time_utc: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve agency-specific historical track with GeoJSON geometry."""
        clean_name = storm_identifier.strip().upper()
        cache_track: Path | None = None
        for p_file in (DEMO_CACHE_DIR / "storms").glob("*_track.json"):
            if clean_name in p_file.name.upper():
                cache_track = p_file
                break

        try:
            with get_db_session() as session:
                storm, sid = resolve_storm_in_database(session, storm_identifier)

                stmt = select(TrackObservation).where(
                    TrackObservation.storm_id == storm.id,
                    TrackObservation.source_agency == agency.upper(),
                )

                cutoff_dt: datetime | None = None
                if up_to_time_utc:
                    cutoff_dt = datetime.fromisoformat(up_to_time_utc.replace("Z", "+00:00"))
                    if cutoff_dt.tzinfo is None:
                        cutoff_dt = cutoff_dt.replace(tzinfo=UTC)
                    stmt = stmt.where(TrackObservation.observation_time_utc <= cutoff_dt)

                stmt = stmt.order_by(TrackObservation.observation_time_utc)
                raw_obs = session.execute(stmt).scalars().all()

                clean_obs = validate_and_clean_observations(
                    list(raw_obs),
                    cutoff_dt or datetime(2100, 1, 1, tzinfo=UTC),
                )

                features = []
                coords = []
                for p in clean_obs:
                    coords.append([p.longitude, p.latitude])
                    features.append(
                        {
                            "type": "Feature",
                            "geometry": {"type": "Point", "coordinates": [p.longitude, p.latitude]},
                            "properties": {
                                "observation_time_utc": p.observation_time_utc.isoformat(),
                                "latitude": p.latitude,
                                "longitude": p.longitude,
                                "wind_speed_knots": p.wind_speed_knots,
                                "central_pressure_hpa": p.central_pressure_hpa,
                                "averaging_period": p.averaging_period,
                                "imd_category": p.imd_category,
                                "source_record_id": p.source_record_id,
                                "stage": "HISTORICAL_INPUT",
                            },
                        }
                    )

                if len(coords) >= 2:
                    features.append(
                        {
                            "type": "Feature",
                            "geometry": {"type": "LineString", "coordinates": coords},
                            "properties": {
                                "stage": "HISTORICAL_TRACK_LINE",
                                "agency": agency.upper(),
                                "observation_count": len(coords),
                            },
                        }
                    )

                return {
                    "storm_id": str(storm.id),
                    "canonical_sid": sid,
                    "storm_sid": sid,
                    "canonical_name": storm.canonical_name,
                    "source_agency": agency.upper(),
                    "observation_count": len(clean_obs),
                    "observations": [p.model_dump() for p in clean_obs],
                    "geojson": {"type": "FeatureCollection", "features": features},
                }
        except Exception:
            if cache_track and cache_track.is_file():
                with open(cache_track, encoding="utf-8") as f:
                    track_data = json.load(f)
                features = []
                coords = []
                for p in track_data:
                    lat = p.get("latitude")
                    lon = p.get("longitude")
                    if lat is not None and lon is not None:
                        coords.append([lon, lat])
                        features.append(
                            {
                                "type": "Feature",
                                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                                "properties": p,
                            }
                        )
                if len(coords) >= 2:
                    features.append(
                        {
                            "type": "Feature",
                            "geometry": {"type": "LineString", "coordinates": coords},
                            "properties": {
                                "stage": "HISTORICAL_TRACK_LINE",
                                "agency": agency.upper(),
                                "observation_count": len(coords),
                            },
                        }
                    )
                return {
                    "storm_id": clean_name,
                    "canonical_sid": clean_name,
                    "storm_sid": clean_name,
                    "canonical_name": clean_name,
                    "source_agency": agency.upper(),
                    "observation_count": len(track_data),
                    "observations": track_data,
                    "geojson": {"type": "FeatureCollection", "features": features},
                }

            # Direct IBTrACS CSV fallback for offline track reconstruction
            csv_result = load_storm_from_ibtracs_csv(storm_identifier)
            if csv_result and csv_result.get("observations"):
                obs_list = csv_result["observations"]
                features = []
                coords = []
                for p in obs_list:
                    lat = p.get("latitude")
                    lon = p.get("longitude")
                    if lat is not None and lon is not None:
                        coords.append([lon, lat])
                        features.append(
                            {
                                "type": "Feature",
                                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                                "properties": p,
                            }
                        )
                if len(coords) >= 2:
                    features.append(
                        {
                            "type": "Feature",
                            "geometry": {"type": "LineString", "coordinates": coords},
                            "properties": {
                                "stage": "HISTORICAL_TRACK_LINE",
                                "agency": "IBTRACS",
                                "observation_count": len(coords),
                            },
                        }
                    )
                return {
                    "storm_id": csv_result.get("storm_id", clean_name),
                    "canonical_sid": csv_result.get("canonical_sid", clean_name),
                    "storm_sid": csv_result.get("storm_sid", clean_name),
                    "canonical_name": csv_result.get("canonical_name", clean_name),
                    "display_name": csv_result.get("display_name", clean_name),
                    "source_agency": "IBTRACS",
                    "observation_count": len(obs_list),
                    "observations": obs_list,
                    "geojson": {"type": "FeatureCollection", "features": features},
                }

            raise KeyError(f"Track for storm '{storm_identifier}' not found.") from None

