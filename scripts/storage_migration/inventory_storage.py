"""Vayumarg S1 Gate 1: Full Storage Inventory, SHA-256 Duplicate Detection & Runtime Dependency Map."""

from __future__ import annotations

import csv
import ctypes
import hashlib
import json
import os
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/storage_migration/S1"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def get_allocated_size_windows(path: Path) -> int:
    """Return actual on-disk allocated/compressed size on Windows, falling back to st_size."""
    try:
        high = ctypes.c_ulong(0)
        low = ctypes.windll.kernel32.GetCompressedFileSizeW(str(path), ctypes.byref(high))
        if low != 0xFFFFFFFF or ctypes.GetLastError() == 0:
            return (high.value << 32) | low
    except Exception:
        pass
    return path.stat().st_size


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_runtime_references() -> dict[str, list[str]]:
    """Scan src/, tests/, scripts/, and key manifests for referenced data/ and models/ paths."""
    pat = re.compile(r"""["']((?:data|models)/[^"'\s]+)["']""")
    refs: dict[str, set[str]] = defaultdict(set)

    scan_roots = [
        REPO / "src",
        REPO / "tests",
        REPO / "scripts",
        REPO / "start_vayumarg.ps1",
        REPO / "configs",
    ]
    for root in scan_roots:
        if not root.exists():
            continue
        files = [root] if root.is_file() else [f for f in root.rglob("*") if f.is_file() and f.suffix in {".py", ".ps1", ".yaml", ".yml", ".json", ".toml"}]
        for f in files:
            rel_src = f.relative_to(REPO).as_posix()
            txt = f.read_text(encoding="utf-8", errors="ignore")
            for m in pat.findall(txt):
                refs[m].add(rel_src)

    # Also include 49 verified checkpoints from MODEL_REGISTRY, M4B SELECTED_CANDIDATES, M3 ancestry
    reg_path = REPO / "reports/consolidation/U2/MODEL_REGISTRY.json"
    if reg_path.exists():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        for item in reg.get("models", {}).values():
            cp = item.get("checkpoint_path", "").replace("\\", "/")
            if cp:
                refs[cp].add("reports/consolidation/U2/MODEL_REGISTRY.json")

    m4b_path = REPO / "reports/evaluation_sprint/M4B/SELECTED_CANDIDATES.json"
    if m4b_path.exists():
        sel = json.loads(m4b_path.read_text(encoding="utf-8"))
        for md in sel.get("selected", {}).values():
            for s in md.get("finalist_seeds", []):
                cp = s.get("checkpoint", "").replace("\\", "/")
                if cp:
                    refs[cp].add("reports/evaluation_sprint/M4B/SELECTED_CANDIDATES.json")

    anc_path = REPO / "reports/evaluation_sprint/M4B/MODEL_ANCESTRY.json"
    if anc_path.exists():
        anc = json.loads(anc_path.read_text(encoding="utf-8"))
        for k in anc.get("m3_parent_checkpoints", {}):
            refs[f"models/vayumarg/candidates/m3/{k}.pt"].add("reports/evaluation_sprint/M4B/MODEL_ANCESTRY.json")

    return {k: sorted(v) for k, v in sorted(refs.items())}


