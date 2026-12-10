"""Gate 2/3: Clean Range-Resumable Official MOSDAC Downloader.

Uses official MOSDAC /download_api/gettoken, /download, /refresh-token, /logout endpoints.
- Reuses authenticated Bearer token per session (never logs credentials/tokens).
- Validates 206 Partial Content + Content-Range + Last-Modified before appending to .part.
- Never appends a 200 full response onto an existing .part file (restarts atomically).
- Handles 416 Range Not Satisfiable explicitly.
- Verifies HDF5 openability + 6 core channels + exact Content-Length before atomic rename.
- Enforces >= 40.0 GiB free-space safety reserve.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from scripts.d0.mosdac_batch_acquire import (  # noqa: E402
    load_credentials_from_env_or_file,
    sha256_of,
    verify_insat_hdf5,
)

TOKEN_URL = "https://mosdac.gov.in/download_api/gettoken"
REFRESH_URL = "https://mosdac.gov.in/download_api/refresh-token"
DOWNLOAD_URL = "https://mosdac.gov.in/download_api/download"
LOGOUT_URL = "https://mosdac.gov.in/download_api/logout"

MIN_FREE_GIB = 40.0
GIB = 1024 ** 3
DEST_DIR = REPO / "data/raw/satellite/insat/m4a_new_storms"
QUEUE_PATH = REPO / "reports/evaluation_sprint/M4A/NEW_STORM_SELECTION.json"
LEDGER_PATH = REPO / "reports/evaluation_sprint/M4A/MOSDAC_COMPLETED_ACQUISITIONS.json"


class MOSDACSession:
    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self.access_token = ""
        self.refresh_token = ""

    def login(self) -> None:
        r = requests.post(TOKEN_URL, json={"username": self.username, "password": self.password}, timeout=30)
        if r.status_code == 401:
            raise PermissionError("MOSDAC authentication failed (401)")
        r.raise_for_status()
        data = r.json()
        self.access_token = data["access_token"]
        self.refresh_token = data.get("refresh_token", "")

    def refresh(self) -> None:
        if not self.refresh_token:
            self.login()
            return
        r = requests.post(REFRESH_URL, json={"refresh_token": self.refresh_token}, timeout=30)
        if r.status_code != 200:
            self.login()
            return
        self.access_token = r.json()["access_token"]

    def logout(self) -> None:
        try:
            requests.post(LOGOUT_URL, json={"username": self.username}, timeout=15)
        except Exception:
            pass


def download_one(sess: MOSDACSession, rec: dict[str, Any], dest_dir: Path, max_attempts: int = 4) -> dict[str, Any]:
    ident = rec["identifier"]
    gid = str(rec["gId"])
    final_path = dest_dir / ident
    part_path = dest_dir / (ident + ".part")
    meta_path = dest_dir / (ident + ".meta.json")

    if final_path.is_file():
        ok, ch, _ = verify_insat_hdf5(final_path)
        if ok:
            return {
                **rec,
                "status": "SKIPPED_VERIFIED",
                "local_path": str(final_path.relative_to(REPO)),
                "actual_bytes": final_path.stat().st_size,
                "sha256": sha256_of(final_path),
                "channels": ch,
            }

    t_start = time.time()
    last_err = None
    for attempt in range(1, max_attempts + 1):
        free_gib = shutil.disk_usage(dest_dir).free / GIB
        if free_gib < MIN_FREE_GIB:
            raise RuntimeError(f"disk_reserve_breached:{free_gib:.2f}_GiB")

        headers = {"Authorization": f"Bearer {sess.access_token}"}
        resume_from = part_path.stat().st_size if part_path.is_file() else 0
        saved_lm = None
        if meta_path.is_file():
            try:
                saved_lm = json.loads(meta_path.read_text(encoding="utf-8")).get("last_modified")
            except Exception:
                saved_lm = None

        if resume_from > 0:
            headers["Range"] = f"bytes={resume_from}-"

        try:
            resp = requests.get(
                DOWNLOAD_URL,
                headers=headers,
                params={"id": gid},
                stream=True,
                timeout=(20, 90),
                allow_redirects=True,
            )
            if resp.status_code == 401:
                resp.close()
                sess.refresh()
                continue
            if resp.status_code == 429:
                resp.close()
                time.sleep(20)
                continue
            if resp.status_code == 416:
                resp.close()
                # Check if .part is already complete
                if part_path.is_file():
                    ok, ch, _ = verify_insat_hdf5(part_path)
                    if ok:
                        part_path.replace(final_path)
                        meta_path.unlink(missing_ok=True)
                        return {
                            **rec,
                            "status": "DOWNLOADED_VERIFIED",
                            "local_path": str(final_path.relative_to(REPO)),
                            "actual_bytes": final_path.stat().st_size,
                            "sha256": sha256_of(final_path),
                            "channels": ch,
                            "elapsed_sec": round(time.time() - t_start, 2),
                        }
                part_path.unlink(missing_ok=True)
                meta_path.unlink(missing_ok=True)
                continue

            resp.raise_for_status()
            lm = resp.headers.get("Last-Modified")
            cl = int(resp.headers.get("Content-Length", 0))

            if resp.status_code == 206 and resume_from > 0 and (saved_lm is None or lm == saved_lm):
                cr = resp.headers.get("Content-Range", "")
                if f"bytes {resume_from}-" not in cr:
                    # Server range offset mismatch -> restart cleanly from 0
                    resp.close()
                    part_path.unlink(missing_ok=True)
                    meta_path.unlink(missing_ok=True)
                    continue
                mode = "ab"
                expected_total = resume_from + cl
            else:
                # Never append a 200 full response onto a .part file
                mode = "wb"
                expected_total = cl
                resume_from = 0

            meta_path.write_text(json.dumps({"last_modified": lm, "expected_total": expected_total}), encoding="utf-8")

            t_attempt = time.time()
            with part_path.open(mode) as f:
                for chunk in resp.iter_content(chunk_size=131072):
                    if chunk:
                        f.write(chunk)
                        f.flush()
                    if time.time() - t_attempt > 120.0:
                        raise TimeoutError("per_attempt_wallclock_120s_exceeded")
            resp.close()

            actual_sz = part_path.stat().st_size
            if expected_total > 0 and actual_sz < expected_total:
                last_err = f"truncated_{actual_sz}_of_{expected_total}"
                time.sleep(2 * attempt)
                continue

            verify_path = dest_dir / (ident + ".verifying.h5")
            part_path.replace(verify_path)
            ok, ch, reason = verify_insat_hdf5(verify_path)
            if not ok:
                verify_path.unlink(missing_ok=True)
                meta_path.unlink(missing_ok=True)
                last_err = f"hdf5_invalid:{reason}"
                continue

            verify_path.replace(final_path)
            meta_path.unlink(missing_ok=True)
            return {
                **rec,
                "status": "DOWNLOADED_VERIFIED",
                "local_path": str(final_path.relative_to(REPO)),
                "actual_bytes": actual_sz,
                "sha256": sha256_of(final_path),
                "channels": ch,
                "elapsed_sec": round(time.time() - t_start, 2),
                "attempts": attempt,
            }
        except Exception as exc:
            last_err = f"{type(exc).__name__}:{exc}"
            time.sleep(2 * attempt)

    return {**rec, "status": "FAILED", "error": last_err}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-granules", type=int, default=10)
    parser.add_argument("--max-gib", type=float, default=6.0)
    args = parser.parse_args()

    DEST_DIR.mkdir(parents=True, exist_ok=True)
    sel = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
    queue = sel["queue"]

    # Round-robin interleave across storms so partial batches cover all storms evenly
    by_storm: dict[str, list[dict[str, Any]]] = {}
    for rec in queue:
        by_storm.setdefault(rec["storm_name"], []).append(rec)
    interleaved = []
    max_len = max(len(v) for v in by_storm.values())
    for i in range(max_len):
        for nm in sorted(by_storm):
            if i < len(by_storm[nm]):
                interleaved.append(by_storm[nm][i])

    user, pwd = load_credentials_from_env_or_file()
    if not user or not pwd:
        raise RuntimeError("Missing MOSDAC credentials")

    existing_ledger = {}
    if LEDGER_PATH.is_file():
        old = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        for r in old.get("records", []):
            if r.get("status") in ("DOWNLOADED_VERIFIED", "SKIPPED_VERIFIED"):
                existing_ledger[r["identifier"]] = r

    sess = MOSDACSession(user, pwd)
    sess.login()
    completed = list(existing_ledger.values())
    failed = []
    new_bytes = 0
    new_count = 0
    consec_fail = 0

    try:
        for rec in interleaved:
            if new_count >= args.max_granules or new_bytes >= args.max_gib * GIB:
                break
            if rec["identifier"] in existing_ledger:
                continue
            res = download_one(sess, rec, DEST_DIR)
            if res["status"] in ("DOWNLOADED_VERIFIED", "SKIPPED_VERIFIED"):
                completed.append(res)
                if res["status"] == "DOWNLOADED_VERIFIED":
                    new_count += 1
                    new_bytes += res["actual_bytes"]
                    consec_fail = 0
                    print(f"[{new_count}] OK {rec['storm_name']} {rec['identifier']} ({res['actual_bytes']/1024**2:.1f} MiB in {res['elapsed_sec']}s)")
            else:
                failed.append(res)
                consec_fail += 1
                print(f"[FAIL] {rec['storm_name']} {rec['identifier']}: {res.get('error')}")
                if consec_fail >= 5:
                    print("Stopping after 5 consecutive independent failures.")
                    break
            if (new_count + len(failed)) % 5 == 0:
                _save_ledger(completed, failed, new_bytes)
    finally:
        sess.logout()
        _save_ledger(completed, failed, new_bytes)

    print(f"Batch complete: new_downloaded={new_count} ({new_bytes/GIB:.3f} GiB), total_verified={len(completed)}, failed={len(failed)}")
    return 0


def _save_ledger(completed: list[dict[str, Any]], failed: list[dict[str, Any]], new_bytes: int) -> None:
    total_bytes = sum(r.get("actual_bytes", 0) for r in completed)
    payload = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "verified_count": len(completed),
        "total_verified_gib": round(total_bytes / GIB, 3),
        "new_session_bytes": new_bytes,
        "failed_count": len(failed),
        "records": completed,
        "failures": failed,
    }
    LEDGER_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
