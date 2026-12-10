# -*- coding: utf-8 -*-
"""NOAA-compatible solar geometry and daylight classification.

Solar position from the NOAA solar calculator equations (coordinate
transformation from lat/lon to solar zenith), used to decide whether a
satellite acquisition has significant reflected-solar signal in the 3.9 um MIR
channel and whether a scene is sunlit.

Classification thresholds (solar elevation h):

    h >= +6 deg    day       - well illuminated
    -6 <= h < +6   twilight  - partial illumination (civil/nautical)
    h < -6         night     - sun well below the horizon
    inputs missing unknown   - never silently classified as night
"""
from __future__ import annotations

import math
from datetime import UTC, datetime


def solar_elevation_deg(lat_deg: float, lon_deg: float, when: datetime) -> float:
    """NOAA solar elevation (degrees) for a lat/lon/UTC instant."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    when = when.astimezone(UTC)

    n = when.timetuple().tm_yday
    # fractional local solar time in hours
    lst = when.hour + when.minute / 60.0 + when.second / 3600.0 + lon_deg / 15.0

    decl = math.radians(23.45) * math.sin(math.radians(360.0 / 365.0 * (284 + n)))
    ha = math.radians(15.0 * (lst - 12.0))
    lat = math.radians(lat_deg)

    cos_z = math.sin(lat) * math.sin(decl) + math.cos(lat) * math.cos(decl) * math.cos(ha)
    return math.degrees(math.asin(max(-1.0, min(1.0, cos_z))))


def classify_daylight(elevation_deg: float | None) -> str:
    """day / twilight / night / unknown, with documented thresholds."""
    if elevation_deg is None:
        return "unknown"
    if elevation_deg >= 6.0:
        return "day"
    if elevation_deg >= -6.0:
        return "twilight"
    return "night"


def daylight_from_coords(lat_deg: float | None, lon_deg: float | None,
                         when: datetime | None) -> tuple[float | None, str]:
    """Return (elevation, class); unknown inputs give (None, 'unknown')."""
    if lat_deg is None or lon_deg is None or when is None:
        return None, "unknown"
    return solar_elevation_deg(lat_deg, lon_deg, when), classify_daylight(
        solar_elevation_deg(lat_deg, lon_deg, when))
