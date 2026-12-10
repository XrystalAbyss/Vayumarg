"""DATA module routes.

Serves the consolidated dataset index built by scripts/build_dataset_index.py
from the verified research ledgers. One metadata source drives the summary
cards, the explorer table, the EDA charts and the split tables, so the UI can
never disagree with the ledgers.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query

from vayumarg.data.resolver import DataResolver, OfflineAssetUnavailableError

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent
INDEX_PATH = BASE_DIR / "data" / "manifests" / "vayumarg_dataset_index.json"

router = APIRouter(tags=["Data Module"])


def _probe_storage_status(rel_path: str | None, *, hf_hosted: bool = False, archive_bucket: str | None = None) -> tuple[str, str]:
    """Check lightweight local/D:/HF availability without triggering any download."""
    if not rel_path:
        return ("UNAVAILABLE", "No probe asset path configured.")
    resolver = DataResolver(repo_root=BASE_DIR)
    local_p = (BASE_DIR / rel_path).resolve()
    if local_p.is_file():
        return ("LOCAL_CORE", f"Available locally on C: ({rel_path}).")
    ext_root = resolver.external_root
    if ext_root is not None:
        try:
            resolved = resolver.resolve(rel_path, verify_hash=False, allow_remote=False)
            if resolved.is_file():
                return ("EXTERNAL_ARCHIVED", f"Available directly on external drive ({resolved}).")
        except OfflineAssetUnavailableError:
            pass
    if hf_hosted or archive_bucket == "hf_research":
        return ("HF_PRIVATE_ARCHIVED", "External drive disconnected; HF-permitted asset available on demand from private HF archive (XrystalAbyss/Vayumarg-Research-Archive).")
    return ("UNAVAILABLE", "External drive disconnected. Restricted raw MOSDAC data is stored exclusively on D:\\VAYUMARG_ARCHIVE\\mosdac_raw (not hosted on Hugging Face).")


def _enrich_dataset(ds: dict[str, Any]) -> dict[str, Any]:
    out = dict(ds)
    status, detail = _probe_storage_status(
        out.get("probe_rel_path"),
        hf_hosted=bool(out.get("hf_hosted")),
        archive_bucket=out.get("archive_bucket"),
    )
    out["storage_status"] = status
    out["storage_detail"] = detail
    return out


@lru_cache(maxsize=1)
def _index() -> dict[str, Any]:
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))


def refresh() -> None:
    """Drop the cached index (used after rebuilding the manifest)."""
    _index.cache_clear()


@router.get("/api/datamodule/summary")
def summary() -> dict[str, Any]:
    return _index()["summary"]


@router.get("/api/datamodule/sources")
def sources() -> dict[str, Any]:
    return {"sources": _index()["sources"]}


@router.get("/api/datamodule/eda")
def eda() -> dict[str, Any]:
    return _index()["eda"]


@router.get("/api/datamodule/splits")
def splits() -> dict[str, Any]:
    return _index()["splits"]


@router.get("/api/datamodule/pipeline")
def pipeline() -> dict[str, Any]:
    return _index()["pipeline"]


@router.get("/api/datamodule/qa")
def qa() -> dict[str, Any]:
    return {"questions": _index()["qa"]}


@router.get("/api/datamodule/observations")
def observations(
    storm: str | None = None,
    basin: str | None = None,
    year: int | None = None,
    category: str | None = None,
    quality: str | None = None,
    daylight: str | None = None,
    partition: str | None = None,
    on_disk: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
) -> dict[str, Any]:
    """Filtered, paginated observation rows.

    Filters compose with AND. `quality` accepts 'qualified' or 'partial'.
    Rows are never synthesised: a filter combination with no matches returns an
    empty list, not placeholder data.
    """
    rows = _index()["observations"]
    resolver = DataResolver(repo_root=BASE_DIR)
    ext_root = resolver.external_root
    enriched_rows: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        gid = item.get("identifier") or item.get("gId")
        # Lightweight check: observations are raw INSAT MOSDAC granules (external-only)
        local_hit = False
        ext_hit = False
        if gid:
            for sub in ("data/raw/satellite/insat/p15b", "data/raw/satellite/insat/p15d_a", "data/raw/satellite/insat/p15e_1", "data/raw/satellite/insat"):
                if (BASE_DIR / sub / gid).is_file():
                    local_hit = True
                    break
                if ext_root is not None and (ext_root / "mosdac_raw" / sub / gid).is_file():
                    ext_hit = True
                    break
        if local_hit:
            item["storage_status"] = "LOCAL_CORE"
            item["verified_on_disk"] = True
        elif ext_hit:
            item["storage_status"] = "EXTERNAL_ARCHIVED"
            item["verified_on_disk"] = True
        else:
            item["storage_status"] = "UNAVAILABLE"
            item["verified_on_disk"] = False
        enriched_rows.append(item)
    rows = enriched_rows
    if storm:
        rows = [r for r in rows if r["storm"] == storm.upper()]
    if basin:
        rows = [r for r in rows if r["basin"] == basin.upper()]
    if year:
        rows = [r for r in rows if (r.get("acquisition_utc") or "").startswith(str(year))]
    if category:
        rows = [r for r in rows if r.get("imd_category_code") == category.upper()]
    if quality == "qualified":
        rows = [r for r in rows if r["four_channel_ok"]]
    elif quality == "partial":
        rows = [r for r in rows if not r["four_channel_ok"]]
    if daylight:
        rows = [r for r in rows if r.get("daylight") == daylight.lower()]
    if partition:
        rows = [r for r in rows if r.get("partition") == partition.lower()]
    if on_disk is True:
        rows = [r for r in rows if r["verified_on_disk"]]
    elif on_disk is False:
        rows = [r for r in rows if not r["verified_on_disk"]]

    total = len(rows)
    start = (page - 1) * page_size
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, (total + page_size - 1) // page_size),
        "filters": {
            "storm": storm, "basin": basin, "year": year, "category": category,
            "quality": quality, "daylight": daylight, "partition": partition,
            "on_disk": on_disk,
        },
        "rows": rows[start:start + page_size],
    }


@router.get("/api/datamodule/options")
def options() -> dict[str, Any]:
    """Distinct filter values, so the UI cannot offer an empty choice."""
    rows = _index()["observations"]
    resolver = DataResolver(repo_root=BASE_DIR)
    ext_root = resolver.external_root
    enriched_rows: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        gid = item.get("identifier") or item.get("gId")
        # Lightweight check: observations are raw INSAT MOSDAC granules (external-only)
        local_hit = False
        ext_hit = False
        if gid:
            for sub in ("data/raw/satellite/insat/p15b", "data/raw/satellite/insat/p15d_a", "data/raw/satellite/insat/p15e_1", "data/raw/satellite/insat"):
                if (BASE_DIR / sub / gid).is_file():
                    local_hit = True
                    break
                if ext_root is not None and (ext_root / "mosdac_raw" / sub / gid).is_file():
                    ext_hit = True
                    break
        if local_hit:
            item["storage_status"] = "LOCAL_CORE"
            item["verified_on_disk"] = True
        elif ext_hit:
            item["storage_status"] = "EXTERNAL_ARCHIVED"
            item["verified_on_disk"] = True
        else:
            item["storage_status"] = "UNAVAILABLE"
            item["verified_on_disk"] = False
        enriched_rows.append(item)
    rows = enriched_rows
    # One representative on-disk observation per storm, for the gallery inspector.
    by_storm: dict[str, dict[str, Any]] = {}
    for r in rows:
        name = r.get("storm")
        if not name or not r.get("verified_on_disk"):
            continue
        if name not in by_storm:
            by_storm[name] = {
                "storm": name,
                "acquisition_utc": r.get("acquisition_utc"),
                "imd_wind_kt": r.get("imd_wind_kt"),
                "imd_category": r.get("imd_category"),
                "label_offset_bin": r.get("label_offset_bin"),
                "daylight": r.get("daylight"),
                "quality_status": r.get("quality_status"),
                "crop_valid_fraction": r.get("crop_valid_fraction"),
                "partition": r.get("partition"),
            }
    return {
        "storms": sorted({r["storm"] for r in rows if r["storm"]}),
        "basins": sorted({r["basin"] for r in rows if r["basin"]}),
        "years": sorted({int((r.get("acquisition_utc") or "0")[:4]) for r in rows
                         if r.get("acquisition_utc")}),
        "categories": sorted({r["imd_category"] for r in rows if r.get("imd_category")}),
        "category_codes": sorted({r["imd_category_code"] for r in rows if r.get("imd_category_code")}),
        "daylight": sorted({r["daylight"] for r in rows if r.get("daylight")}),
        "partitions": sorted({r["partition"] for r in rows if r.get("partition")}),
        "observations": list(by_storm.values()),
    }

@router.get("/api/datamodule/datasets")
def datasets() -> dict[str, Any]:
    """Dataset registry: one entry per dataset, with explicit sample units and live storage status."""
    return {"datasets": [_enrich_dataset(d) for d in _index()["datasets"]]}


# The EDA blocks are keyed by short source name, not by dataset_id.
_EDA_KEY = {
    "nasa_tropical_cyclone": "nasa",
    "tcir": "tcir",
    "ibtracs": "ibtracs",
    "insat3dr_l1c": "insat",
    "imd_rsmc": "imd",
    "module_b_windows": "module_b",
}


@router.get("/api/datamodule/datasets/{dataset_id}")
def dataset_detail(dataset_id: str) -> dict[str, Any]:
    for d in _index()["datasets"]:
        if d["dataset_id"] == dataset_id:
            enriched = _enrich_dataset(d)
            eda_block = dict(_index()["dataset_eda"].get(_EDA_KEY.get(dataset_id, dataset_id)) or {})
            if eda_block:
                eda_block["storage_status"] = enriched["storage_status"]
                eda_block["storage_detail"] = enriched["storage_detail"]
            return {"dataset": enriched, "eda": eda_block or None}
    return {"dataset": None, "eda": None}


@router.get("/api/datamodule/models")
def models() -> dict[str, Any]:
    """Model-to-dataset lineage. Trained / evaluated / proposed are distinct."""
    return {"models": _index()["models"]}


@router.get("/api/datamodule/compare")
def compare() -> dict[str, Any]:
    return _index()["comparison"]


@router.get("/api/datamodule/eda/{dataset_id}")
def dataset_eda(dataset_id: str) -> dict[str, Any]:
    eda = _index()["dataset_eda"].get(dataset_id)
    if eda is None:
        return {"dataset_id": dataset_id, "eda": None}
    return {"dataset_id": dataset_id, "eda": eda}