def classify_path(rel_path: str, runtime_refs: dict[str, list[str]]) -> tuple[str, str, str]:
    """Return (classification, dataset_identity, hf_eligibility_reason)."""
    p = rel_path.replace("\\", "/")

    # Active demo crops & ASANI L1C_SGP & demo cache & manifests & indexes & catalog
    if p.startswith("data/processed/satellite/crops/") or p.startswith("data/processed/satellite/previews/"):
        return ("DEMO_LOCAL", "insat_demo_crops", "Keep local for offline demo & Satellite Laboratory")
    if p.startswith("data/demo_cache/") or p.startswith("data/manifests/") or p.startswith("data/indexes/") or p.startswith("data/catalog/") or p.startswith("data/tools/"):
        return ("CORE_LOCAL", "runtime_metadata_and_demo_cache", "Keep local for offline app & scientific provenance")
    if p in {"data/raw/ibtracs_ni_v04r01.csv", "data/processed/wind/"} or p.startswith("data/processed/wind/"):
        return ("CORE_LOCAL", "ibtracs_best_track", "Keep local for offline Module B replay")
    if p == "data/raw/ibtracs_ni_v04r01.csv.part":
        return ("REGENERABLE", "ibtracs_partial_download", "Incomplete .part file alongside complete ibtracs_ni_v04r01.csv")

    # 49 verified checkpoints + active production/candidate checkpoints
    if p in runtime_refs and any(s.startswith(("src/", "reports/consolidation/U2/", "reports/evaluation_sprint/M4B/")) for s in runtime_refs[p]):
        return ("CORE_LOCAL", "verified_or_runtime_checkpoint", "Keep local: immutable verified/runtime checkpoint")
    if p in {
        "models/vayumarg/track_gru_best.pt",
        "models/vayumarg/track_hybrid_residual_best.pt",
        "models/vayumarg/vision/satellite_cnn_best.pt",
        "models/vayumarg/vision/satellite_convlstm_best.pt",
    } or p.endswith(".json"):
        return ("CORE_LOCAL", "production_model_or_metrics", "Keep local for offline inference")

    # Raw MOSDAC granules -> RESTRICTED_DO_NOT_UPLOAD (ISRO MOSDAC non-redistribution terms)
    if (
        p.startswith("data/raw/satellite/insat/")
        or p.startswith("data/raw/satellite/insat_real/")
        or p.startswith("data/staging/satellite/mosdac_")
        or p == "data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5"
    ):
        return (
            "RESTRICTED_DO_NOT_UPLOAD",
            "mosdac_raw_l1b_l1c",
            "MOSDAC/SAC/ISRO terms prohibit third-party redistribution of raw standard granules without formal SAC/ISRO agreement",
        )

    # TCIR raw & processed
    if p.startswith("data/raw/satellite/tcir/") or p == "data/processed/satellite/tcir_io_clean.h5" or p == "data/processed/satellite/tcir_io_metadata.csv":
        return ("RESEARCH_ON_DEMAND", "tcir_ntu_typhoon_corpus", "Eligible for HF private dataset archive (research-only on-demand)")

    # Derived INSAT crops (value-added crops, not raw MOSDAC L1B/L1C granules)
    if p.startswith("data/processed/satellite/insat_l1c_crops_") or p.startswith("data/processed/datasets_"):
        return ("RESEARCH_ON_DEMAND", "derived_insat_crops", "Value-added derived HDF5 crops (not raw MOSDAC granules); eligible for HF private archive")

    # NASA Cyclone raw & processed
    if p.startswith("data/raw/satellite/nasa_cyclone/") or p.startswith("data/processed/satellite/nasa_cyclone/"):
        return ("COLD_ARCHIVE", "nasa_cyclone_benchmark", "NASA open data; eligible for HF private archive")

    # Non-verified experimental/intermediate checkpoints
    if p.startswith("models/vayumarg/vision/candidates/") or p.startswith("models/vayumarg/candidates/"):
        return ("COLD_ARCHIVE", "experimental_candidate_checkpoints", "Unselected candidate/evaluation checkpoints; eligible for HF private archive")

    # Backups / interim / derived
    if p.startswith("data/backups/") or p.startswith("data/interim/") or p.startswith("data/derived/"):
        return ("COLD_ARCHIVE", "backups_and_interim", "Local backup/interim artifacts; eligible for HF private archive")

    # Archive, logs, caches, scratch root files
    if p.startswith(("archive/", "logs/", ".pytest_cache/", ".ruff_cache/", ".playwright-mcp/")):
        return ("REGENERABLE", "logs_caches_and_archive", "Local cache/log/legacy archive")
    if p.startswith((".venv/", "frontend/node_modules/")):
        return ("CORE_LOCAL", "runtime_environment", "Local Python/Node runtime environment")

    return ("CORE_LOCAL", "repository_source_or_docs", "Core repository source, docs, or reports")


