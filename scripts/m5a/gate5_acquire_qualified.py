"""Gate 5: Qualified Acquisition using M4A Range-Resumable MOSDAC Downloader."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from scripts.d0.mosdac_batch_acquire import load_credentials_from_env_or_file  # noqa: E402
from scripts.m4a.mosdac_resumable_downloader import GIB, MOSDACSession, download_one  # noqa: E402

MATCH_PATH = REPO / "reports/evaluation_sprint/M5A/LABEL_IMAGE_MATCHING.json"
DEST_DIR = REPO / "data/raw/satellite/insat/m5a_qualified"
OUT_LEDGER = REPO / "reports/evaluation_sprint/M5A/MOSDAC_ACQUISITION_RESULTS.json"


def save_ledger(completed: list[dict[str, Any]], failed: list[dict[str, Any]], new_bytes: int) -> None:
    total_bytes = sum(r.get("actual_bytes", 0) for r in completed)
    by_storm: dict[str, int] = {}
    hi_by_storm: dict[str, int] = {}
    for r in completed:
        sn = r["storm_name"]
        by_storm[sn] = by_storm.get(sn, 0) + 1
        if (r.get("usa_wind_kt") or 0) >= 64.0:
            hi_by_storm[sn] = hi_by_storm.get(sn, 0) + 1
    OUT_LEDGER.write_text(
        json.dumps(
            {
                "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "verified_count": len(completed),
                "total_verified_gib": round(total_bytes / GIB, 3),
                "total_verified_bytes": total_bytes,
                "new_session_bytes": new_bytes,
                "failed_count": len(failed),
                "by_storm": by_storm,
                "high_intensity_ge_64kt_by_storm": hi_by_storm,
                "records": completed,
                "failures": failed,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-granules", type=int, default=70)
    parser.add_argument("--max-gib", type=float, default=6.5)
    args = parser.parse_args()

    DEST_DIR.mkdir(parents=True, exist_ok=True)
    queue = json.loads(MATCH_PATH.read_text(encoding="utf-8"))["queue"]

    # Interleave across the 7 storms (prioritizing >=64kt first per storm)
    by_storm: dict[str, list[dict[str, Any]]] = {}
    for rec in queue:
        by_storm.setdefault(rec["storm_name"], []).append(rec)
    for k in by_storm:
        by_storm[k].sort(key=lambda r: (-(r.get("usa_wind_kt") or 0), r["acquisition_utc"]))

    interleaved = []
    max_len = max(len(v) for v in by_storm.values())
    for i in range(max_len):
        for nm in sorted(by_storm):
            if i < len(by_storm[nm]):
                interleaved.append(by_storm[nm][i])

    existing: dict[str, dict[str, Any]] = {}
    if OUT_LEDGER.is_file():
        old = json.loads(OUT_LEDGER.read_text(encoding="utf-8"))
        for r in old.get("records", []):
            if r.get("status") in ("DOWNLOADED_VERIFIED", "SKIPPED_VERIFIED"):
                existing[r["identifier"]] = r

    user, pwd = load_credentials_from_env_or_file()
    sess = MOSDACSession(user, pwd)
    sess.login()
    completed = list(existing.values())
    failed: list[dict[str, Any]] = []
    new_count, new_bytes, consec_fail = 0, 0, 0

    try:
        for rec in interleaved:
            if new_count >= args.max_granules or new_bytes >= args.max_gib * GIB:
                break
            if rec["identifier"] in existing:
                continue
            res = download_one(sess, rec, DEST_DIR)
            if res["status"] in ("DOWNLOADED_VERIFIED", "SKIPPED_VERIFIED"):
                completed.append(res)
                if res["status"] == "DOWNLOADED_VERIFIED":
                    new_count += 1
                    new_bytes += res["actual_bytes"]
                    consec_fail = 0
                    print(f"[{new_count}] OK {rec['storm_name']} ({rec['usa_wind_kt']}kt) {rec['identifier']} ({res['actual_bytes']/1024**2:.1f} MiB in {res['elapsed_sec']}s)")
            else:
                failed.append(res)
                consec_fail += 1
                print(f"[FAIL] {rec['storm_name']} {rec['identifier']}: {res.get('error')}")
                if consec_fail >= 5:
                    print("Stopping after 5 consecutive failures.")
                    break
            if (new_count + len(failed)) % 5 == 0:
                save_ledger(completed, failed, new_bytes)
    finally:
        sess.logout()
        save_ledger(completed, failed, new_bytes)

    print(f"Gate 5 complete: new={new_count} ({new_bytes/GIB:.3f} GiB), total_verified={len(completed)}, failed={len(failed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
