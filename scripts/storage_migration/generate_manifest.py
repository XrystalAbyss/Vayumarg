"""Vayumarg S1 Gate 3: Generate SHA-256 Preservation Manifest for HF Private Archive."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/storage_migration/S1"
INVENTORY_CSV = OUT_DIR / "STORAGE_INVENTORY.csv"
MANIFEST_JSON = OUT_DIR / "STORAGE_HASH_MANIFEST.json"

ELIGIBLE_CLASSES = {"RESEARCH_ON_DEMAND", "COLD_ARCHIVE"}

PROVENANCE_MAP = {
    "tcir_ntu_typhoon_corpus": ("NTU TCIR (GridSat + CMORPH + JTWC/HURDAT2)", "MIT License (eligible for private HF dataset)"),
    "derived_insat_crops": ("Derived 201x201 INSAT-3DR/3DS crops (value-added product)", "Value-added research derivative (eligible for private HF dataset)"),
    "nasa_cyclone_benchmark": ("NASA Cyclone Wind Benchmark", "NASA Open Data (eligible for private HF dataset)"),
    "experimental_candidate_checkpoints": ("Vayumarg M3/M4B/V4 unselected candidate checkpoints", "Internal research artifact (eligible for private HF dataset)"),
    "backups_and_interim": ("Vayumarg local backup/interim data", "Internal project artifact (eligible for private HF dataset)"),
}


def build_manifest(
    inventory_csv: Path = INVENTORY_CSV,
    output_json: Path = MANIFEST_JSON,
    hf_repo_id: str = "<authenticated-HF-username>/Vayumarg-Research-Archive",
) -> dict[str, Any]:
    if not inventory_csv.is_file():
        raise FileNotFoundError(f"Inventory CSV not found: {inventory_csv}")

    files: list[dict[str, Any]] = []
    excluded_restricted_bytes = 0
    excluded_restricted_count = 0

    with inventory_csv.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            cls = row["classification"]
            sz = int(row["logical_bytes"])
            rel_raw = row["relative_path"].replace("\\", "/")
            if cls == "RESTRICTED_DO_NOT_UPLOAD":
                excluded_restricted_count += 1
                excluded_restricted_bytes += sz
                continue
            if rel_raw.endswith((".sql", ".db", ".sqlite", ".gitkeep")) or "/.env" in rel_raw:
                continue
            if cls not in ELIGIBLE_CLASSES:
                continue

            ds_id = row["dataset_identity"]
            prov, lic = PROVENANCE_MAP.get(ds_id, ("Vayumarg Research Corpus", "Project-internal / open research"))
            rel = row["relative_path"].replace("\\", "/")
            files.append(
                {
                    "relative_path": rel,
                    "size_bytes": sz,
                    "allocated_bytes": int(row["allocated_bytes"]),
                    "sha256": row["sha256"],
                    "dataset_identity": ds_id,
                    "source_provenance": prov,
                    "license_storage_classification": lic,
                    "retention_category": cls,
                    "destination_provider": "huggingface",
                    "remote_repo_id": hf_repo_id,
                    "remote_repo_type": "dataset",
                    "remote_visibility": "PRIVATE",
                    "remote_path": rel,
                    "remote_revision": None,
                }
            )

    files.sort(key=lambda x: x["size_bytes"], reverse=True)
    total_bytes = sum(f["size_bytes"] for f in files)
    manifest = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "destination_provider": "huggingface",
        "remote_repo_id": hf_repo_id,
        "remote_repo_type": "dataset",
        "remote_visibility": "PRIVATE",
        "eligible_file_count": len(files),
        "eligible_total_bytes": total_bytes,
        "eligible_total_gb": round(total_bytes / 1e9, 3),
        "excluded_restricted_count": excluded_restricted_count,
        "excluded_restricted_bytes": excluded_restricted_bytes,
        "excluded_restricted_gb": round(excluded_restricted_bytes / 1e9, 3),
        "files": files,
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    m = build_manifest()
    print(f"Manifest written: {m['eligible_file_count']} eligible files ({m['eligible_total_gb']} GB); excluded restricted: {m['excluded_restricted_count']} files ({m['excluded_restricted_gb']} GB)")
