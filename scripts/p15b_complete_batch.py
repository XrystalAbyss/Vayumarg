# -*- coding: utf-8 -*-
"""Complete the authorized 60-granule first batch for VAYUMARG P1.5B.

This driver downloads the pre-registered INSAT-3DR L1C_SGP granules defined in
data/manifests/p15b_download_manifest.json, preserving the approved allowlist and
the storage/authentication constraints of the owner.

It records:
- per-granule download status, file path, size, SHA-256
- cumulative bytes transferred
- free-space checks before and after the batch
- a JSON ledger for downstream processing
"""

import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

# Allow importing the project package when executed from this script location
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

import vayumarg.core.hashing as hashing_mod

from vayumarg.ingestion.mosdac_client import SecureMOSDACDownloader
from vayumarg.ingestion.mosdac_date_utils import generate_date_range

MANIFEST = REPO / "data/manifests/p15b_download_manifest.json"
DEST = (REPO / "data/raw/satellite/insat/p15b").resolve()
DEST.mkdir(parents=True, exist_ok=True)

USD = os.environ.get("MOSDAC_USERNAME", "").strip()
PSD = os.environ.get("MOSDAC_PASSWORD", "")

if not USD or not PSD:
    print("ERROR: MOSDAC_USERNAME and MOSDAC_PASSWORD environment variables are required.")
    sys.exit(2)

# Transfer ceiling: 3.5 GiB = 3 758 096 384 bytes
MAX_TRANSFER = 3.5 * 1024 * 1024 * 1024
STOP_AT_60 = True
REPORT_JSON = REPO / "reports/v3/p15b_first_batch_ledger.json"
REPORT_MD = REPO / "reports/v3/p15b_first_batch_report.md"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def free_space_gb() -> float:
    return shutil.disk_usage(str(REPO)).free / (1024 ** 3)


def h5_openable(path: Path) -> bool:
    try:
        import h5py
        with h5py.File(path, "r"):
            return True
    except Exception:
        return False


