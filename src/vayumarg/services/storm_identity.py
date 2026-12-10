"""Unified cyclone identity resolution across IBTrACS, IMD and INSAT sources.

The cyclone selector used to render the flat 473-system IBTrACS archive with no
notion of which systems have acquired satellite data, so 356 unnamed historical
systems buried the handful of storms a demonstrator actually needs.

This module joins existing sources — it never invents an identity:

* IBTrACS SID / canonical name  -> the storm record.
* INSAT acquisition inventory   -> acquired and qualified observation counts.
* The verified crop registry    -> preview availability.
* IMD best-track labels         -> whether an intensity reference is joined.

Alias handling is a lookup table built from the sources themselves (IMD spells
KYAAR where IBTrACS spells KYARR), not a guessed normalisation.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
INDEX_PATH = REPO / "data" / "manifests" / "vayumarg_dataset_index.json"

_lock = threading.Lock()
_cache: dict[str, Any] | None = None

# Names that differ between sources. Keys are upper-cased variants seen in the
# manifests; values are the canonical name used by the UI.
ALIASES = {
    "KYAAR": "KYARR",
    "KYAR": "KYARR",
    "TAUKTAE": "TAUKTAE",
    "VAYU": "VAYU",
    "FANI": "FANI",
    "AMPHAN": "AMPHAN",
    "BIPARJOY": "BIPARJOY",
    "REMAL": "REMAL",
    "DANA": "DANA",
}

# Product levels are stated explicitly so a legacy Level 1B crop is never
# presented as INSAT-3DR Level 1C.
PRODUCT_LEVELS = {
    "3RIMG_L1C_SGP": "INSAT-3DR L1C SGP",
    "3RIMG_L1B_STD": "INSAT-3DR L1B Standardised Grid",
}


def canonical_name(name: str | None) -> str:
    """Resolve a source name to the canonical form used by the manifests.

    IBTrACS records some systems under a compound name (``KYAAR:KYARR``,
    ``HIKAA:HIKKA``, ``BULBUL:MATMO``) while the acquisition manifests use the
    single canonical name. Each colon-separated part is tried so a compound
    record still joins its real observations; no name is ever invented.
    """
    if not name:
        return ""
    key = name.strip().upper()
    if key in ALIASES:
        return ALIASES[key]
    if ":" in key:
        parts = [part.strip() for part in key.split(":") if part.strip()]
        known = _load()["storms"]
        # Prefer a segment that is an actual manifest storm name, so
        # "BULBUL:MATMO" resolves to BULBUL rather than to the retired alias.
        for part in parts:
            if part in known:
                return part
        for part in parts:
            if part in ALIASES:
                return ALIASES[part]
        # Fall back to the last segment, which IBTrACS treats as current.
        return parts[-1]
    return key


def _load() -> dict[str, Any]:
    global _cache
    if _cache is not None:
        return _cache
    with _lock:
        if _cache is not None:
            return _cache
        data: dict[str, Any] = {"storms": {}, "crops": []}
        try:
            payload = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        except Exception:
            _cache = data
            return data

        per_storm: dict[str, dict[str, Any]] = {}
        for obs in payload.get("observations", []):
            name = canonical_name(obs.get("storm"))
            if not name:
                continue
            entry = per_storm.setdefault(
                name,
                {
                    "acquired": 0,
                    "qualified": 0,
                    "partial": 0,
                    "not_acquired": 0,
                    "imd_labels": 0,
                    "products": set(),
                    "timestamps": [],
                    "channels": set(),
                },
            )
            if obs.get("verified_on_disk"):
                entry["acquired"] += 1
                if obs.get("four_channel_ok"):
                    entry["qualified"] += 1
                else:
                    entry["partial"] += 1
            else:
                entry["not_acquired"] += 1
            if obs.get("imd_wind_kt") is not None:
                entry["imd_labels"] += 1
            product = obs.get("product")
            if product:
                entry["products"].add(PRODUCT_LEVELS.get(product, product))
            ts = obs.get("acquisition_utc")
            if ts:
                entry["timestamps"].append(ts)

        for name, entry in per_storm.items():
            entry["products"] = sorted(entry["products"])
            entry["timestamps"] = sorted(entry["timestamps"])
            entry["channels"] = sorted(entry["channels"])

        # IBTrACS compound names ("BULBUL:MATMO") must resolve to the manifest
        # name ("BULBUL"). Register every colon-separated part as an alias of
        # the same entry, so no hardcoded list can drift out of date.
        for name in list(per_storm):
            if ":" in name:
                for part in name.split(":"):
                    part = part.strip()
                    if part and part != name:
                        per_storm.setdefault(part, per_storm[name])

        data["storms"] = per_storm
        _cache = data
        return data


def invalidate() -> None:
    global _cache
    with _lock:
        _cache = None


def storm_inventory(name: str | None) -> dict[str, Any]:
    """Acquired/qualified counts and product levels for one storm."""
    data = _load()
    key = canonical_name(name)
    return data["storms"].get(key, {})


def available_storm_names() -> list[str]:
    """Names with at least one physically acquired observation."""
    data = _load()
    return sorted(n for n, e in data["storms"].items() if e.get("acquired", 0) > 0)


def annotate(storm: dict[str, Any]) -> dict[str, Any]:
    """Add INSAT availability fields to one storm record, in place-safe fashion."""
    name = canonical_name(storm.get("canonical_name"))
    inv = storm_inventory(name)

    acquired = int(inv.get("acquired", 0))
    qualified = int(inv.get("qualified", 0))
    partial = int(inv.get("partial", 0))
    crop = storm.get("crop_filename") or None

    label_name = canonical_name(storm.get("canonical_name")) or ""
    unnamed = "UNNAMED" in label_name.upper()

    out = dict(storm)
    out.update(
        {
            "insat_acquired": acquired,
            "insat_qualified": qualified,
            "insat_partial": partial,
            "insat_not_acquired": int(inv.get("not_acquired", 0)),
            "insat_imd_labels": int(inv.get("imd_labels", 0)),
            "insat_products": list(inv.get("products", [])),
            "insat_timestamps": list(inv.get("timestamps", [])),
            "insat_preview_available": bool(crop),
            "is_unnamed": unnamed,
            "display_label": display_label(out),
        }
    )
    return out


def display_label(storm: dict[str, Any]) -> str:
    """Human-readable identity that never manufactures a name."""
    name = canonical_name(storm.get("canonical_name"))
    year = storm.get("season_year")
    basin = (storm.get("primary_basin") or "").strip()
    sid = storm.get("canonical_sid") or storm.get("storm_sid") or ""

    basin_short = basin
    for token, short in (("Bay of Bengal", "Bay of Bengal"), ("Arabian Sea", "Arabian Sea")):
        if token.upper() in basin.upper():
            basin_short = short
            break

    if "UNNAMED" in name.upper():
        base = f"Unnamed system · {year}" if year else "Unnamed system"
        if basin_short:
            base += f" · {basin_short}"
        if sid:
            base += f" · {sid}"
        return base

    base = name.title() if name else "Unknown"
    if year:
        base += f" · {year}"
    if basin_short:
        base += f" · {basin_short}"
    return base


def availability_flags(storm: dict[str, Any]) -> list[str]:
    flags: list[str] = []
    if storm.get("is_unnamed"):
        flags.append("Unnamed historical system")
    if storm.get("insat_preview_available"):
        flags.append("Preview available")
    if int(storm.get("insat_acquired", 0)) > 0:
        flags.append("Satellite imagery available")
    elif not storm.get("is_unnamed"):
        flags.append("No imagery available")
    if storm.get("track_ready", True):
        flags.append("Historical track available")
    else:
        flags.append("Track unavailable")
    return flags
