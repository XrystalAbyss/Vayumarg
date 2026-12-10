"""Gate D0.3/D0.4: Repaired, Resumable, Checkpointed MOSDAC Batch Downloader.

Addresses all historical defects:
- BUG 1: Non-empty date intervals via generate_date_range(utc).
- BUG 2: Explicit src != dest guard preventing self-deletion.
- Auth failure (PermissionError) stops immediately without retrying.
- .part/.tmp files are never treated as valid completed granules.
- Checkpoints acquisition ledger after every file/batch.
- Enforces minimum 40 GiB free-space safety reserve.
- Never logs or persists credentials.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import h5py

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.ingestion.mosdac_client import SecureMOSDACDownloader  # noqa: E402
from vayumarg.ingestion.mosdac_date_utils import generate_date_range  # noqa: E402

EXPECTED_CHANNELS = ("IMG_TIR1", "IMG_TIR2", "IMG_WV", "IMG_MIR", "IMG_VIS", "IMG_SWIR")
MIN_FREE_GIB = 40.0
GIB = 1024 ** 3


def load_credentials_from_env_or_file(env_file: Path | None = None) -> tuple[str, str]:
    """Load MOSDAC credentials from environment or .env.local without logging them."""
    user = os.environ.get("MOSDAC_USERNAME", "").strip()
    pwd = os.environ.get("MOSDAC_PASSWORD", "")
    if user and pwd:
        return user, pwd

    candidate = env_file or (REPO / ".env.local")
    if candidate.is_file():
        for raw_line in candidate.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k == "MOSDAC_USERNAME" and not user:
                user = v
            elif k == "MOSDAC_PASSWORD" and not pwd:
                pwd = v
    return user, pwd


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_insat_hdf5(path: Path) -> tuple[bool, list[str], str]:
    """Verify file is not .part/.tmp, opens as HDF5, and contains all 6 core channels."""
    if not path.is_file():
        return False, [], "file_missing"
    if path.name.lower().endswith((".part", ".tmp")):
        return False, [], "incomplete_part_file"
    if path.stat().st_size == 0:
        return False, [], "zero_byte_file"
    try:
        with h5py.File(path, "r") as f:
            keys = sorted(f.keys())
            present = [c for c in EXPECTED_CHANNELS if c in keys]
            if len(present) < len(EXPECTED_CHANNELS):
                return False, present, f"missing_channels:{set(EXPECTED_CHANNELS) - set(present)}"
            return True, present, "ok"
    except Exception as exc:
        return False, [], f"hdf5_error:{exc}"


def safe_move_if_needed(src: Path, dest: Path) -> Path:
    """Explicit same-path guard (BUG 2 regression prevention)."""
    src_r = src.resolve()
    dest_r = dest.resolve()
    if src_r != dest_r:
        if dest_r.exists():
            dest_r.unlink()
        src_r.rename(dest_r)
    return dest_r


def free_gib(path: Path = REPO) -> float:
    return shutil.disk_usage(str(path)).free / GIB


def download_granule_with_backoff(
    downloader: SecureMOSDACDownloader,
    username: str,
    password: str,
    dataset_id: str,
    start_time: str,
    end_time: str,
    dest_dir: Path,
    granule_id: str,
    max_attempts: int = 3,
    base_backoff_sec: float = 2.0,
) -> list[Path]:
    """Download with bounded retries. Stops immediately on PermissionError (auth failure)."""
    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return downloader.execute_bounded_download(
                username=username,
                password=password,
                dataset_id=dataset_id,
                start_time=start_time,
                end_time=end_time,
                download_target_dir=dest_dir,
                max_files=1,
                granule_id=granule_id,
            )
        except PermissionError:
            # Auth failure must stop immediately without retrying
            raise
        except Exception as exc:
            last_exc = exc
            if attempt < max_attempts:
                time.sleep(base_backoff_sec * (2 ** (attempt - 1)))
    raise RuntimeError(f"Failed after {max_attempts} attempts: {last_exc}")


def run_batch(
    records: list[dict[str, Any]],
    dataset_id: str,
    dest_dir: Path,
    ledger_path: Path,
    failures_path: Path,
    max_downloads: int | None = None,
    max_bytes: int | None = None,
    dry_run: bool = False,
    rate_limit_delay_sec: float = 0.5,
) -> dict[str, Any]:
    """Reconcile and optionally download a list of granule records with checkpointing."""
    dest_dir = dest_dir.resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)

    prior_by_id: dict[str, dict[str, Any]] = {}
    if ledger_path.is_file():
        try:
            prior = json.loads(ledger_path.read_text(encoding="utf-8"))
            for row in prior.get("files", []):
                prior_by_id[row["identifier"]] = row
        except Exception:
            pass

    if not dry_run:
        username, password = load_credentials_from_env_or_file()
        if not username or not password:
            raise PermissionError("MOSDAC credentials not found in environment or .env.local")
    else:
        username, password = "", ""

    downloader = SecureMOSDACDownloader() if not dry_run else None
    results: dict[str, dict[str, Any]] = dict(prior_by_id)
    failures: list[dict[str, Any]] = []

    downloaded_count = 0
    downloaded_bytes = 0
    skipped_existing = 0
    failed_count = 0
    auth_aborted = False

    def save_checkpoint() -> None:
        summary = {
            "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "dataset_id": dataset_id,
            "dest_dir": str(dest_dir),
            "dry_run": dry_run,
            "total_target_records": len(records),
            "skipped_existing": skipped_existing,
            "downloaded_verified": downloaded_count,
            "downloaded_bytes": downloaded_bytes,
            "failed": failed_count,
            "auth_aborted": auth_aborted,
            "free_space_gib": round(free_gib(), 3),
            "files": list(results.values()),
        }
        ledger_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        failures_path.write_text(json.dumps({"failures": failures}, indent=2), encoding="utf-8")

    for idx, rec in enumerate(records, start=1):
        ident = rec["identifier"]
        dest = dest_dir / ident
        ok, channels, reason = verify_insat_hdf5(dest)
        if ok:
            skipped_existing += 1
            if ident not in results or results[ident].get("status") not in ("VERIFIED_PRESENT", "DOWNLOADED_VERIFIED"):
                results[ident] = {
                    **rec,
                    "status": "VERIFIED_PRESENT",
                    "local_path": str(dest),
                    "actual_bytes": dest.stat().st_size,
                    "sha256": prior_by_id.get(ident, {}).get("sha256") or sha256_of(dest),
                    "channels": channels,
                }
            continue

        if dry_run:
            results[ident] = {
                **rec,
                "status": "NEEDS_DOWNLOAD",
                "reason": reason,
            }
            continue

        # Safety & quota guards
        if free_gib() < MIN_FREE_GIB:
            failures.append({"identifier": ident, "gId": rec.get("gId"), "error": "disk_reserve_reached"})
            failed_count += 1
            break
        if max_downloads is not None and downloaded_count >= max_downloads:
            break
        if max_bytes is not None and downloaded_bytes >= max_bytes:
            break

        acq_utc = rec.get("acquisition_utc") or rec.get("utc")
        if not acq_utc:
            failures.append({"identifier": ident, "gId": rec.get("gId"), "error": "missing_acquisition_utc"})
            failed_count += 1
            continue

        start_time, end_time = generate_date_range(acq_utc)
        t0 = time.time()
        try:
            assert downloader is not None
            new_files = download_granule_with_backoff(
                downloader=downloader,
                username=username,
                password=password,
                dataset_id=dataset_id,
                start_time=start_time,
                end_time=end_time,
                dest_dir=dest_dir,
                granule_id=str(rec["gId"]),
                max_attempts=3,
            )
            if not new_files:
                raise RuntimeError("empty_download_result")
            matched = [p for p in new_files if p.name == ident] or new_files
            src = matched[0]
            final_path = safe_move_if_needed(src, dest)
            ok2, channels2, reason2 = verify_insat_hdf5(final_path)
            if not ok2:
                final_path.unlink(missing_ok=True)
                raise RuntimeError(f"post_download_verification_failed:{reason2}")

            sz = final_path.stat().st_size
            digest = sha256_of(final_path)
            downloaded_count += 1
            downloaded_bytes += sz
            results[ident] = {
                **rec,
                "status": "DOWNLOADED_VERIFIED",
                "local_path": str(final_path),
                "actual_bytes": sz,
                "sha256": digest,
                "channels": channels2,
                "elapsed_sec": round(time.time() - t0, 2),
            }
            print(f"[{idx}/{len(records)}] VERIFIED {ident} ({sz/1024**2:.1f} MiB in {results[ident]['elapsed_sec']}s)")
        except PermissionError as pe:
            auth_aborted = True
            failures.append({"identifier": ident, "gId": rec.get("gId"), "error": f"auth_failure:{pe}"})
            failed_count += 1
            save_checkpoint()
            raise
        except Exception as exc:
            failures.append({"identifier": ident, "gId": rec.get("gId"), "error": str(exc)})
            failed_count += 1
            print(f"[{idx}/{len(records)}] FAILED {ident}: {exc}")

        if downloaded_count % 5 == 0 or failed_count % 5 == 0:
            save_checkpoint()
        time.sleep(rate_limit_delay_sec)

    save_checkpoint()
    return json.loads(ledger_path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Gate D0.3/D0.4 Resumable MOSDAC Batch Downloader")
    parser.add_argument("--cohort", choices=["p15e_1", "p15b_prioritized"], required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-downloads", type=int, default=None)
    parser.add_argument("--max-gib", type=float, default=None)
    args = parser.parse_args()

    if args.cohort == "p15e_1":
        manifest = json.loads((REPO / "reports/v3/p15e_1_frozen_manifest.json").read_text(encoding="utf-8"))
        records = [
            {"storm_name": storm, **rec}
            for storm, v in manifest["storms"].items()
            for rec in v["selected"]
        ]
        dataset_id = manifest["product"]
        dest_dir = REPO / "data/raw/satellite/insat/p15e_1"
        ledger_path = REPO / "reports/evaluation_sprint/D0/p15e_1_d0_ledger.json"
    else:
        manifest = json.loads((REPO / "reports/evaluation_sprint/D0/p15b_prioritized_queue.json").read_text(encoding="utf-8"))
        records = manifest["records"]
        dataset_id = manifest["dataset_id"]
        dest_dir = REPO / "data/raw/satellite/insat/p15b"
        ledger_path = REPO / "reports/evaluation_sprint/D0/p15b_d0_ledger.json"

    failures_path = REPO / "reports/evaluation_sprint/D0/DOWNLOAD_FAILURES.json"
    max_bytes = int(args.max_gib * GIB) if args.max_gib is not None else None
    summary = run_batch(
        records=records,
        dataset_id=dataset_id,
        dest_dir=dest_dir,
        ledger_path=ledger_path,
        failures_path=failures_path,
        max_downloads=args.max_downloads,
        max_bytes=max_bytes,
        dry_run=args.dry_run,
    )
    print(
        f"Done: skipped={summary['skipped_existing']}, downloaded={summary['downloaded_verified']}, "
        f"failed={summary['failed']}, bytes={summary['downloaded_bytes']/GIB:.3f} GiB"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