def main() -> None:
    runtime_refs = collect_runtime_references()

    # Inventory all files in data/, models/, archive/, plus root files >= 100 KB
    targets: list[Path] = []
    for folder in ("data", "models", "archive"):
        fp = REPO / folder
        if fp.exists():
            targets.extend(f for f in fp.rglob("*") if f.is_file())
    for item in REPO.iterdir():
        if item.is_file():
            targets.append(item)

    rows: list[dict[str, Any]] = []
    hash_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for f in targets:
        rel = f.relative_to(REPO).as_posix()
        st = f.stat()
        logical = st.st_size
        alloc = get_allocated_size_windows(f)
        cls, ds_id, reason = classify_path(rel, runtime_refs)
        # Compute SHA-256 for all data/ & models/ files (and any file >= 100 KB)
        digest = ""
        if rel.startswith(("data/", "models/")) or logical >= 100_000:
            digest = sha256_file(f)
            hash_groups[digest].append({"path": rel, "size_bytes": logical, "classification": cls})

        rows.append(
            {
                "relative_path": rel,
                "logical_bytes": logical,
                "allocated_bytes": alloc,
                "sha256": digest,
                "classification": cls,
                "dataset_identity": ds_id,
                "runtime_referenced": rel in runtime_refs,
                "notes": reason,
            }
        )

    rows.sort(key=lambda r: r["logical_bytes"], reverse=True)

    # Write STORAGE_INVENTORY.csv
    csv_path = OUT_DIR / "STORAGE_INVENTORY.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "relative_path",
                "logical_bytes",
                "allocated_bytes",
                "sha256",
                "classification",
                "dataset_identity",
                "runtime_referenced",
                "notes",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    # Duplicate summary (by exact SHA-256)
    duplicates = []
    dup_reclaimable_bytes = 0
    for digest, items in hash_groups.items():
        if len(items) > 1:
            sz = items[0]["size_bytes"]
            dup_reclaimable_bytes += sz * (len(items) - 1)
            duplicates.append({"sha256": digest, "size_bytes": sz, "count": len(items), "paths": [i["path"] for i in items]})
    duplicates.sort(key=lambda d: d["size_bytes"] * (d["count"] - 1), reverse=True)

    # Top-level totals for full repo (excl .git)
    top_totals = {}
    for item in REPO.iterdir():
        if item.name == ".git":
            continue
        if item.is_file():
            top_totals[item.name] = item.stat().st_size
        else:
            top_totals[item.name + "/"] = sum(f.stat().st_size for f in item.rglob("*") if f.is_file())

    # Classification totals across inventoried files
    cls_totals: dict[str, dict[str, int]] = defaultdict(lambda: {"count": 0, "logical_bytes": 0, "allocated_bytes": 0})
    for r in rows:
        c = cls_totals[r["classification"]]
        c["count"] += 1
        c["logical_bytes"] += r["logical_bytes"]
        c["allocated_bytes"] += r["allocated_bytes"]

    (OUT_DIR / "RUNTIME_DEPENDENCY_MAP.json").write_text(
        json.dumps(
            {
                "generated_utc": datetime.now(timezone.utc).isoformat(),
                "total_referenced_paths": len(runtime_refs),
                "references": runtime_refs,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    hf_eligible_bytes = (
        cls_totals["RESEARCH_ON_DEMAND"]["logical_bytes"] + cls_totals["COLD_ARCHIVE"]["logical_bytes"]
    )
    restricted_bytes = cls_totals["RESTRICTED_DO_NOT_UPLOAD"]["logical_bytes"]
    regenerable_bytes = cls_totals["REGENERABLE"]["logical_bytes"]
    total_repo_excl_git = sum(top_totals.values())

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "total_repo_bytes_excl_git": total_repo_excl_git,
        "total_repo_gb_excl_git": round(total_repo_excl_git / 1e9, 3),
        "inventoried_files_count": len(rows),
        "classification_breakdown": {
            k: {
                "count": v["count"],
                "logical_bytes": v["logical_bytes"],
                "logical_gb": round(v["logical_bytes"] / 1e9, 3),
                "allocated_bytes": v["allocated_bytes"],
            }
            for k, v in sorted(cls_totals.items())
        },
        "hf_private_archive_eligible_bytes": hf_eligible_bytes,
        "hf_private_archive_eligible_gb": round(hf_eligible_bytes / 1e9, 3),
        "restricted_do_not_upload_bytes": restricted_bytes,
        "restricted_do_not_upload_gb": round(restricted_bytes / 1e9, 3),
        "regenerable_local_cleanup_bytes": regenerable_bytes,
        "regenerable_local_cleanup_gb": round(regenerable_bytes / 1e9, 3),
        "total_reclaimable_bytes_if_offloaded_and_backed_up": hf_eligible_bytes + restricted_bytes + regenerable_bytes,
        "total_reclaimable_gb_if_offloaded_and_backed_up": round((hf_eligible_bytes + restricted_bytes + regenerable_bytes) / 1e9, 3),
        "sha256_duplicate_groups_count": len(duplicates),
        "sha256_duplicate_wasted_bytes": dup_reclaimable_bytes,
        "top_10_duplicates": duplicates[:10],
    }
    (OUT_DIR / "RECLAIMABLE_SPACE.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "top_10_duplicates"}, indent=2))


if __name__ == "__main__":
    main()
