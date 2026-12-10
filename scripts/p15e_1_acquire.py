# -*- coding: utf-8 -*-
"""P1.5E-1 - acquire the authorised 112-granule high-intensity cohort.

Frozen manifest only.  Verifies every granule physically, records SHA-256,
tracks accounted network bytes against a 7.5 GiB hard cap, and never repeats
the historical `dest.unlink()`-before-rename bug.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from vayumarg.ingestion.mosdac_client import SecureMOSDACDownloader  # noqa: E402
from vayumarg.ingestion.mosdac_date_utils import generate_date_range  # noqa: E402

MANIFEST = REPO / "reports/v3/p15e_1_frozen_manifest.json"
DEST = (REPO / "data/raw/satellite/insat/p15e_1").resolve()
LEDGER = REPO / "reports/v3/p15e_1_acquisition_ledger.json"

HARD_CAP_BYTES = 7.5 * 1024**3
MIN_FREE_GIB = 40.0
MAX_ATTEMPTS = 5
EXPECTED_CHANNELS = ("IMG_TIR1", "IMG_TIR2", "IMG_WV", "IMG_MIR", "IMG_VIS", "IMG_SWIR")

logger = logging.getLogger("vayumarg.ingestion.mosdac_client")


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def free_gib() -> float:
    return shutil.disk_usage(str(REPO)).free / 1073741824


def h5_ok(p: Path) -> tuple[bool, list[str]]:
    try:
        import h5py
        with h5py.File(p, "r") as f:
            return True, sorted(f.keys())
    except Exception as exc:  # noqa: BLE001
        return False, [f"ERR:{exc}"]


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "smoke"
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    records = []
    for storm, v in manifest["storms"].items():
        for p in v["selected"]:
            records.append({"storm": storm, **p, "identifier": p["identifier"]})

    if mode == "smoke":
        seen, chosen = set(), []
        for r in records:
            if r["storm"] not in seen:
                seen.add(r["storm"])
                chosen.append(r)
        records = chosen
    elif mode != "all":
        raise SystemExit(f"unknown mode {mode!r}")

    username = os.environ.get("MOSDAC_USERNAME", "").strip()
    password = os.environ.get("MOSDAC_PASSWORD", "")
    if not username or not password:
        print("ERROR: MOSDAC_USERNAME / MOSDAC_PASSWORD not set - stopping at the authentication gate.")
        return 2

    DEST.mkdir(parents=True, exist_ok=True)
    print(f"mode={mode} records={len(records)} dest={DEST}")
    print(f"free space before: {free_gib():.1f} GiB (reserve {MIN_FREE_GIB})")
    if free_gib() < MIN_FREE_GIB:
        print("ERROR: free space below reserve.")
        return 1

    ledger = []
    if LEDGER.is_file():
        try:
            prev = json.loads(LEDGER.read_text(encoding="utf-8")).get("files", [])
            ledger.extend(prev)
            print(f"resuming: {len(prev)} prior records loaded from ledger")
        except Exception as exc:  # noqa: BLE001
            print(f"WARNING: could not read prior ledger ({exc}); starting fresh")
    total = sum(r.get("actual_size", 0) for r in ledger if r.get("download_status") == "success")
    ok = fail = skipped = 0
    downloader = SecureMOSDACDownloader()
    t_start = time.time()

    for i, rec in enumerate(records, start=1):
        name = rec["identifier"]
        dest = DEST / name
        row = dict(rec)
        row.update({"local_path": "", "actual_size": 0, "sha256": "", "h5_readable": False,
                    "download_status": "pending", "error": ""})

        if dest.is_file() and dest.stat().st_size > 0:
            good, keys = h5_ok(dest)
            present = [k for k in keys if k.startswith("IMG_") and not k.endswith(("_RADIANCE", "_TEMP", "_ALBEDO"))]
            if not good or not all(c in present for c in EXPECTED_CHANNELS):
                logger.warning("Existing %s failed verification (h5=%s); re-acquiring", name, good)
                dest.unlink()
            else:
                row.update({"download_status": "skipped_existing", "local_path": str(dest),
                            "actual_size": dest.stat().st_size, "sha256": sha256_of(dest),
                            "h5_readable": True, "channels_present": present})
                skipped += 1
                print(f"[{i:03d}/{len(records)}] already present {name}")
                ledger.append(row)
                continue

        if total + 90 * 1024 * 1024 > HARD_CAP_BYTES:
            row["download_status"] = "failed"
            row["error"] = "hard transfer cap would be exceeded"
            fail += 1
            ledger.append(row)
            print(f"[{i:03d}/{len(records)}] {name} -> CAP")
            continue

        t_utc = rec.get("utc")
        if not t_utc:
            row["download_status"] = "failed"
            row["error"] = "manifest record has no acquisition UTC"
            fail += 1
            ledger.append(row)
            continue
        start_time, end_time = generate_date_range(t_utc)
        t0 = time.time()
        last_err = "no attempt made"
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                new_files = downloader.execute_bounded_download(
                    username=username, password=password,
                    dataset_id=manifest["product"],
                    start_time=start_time, end_time=end_time,
                    download_target_dir=DEST, max_files=1,
                    granule_id=str(rec["gId"]),
                )
                if not new_files:
                    raise RuntimeError("No file returned from download client")
                matched = [p for p in new_files if p.name == name] or new_files
                if len(matched) != 1:
                    raise RuntimeError(f"expected 1 file, got {len(matched)}")
                src = matched[0].resolve()
                dest_r = dest.resolve()
                if not src.is_file():
                    raise RuntimeError("downloaded file does not exist")
                if src != dest_r:
                    if dest_r.exists():
                        dest_r.unlink()
                    src.rename(dest_r)
                good, keys = h5_ok(dest_r)
                present = [k for k in keys if k.startswith("IMG_") and not k.endswith(("_RADIANCE", "_TEMP", "_ALBEDO"))]
                if not good or not all(c in present for c in EXPECTED_CHANNELS):
                    dest_r.unlink(missing_ok=True)
                    raise RuntimeError(f"downloaded file failed verification (h5={good})")
                row.update({"download_status": "success", "local_path": str(dest_r),
                            "actual_size": dest_r.stat().st_size, "sha256": sha256_of(dest_r),
                            "h5_readable": True, "channels_present": present,
                            "elapsed_sec": round(time.time() - t0, 1), "attempts": attempt})
                total += row["actual_size"]
                ok += 1
                print(f"[{i:03d}/{len(records)}] {name} -> {row['actual_size']} B h5=True "
                      f"({row['elapsed_sec']}s, attempt {attempt})")
                break
            except Exception as exc:  # noqa: BLE001
                last_err = str(exc)
                if attempt < MAX_ATTEMPTS:
                    print(f"[{i:03d}/{len(records)}] {name} -> attempt {attempt} failed ({exc}); retrying")
                    time.sleep(5)
                else:
                    row["download_status"] = "failed"
                    row["error"] = f"{last_err} (after {MAX_ATTEMPTS} attempts)"
                    fail += 1
                    print(f"[{i:03d}/{len(records)}] {name} -> FAILED: {row['error']}")
        ledger.append(row)

    deduped = {r["identifier"]: r for r in ledger}
    ledger = list(deduped.values())
    total = sum(r.get("actual_size", 0) for r in ledger if r.get("download_status") == "success")
    LEDGER.write_text(json.dumps({
        "mode": mode, "product": manifest["product"], "satellite": manifest["satellite"],
        "records": len(records), "success": ok, "failed": fail, "skipped_existing": skipped,
        "accounted_bytes": total, "accounted_gib": round(total / 1073741824, 4),
        "hard_cap_gib": 7.5, "cap_margin_gib": round(7.5 - total / 1073741824, 4),
        "free_space_after_gib": round(free_gib(), 1),
        "elapsed_sec": round(time.time() - t_start, 1),
        "files": ledger,
    }, indent=2), encoding="utf-8")
    print(f"\ncompleted: ok={ok} failed={fail} skipped={skipped} "
          f"accounted={total} B ({total/1073741824:.3f} GiB)")
    print(f"free space after: {free_gib():.1f} GiB")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