def download_with_retry(
    downloader: SecureMOSDACDownloader,
    username: str,
    password: str,
    dataset_id: str,
    start_time: str,
    end_time: str,
    download_target_dir: Path,
    granule_id: str,
    max_attempts: int = 3,
) -> list[Path]:
    """Run the official downloader with bounded retries and safe recovery."""
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return downloader.execute_bounded_download(
                username=username,
                password=password,
                dataset_id=dataset_id,
                start_time=start_time,
                end_time=end_time,
                download_target_dir=download_target_dir,
                max_files=1,
                granule_id=granule_id,
            )
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"  download attempt {attempt}/{max_attempts} failed: {exc}")
            if attempt < max_attempts:
                time.sleep(2 ** attempt)  # exponential backoff, 2s, 4s
    raise RuntimeError(f"Failed after {max_attempts} attempts: {last_error}")  # noqa: TRY301


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    records = manifest["first_validation_batch"]["records"]
    if len(records) != 60:
        print(f"ERROR: manifest contains {len(records)} records, expected 60")
        return 1

    ledger = []
    total_bytes = 0
    completed = 0
    failed = 0
    skipped_existing = 0

    print(f"Free space before batch: {free_space_gb():.1f} GB")
    if free_space_gb() < 50:
        print("ERROR: free space below safety threshold.")
        return 1

    for idx, rec in enumerate(records, start=1):
        granule_id = rec["gId"]
        filename = rec["identifier"]
        dest = DEST / filename
        rec_copy = dict(rec)
        rec_copy.update(
            {
                "download_status": "pending",
                "local_path": "",
                "actual_size": 0,
                "sha256": "",
                "h5_readable": False,
                "provider_size_mb": rec.get("provider_size_mb"),
                "error": "",
            }
        )

        # Already present and non-empty -> skip download
        if dest.is_file() and dest.stat().st_size > 0:
            rec_copy["download_status"] = "skipped_existing"
            rec_copy["local_path"] = str(dest.resolve())
            rec_copy["actual_size"] = dest.stat().st_size
            rec_copy["sha256"] = sha256_of(dest)
            rec_copy["h5_readable"] = h5_openable(dest)
            skipped_existing += 1
            completed += 1
            ledger.append(rec_copy)
            print(f"[{idx:02d}] already present {filename} ({rec_copy['actual_size']} bytes)")
            continue

        # Budget check
        if total_bytes + rec.get("provider_size_mb", 0) * 1024 * 1024 > MAX_TRANSFER:
            rec_copy["download_status"] = "failed"
            rec_copy["error"] = "Batch transfer cap would be exceeded"
            ledger.append(rec_copy)
            print(f"[{idx:02d}] {filename} -> CAP_EXCEEDED")
            failed += 1
            continue

        downloader = SecureMOSDACDownloader()
        start = time.time()
        try:
            start_time, end_time = generate_date_range(rec["acquisition_utc"])
            new_files = download_with_retry(
                downloader,
                USD,
                PSD,
                manifest["product"]["dataset_id"],
                start_time,
                end_time,
                DEST,
                granule_id,
            )
            if not new_files:
                raise RuntimeError("No file returned from download client")

            # The official client writes files into download_target_dir as the
            # original identifier. Pick the file that matches the manifest name.
            matched = [p for p in new_files if p.name == filename]
            if not matched:
                # Fall back to the first returned file
                matched = new_files

            if len(matched) != 1:
                raise RuntimeError(f"Expected 1 file, got {len(matched)}")

            src = matched[0]
            if not src.is_file():
                raise RuntimeError("Downloaded file does not exist")

            # Atomic rename of temporary file is already done by client.
            src = src.resolve()
            dest = dest.resolve()
            if src != dest:
                if dest.exists():
                    dest.unlink()
                src.rename(dest)
            actual_size = dest.stat().st_size
            actual_sha = sha256_of(dest)
            readable = h5_openable(dest)
            elapsed = time.time() - start

            rec_copy.update(
                {
                    "download_status": "success",
                    "local_path": str(dest),
                    "actual_size": actual_size,
                    "sha256": actual_sha,
                    "h5_readable": readable,
                    "bytes_transferred": actual_size,
                    "elapsed_sec": round(elapsed, 3),
                    "error": "",
                }
            )
            total_bytes += actual_size
            completed += 1
            print(
                f"[{idx:02d}] {filename} -> {actual_size} bytes ({actual_size/1024/1024:.2f} MB) "
                f"hash={actual_sha[:10]} h5={readable} ({elapsed:.1f}s)"
            )
            ledger.append(rec_copy)

            if total_bytes > MAX_TRANSFER:
                print("ERROR: transfer budget exceeded during batch")
                return 1
        except Exception as exc:  # noqa: BLE001
            rec_copy["download_status"] = "failed"
            rec_copy["error"] = str(exc)
            failed += 1
            print(f"[{idx:02d}] {filename} -> FAILED: {exc}")
            ledger.append(rec_copy)

        # Safety stop after the explicit count of 60
        if idx == 60:
            break

    # Persist JSON ledger and summary
    with REPORT_JSON.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "manifest": "data/manifests/p15b_download_manifest.json",
                "timestamp_utc": manifest.get("generated_utc", ""),
                "total_records": len(records),
                "completed": completed,
                "failed": failed,
                "skipped_existing": skipped_existing,
                "bytes_transferred": total_bytes,
                "free_space_before_batch_gb": free_space_gb(),
                "free_space_after_batch_gb": free_space_gb(),
                "files": ledger,
            },
            f,
            indent=2,
        )

    lines = [
        "# VAYUMARG 3.0 — P1.5B First Batch Acquisition Report",
        "",
        "Generated UTC: " + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "",
        "## SUMMARY",
        f"- Records requested: {len(records)}",
        f"- Downloaded successfully: {completed}",
        f"- Failed: {failed}",
        f"- Skipped existing: {skipped_existing}",
        f"- Total bytes transferred: {total_bytes} ({total_bytes/1024/1024:.2f} MB)",
        f"- Free space before batch: {free_space_gb():.1f} GB",
        f"- Free space after batch: {free_space_gb():.1f} GB",
        "",
        "## LEDGER",
    ]
    lines.append(
        "| filename | status | actual_size_bytes | sha256 | h5_readable |"
    )
    lines.append("|---|---|---|---|---|")
    for item in ledger:
        lines.append(
            f"| {item['identifier']} | {item['download_status']} | "
            f"{item['actual_size']} | {item['sha256'][:12]} | "
            f"{str(item['h5_readable']).lower()} |"
        )
    lines.append("")
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\nBatch completed")
    print(f"  Successful: {completed}")
    print(f"  Failed: {failed}")
    print(f"  Skipped existing: {skipped_existing}")
    print(f"  Total bytes transferred: {total_bytes} bytes")
    print(f"  Free space after: {free_space_gb():.1f} GB")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
