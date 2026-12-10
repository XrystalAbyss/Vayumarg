"""Vayumarg S1-E: Fail-Closed Dual-Manifest Pre-Delete Audit & Authorized Cleanup."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(r"C:\Users\astra\Desktop\Project\Vayumarg").resolve()
EXT_ROOT = Path(r"D:\VAYUMARG_ARCHIVE").resolve()
S1D_DIR = REPO / "reports/storage_migration/S1_D"
S1E_DIR = REPO / "reports/storage_migration/S1_E"
S1E_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_HEAD = "b85b33be1950bea43165433ef2b0f349510186b0"
EXPECTED_VOL_GUID = "9ea64e8a-9fa7-4978-ab29-9c444513850c"

PROTECTED_PREFIXES = (
    "data/processed/satellite/crops/",
    "data/processed/satellite/previews/",
    "data/manifests/",
    "data/indexes/",
    "data/catalog/",
    "data/demo_cache/",
    "data/backups/",
    ".venv/",
    "frontend/",
    "src/",
    "tests/",
    "scripts/",
    "reports/",
    ".git/",
)
PROTECTED_EXACT = {
    "data/raw/ibtracs_ni_v04r01.csv",
    "models/vayumarg/track_gru_best.pt",
    "models/vayumarg/track_hybrid_residual_best.pt",
    "models/vayumarg/vision/satellite_cnn_best.pt",
    "models/vayumarg/vision/satellite_convlstm_best.pt",
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_reparse_point(path: Path) -> bool:
    try:
        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
        return attrs != -1 and bool(attrs & 0x0400)
    except Exception:
        return path.is_symlink()


def _load_protected_set() -> set[str]:
    protected = set(PROTECTED_EXACT)
    reg = json.loads((REPO / "reports/consolidation/U2/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    for item in reg["models"].values():
        protected.add(item["checkpoint_path"].replace("\\", "/"))
    sel = json.loads((REPO / "reports/evaluation_sprint/M4B/SELECTED_CANDIDATES.json").read_text(encoding="utf-8"))
    for md in sel["selected"].values():
        for s in md["finalist_seeds"]:
            protected.add(s["checkpoint"].replace("\\", "/"))
    protected.add("models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt")
    return protected


def _free_bytes(drive: str) -> int:
    free = ctypes.c_ulonglong(0)
    ctypes.windll.kernel32.GetDiskFreeSpaceExW(drive, ctypes.byref(free), None, None)
    return int(free.value)


def _repo_logical_bytes() -> int:
    total = 0
    for item in REPO.iterdir():
        if item.name == ".git":
            continue
        if item.is_file():
            total += item.stat().st_size
        else:
            for f in item.rglob("*"):
                if f.is_file():
                    total += f.stat().st_size
    return total


def _verify_drive_identity() -> None:
    ident = json.loads((EXT_ROOT / "ARCHIVE_IDENTITY.json").read_text(encoding="utf-8"))
    if EXPECTED_VOL_GUID not in ident.get("volume_unique_id", "").lower():
        raise RuntimeError("ARCHIVE_IDENTITY.json volume GUID mismatch!")
    out = subprocess.check_output(
        ["powershell", "-NoProfile", "-Command", "(Get-Volume -DriveLetter D).UniqueId"],
        text=True,
    ).strip()
    if EXPECTED_VOL_GUID not in out.lower():
        raise RuntimeError(f"Live D: volume GUID mismatch: {out}")


def _audit_manifest(
    entries: list[dict[str, Any]],
    bucket: str,
    protected_exact: set[str],
    seen_paths: set[str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    verified_items: list[dict[str, Any]] = []
    missing_dst = 0
    hash_mismatches = 0
    unauthorized = 0
    protected_hits = 0
    reparse_hits = 0

    for idx, entry in enumerate(entries, start=1):
        rel = entry["relative_path"].replace("\\", "/")
        if rel in seen_paths or rel.startswith("/") or ".." in rel.split("/"):
            unauthorized += 1
            continue
        seen_paths.add(rel)

        if rel in protected_exact or any(rel.startswith(p) for p in PROTECTED_PREFIXES):
            protected_hits += 1
            continue

        src = (REPO / rel).resolve()
        dst = (EXT_ROOT / bucket / rel).resolve()
        try:
            src.relative_to(REPO)
            dst.relative_to(EXT_ROOT / bucket)
        except ValueError:
            unauthorized += 1
            continue

        if _is_reparse_point(src) or src.is_symlink() or _is_reparse_point(dst) or dst.is_symlink():
            reparse_hits += 1
            continue

        if not src.is_file():
            unauthorized += 1
            continue
        if not dst.is_file():
            missing_dst += 1
            continue

        exp_size = int(entry.get("dst_size") or entry.get("src_size") or entry.get("size_bytes"))
        exp_sha = entry["dst_sha256"]
        if src.stat().st_size != exp_size or dst.stat().st_size != exp_size:
            hash_mismatches += 1
            continue

        src_sha = _sha256_file(src)
        dst_sha = _sha256_file(dst)
        if src_sha != exp_sha or dst_sha != exp_sha:
            hash_mismatches += 1
            continue

        verified_items.append(
            {
                "relative_path": rel,
                "size_bytes": exp_size,
                "sha256": exp_sha,
                "bucket": bucket,
            }
        )
        if exp_size >= 100_000_000 or idx % 500 == 0 or idx == len(entries):
            print(f"[AUDIT {bucket} {idx}/{len(entries)}] verified={len(verified_items)} ({rel})", flush=True)

    summary = {
        "expected_count": len(entries),
        "verified_count": len(verified_items),
        "verified_bytes": sum(x["size_bytes"] for x in verified_items),
        "missing_dst": missing_dst,
        "hash_mismatches": hash_mismatches,
        "unauthorized": unauthorized,
        "protected_hits": protected_hits,
        "reparse_hits": reparse_hits,
    }
    return verified_items, summary


def _execute_cleanup(items: list[dict[str, Any]], ledger_path: Path, verify_d_each: bool) -> dict[str, Any]:
    records = []
    deleted = 0
    bytes_removed = 0
    failures = []

    for idx, item in enumerate(items, start=1):
        if verify_d_each:
            if not (EXT_ROOT / "ARCHIVE_IDENTITY.json").is_file():
                raise RuntimeError("D: ARCHIVE_IDENTITY.json became unreadable during MOSDAC cleanup!")
        rel = item["relative_path"]
        src = (REPO / rel).resolve()
        dst = (EXT_ROOT / item["bucket"] / rel).resolve()
        exp_sz = item["size_bytes"]

        if not src.is_file() or not dst.is_file() or src.stat().st_size != exp_sz or dst.stat().st_size != exp_sz:
            failures.append({"relative_path": rel, "reason": "pre_unlink_recheck_failed"})
            break
        if _is_reparse_point(src) or src.is_symlink():
            failures.append({"relative_path": rel, "reason": "unexpected_symlink"})
            break

        src.unlink()
        if src.exists():
            failures.append({"relative_path": rel, "reason": "unlink_did_not_remove"})
            break

        deleted += 1
        bytes_removed += exp_sz
        records.append({"relative_path": rel, "size_bytes": exp_sz, "sha256": item["sha256"], "status": "DELETED"})
        if idx % 500 == 0 or idx == len(items):
            print(f"[DELETE {item['bucket']} {idx}/{len(items)}] deleted={deleted} bytes={bytes_removed}", flush=True)

    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "bucket": items[0]["bucket"] if items else "",
        "deleted_files": deleted,
        "deleted_bytes": bytes_removed,
        "failures": failures,
        "records": records,
    }
    ledger_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if failures:
        raise RuntimeError(f"Cleanup halted on failure: {failures}")
    return payload


def main() -> int:
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(REPO), text=True).strip()
    if head != EXPECTED_HEAD:
        raise RuntimeError(f"HEAD mismatch: expected {EXPECTED_HEAD}, got {head}")
    _verify_drive_identity()

    c_free_before = _free_bytes("C:\\")
    d_free_before = _free_bytes("D:\\")
    c_proj_before = _repo_logical_bytes()

    man_a = json.loads((S1D_DIR / "D_VERIFIED_HF_CLEANUP_MANIFEST.json").read_text(encoding="utf-8"))
    man_b = json.loads((S1D_DIR / "D_VERIFIED_MOSDAC_CLEANUP_MANIFEST.json").read_text(encoding="utf-8"))
    protected_exact = _load_protected_set()
    seen: set[str] = set()

    items_a, sum_a = _audit_manifest(man_a["files"], "hf_research", protected_exact, seen)
    items_b, sum_b = _audit_manifest(man_b["files"], "mosdac_raw", protected_exact, seen)

    audit = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_head": head,
        "c_free_bytes_before": c_free_before,
        "c_project_logical_bytes_before": c_proj_before,
        "d_free_bytes": d_free_before,
        "archive_identity": json.loads((EXT_ROOT / "ARCHIVE_IDENTITY.json").read_text(encoding="utf-8")),
        "manifest_a": sum_a,
        "manifest_b": sum_b,
        "total_verified_files": sum_a["verified_count"] + sum_b["verified_count"],
        "total_verified_bytes": sum_a["verified_bytes"] + sum_b["verified_bytes"],
    }
    (S1E_DIR / "PRE_DELETE_AUDIT.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    shutil.copy2(S1E_DIR / "PRE_DELETE_AUDIT.json", EXT_ROOT / "manifests" / "PRE_DELETE_AUDIT.json")

    for label, s in (("Manifest A", sum_a), ("Manifest B", sum_b)):
        if (
            s["verified_count"] != s["expected_count"]
            or s["missing_dst"]
            or s["hash_mismatches"]
            or s["unauthorized"]
            or s["protected_hits"]
            or s["reparse_hits"]
        ):
            raise RuntimeError(f"PRE-DELETE AUDIT FAILED for {label}: {s}")

    # Gate 5: Manifest A cleanup
    res_a = _execute_cleanup(items_a, S1E_DIR / "MANIFEST_A_CLEANUP_LEDGER.json", verify_d_each=False)
    # Revalidate D: before Manifest B
    _verify_drive_identity()
    # Gate 6: Manifest B cleanup
    res_b = _execute_cleanup(items_b, S1E_DIR / "MANIFEST_B_CLEANUP_LEDGER.json", verify_d_each=True)

    # Gate 7: Post-cleanup storage audit
    c_free_after = _free_bytes("C:\\")
    c_proj_after = _repo_logical_bytes()
    post_storage = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "manifest_a_deleted_files": res_a["deleted_files"],
        "manifest_a_deleted_bytes": res_a["deleted_bytes"],
        "manifest_b_deleted_files": res_b["deleted_files"],
        "manifest_b_deleted_bytes": res_b["deleted_bytes"],
        "total_deleted_files": res_a["deleted_files"] + res_b["deleted_files"],
        "total_deleted_bytes": res_a["deleted_bytes"] + res_b["deleted_bytes"],
        "c_free_bytes_before": c_free_before,
        "c_free_bytes_after": c_free_after,
        "c_free_space_gained_bytes": c_free_after - c_free_before,
        "c_project_logical_bytes_before": c_proj_before,
        "c_project_logical_bytes_after": c_proj_after,
        "c_project_logical_gb_after": round(c_proj_after / 1e9, 3),
    }
    (S1E_DIR / "POST_DELETE_STORAGE.json").write_text(json.dumps(post_storage, indent=2), encoding="utf-8")
    shutil.copy2(S1E_DIR / "MANIFEST_A_CLEANUP_LEDGER.json", EXT_ROOT / "manifests" / "MANIFEST_A_CLEANUP_LEDGER.json")
    shutil.copy2(S1E_DIR / "MANIFEST_B_CLEANUP_LEDGER.json", EXT_ROOT / "manifests" / "MANIFEST_B_CLEANUP_LEDGER.json")
    print(json.dumps(post_storage, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
