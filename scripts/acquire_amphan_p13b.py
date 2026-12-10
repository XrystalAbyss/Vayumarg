"""P1.3B Authentic Acquisition Driver for Cyclone AMPHAN (2020) - Enhanced Resilience.

Strictly bounded to exactly 3 authorized ISRO MOSDAC INSAT-3DR L1B granules:
1. gId: 8352670 -> 3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5 (T-6h)
2. gId: 8353049 -> 3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5 (T-3h)
3. gId: 8354282 -> 3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5 (T+3h)

Existing local anchor (DO NOT RE-DOWNLOAD):
gId: 8353650 -> 3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5 (T0)

Budget Boundaries:
- Combined transfer cap: 1,300,000,000 bytes
- Per-file transfer cap:   450,000,000 bytes
- Maximum new granules: 3
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

# Force IPv4 socket resolution to eliminate hanging IPv6 SYN timeouts
import urllib3.util.connection as urllib_conn
urllib_conn.allowed_gai_family = lambda: socket.AF_INET

import h5py
import requests
from dotenv import load_dotenv

load_dotenv(".env.local")

TOKEN_URL = "https://mosdac.gov.in/download_api/gettoken"
DOWNLOAD_URL = "https://mosdac.gov.in/download_api/download"

MAX_COMBINED_BYTES = 1_300_000_000
MAX_PER_FILE_BYTES = 450_000_000

STAGING_DIR = Path("data/staging/satellite/mosdac_p13b")
RAW_DIR = Path("data/staging/satellite/mosdac_p13b")
STAGING_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)

AUTHORIZED_TARGETS = [
    {
        "role": "INPUT_T_MINUS_6H",
        "gid": "8352670",
        "filename": "3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5",
        "slot_utc": "2020-05-19T17:58:00Z",
        "platform": "INSAT-3DR",
        "dataset_id": "3RIMG_L1B_STD",
    },
    {
        "role": "INPUT_T_MINUS_3H",
        "gid": "8353049",
        "filename": "3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5",
        "slot_utc": "2020-05-19T20:58:00Z",
        "platform": "INSAT-3DR",
        "dataset_id": "3RIMG_L1B_STD",
    },
    {
        "role": "TARGET_T_PLUS_3H",
        "gid": "8354282",
        "filename": "3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5",
        "slot_utc": "2020-05-20T02:58:00Z",
        "platform": "INSAT-3DR",
        "dataset_id": "3RIMG_L1B_STD",
    },
]

FORBIDDEN_GIDS = {"8353650"}  # Existing local anchor must not be re-downloaded


class BudgetExceededError(RuntimeError):
    pass


class AcquisitionManager:
    def __init__(self):
        # Account for prior partial download bytes on disk in staging
        prior_part_bytes = 0
        for target in AUTHORIZED_TARGETS:
            pp = STAGING_DIR / f"{target['filename']}.part"
            if pp.is_file():
                prior_part_bytes += pp.stat().st_size

        self.cumulative_bytes_transferred = prior_part_bytes
        print(f"AcquisitionManager initialized: Prior transferred bytes on disk counted in budget = {prior_part_bytes:,} bytes")
        self.records: list[dict] = []
        self.token: str | None = None

    def get_token(self) -> str:
        user = os.getenv("MOSDAC_USERNAME")
        pwd = os.getenv("MOSDAC_PASSWORD")
        if not user or not pwd:
            raise ValueError("MOSDAC credentials missing in .env.local")
        for attempt in range(5):
            try:
                resp = requests.post(TOKEN_URL, json={"username": user, "password": pwd}, timeout=25)
                resp.raise_for_status()
                token = resp.json().get("access_token") or resp.json().get("token")
                if token:
                    self.token = token
                    return token
            except Exception as exc:
                print(f"Token request attempt {attempt + 1} failed: {exc}. Retrying...")
                time.sleep(2)
        raise ValueError("Failed to retrieve token from MOSDAC after 5 attempts.")

    def compute_sha256(self, path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(2 * 1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()

    def verify_hdf5(self, path: Path):
        with h5py.File(path, "r") as h5:
            req_channels = ["IMG_VIS", "IMG_SWIR", "IMG_MIR", "IMG_TIR1", "IMG_TIR2", "IMG_WV"]
            for ch in req_channels:
                if ch not in h5:
                    raise ValueError(f"Missing required imager channel: {ch}")
            req_luts = ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]
            for lut in req_luts:
                if lut not in h5:
                    raise ValueError(f"Missing required calibration temperature LUT: {lut}")
                arr = h5[lut][:]
                if not (150.0 <= arr.min() <= 220.0 and 290.0 <= arr.max() <= 380.0):
                    raise ValueError(f"Calibration LUT {lut} values out of bounds: min={arr.min()}, max={arr.max()}")

    def download_target(self, target: dict) -> dict:
        gid = target["gid"]
        fname = target["filename"]
        final_path = RAW_DIR / fname
        part_path = STAGING_DIR / f"{fname}.part"

        if gid in FORBIDDEN_GIDS:
            raise ValueError(f"Attempted to download forbidden/existing local anchor ID: {gid}")

        if final_path.is_file():
            sz = final_path.stat().st_size
            sha = self.compute_sha256(final_path)
            print(f"[{gid}] Already verified and present at {final_path} ({sz:,} bytes)")
            self.verify_hdf5(final_path)
            return {
                "gid": gid,
                "filename": fname,
                "path": str(final_path),
                "bytes_transferred": 0,
                "file_size": sz,
                "sha256": sha,
                "status": "ALREADY_PRESENT",
            }

        print(f"\n[{gid}] Starting acquisition: {fname} (Role: {target['role']})...")
        file_bytes_transferred = part_path.stat().st_size if part_path.is_file() else 0
        attempts = 0
        max_attempts = 100
        completed = False

        while attempts < max_attempts:
            attempts += 1
            current_part_size = part_path.stat().st_size if part_path.is_file() else 0

            headers = {
                "Authorization": f"Bearer {self.token}",
                "Range": f"bytes={current_part_size}-",
            }

            try:
                with requests.get(DOWNLOAD_URL, headers=headers, params={"id": gid}, stream=True, timeout=25) as r:
                    if r.status_code in (401, 403):
                        print(f"[{gid}] Token expired or unauthorized (status {r.status_code}). Refreshing token...")
                        self.get_token()
                        continue

                    if r.status_code not in (200, 206):
                        print(f"[{gid}] HTTP status {r.status_code}. Retrying in 3 seconds...")
                        time.sleep(3)
                        continue

                    total_expected = None
                    cr = r.headers.get("Content-Range")
                    if cr and "/" in cr:
                        try:
                            total_expected = int(cr.split("/")[-1])
                        except Exception:
                            pass
                    elif "Content-Length" in r.headers and current_part_size == 0:
                        try:
                            total_expected = int(r.headers["Content-Length"])
                        except Exception:
                            pass

                    if total_expected:
                        if total_expected > MAX_PER_FILE_BYTES:
                            raise BudgetExceededError(f"Content-Length {total_expected} exceeds per-file cap {MAX_PER_FILE_BYTES}")
                        if self.cumulative_bytes_transferred + (total_expected - current_part_size) > MAX_COMBINED_BYTES:
                            raise BudgetExceededError(f"Remaining download would exceed combined transfer cap {MAX_COMBINED_BYTES}")

                    mode = "ab" if current_part_size > 0 else "wb"
                    t0 = time.time()
                    session_bytes = 0
                    last_log = current_part_size

                    with open(part_path, mode) as f:
                        for chunk in r.iter_content(chunk_size=131072):
                            if not chunk:
                                continue
                            chunk_len = len(chunk)

                            # Enforce caps on every chunk
                            if file_bytes_transferred + chunk_len > MAX_PER_FILE_BYTES:
                                raise BudgetExceededError(f"File {fname} exceeded per-file cap of {MAX_PER_FILE_BYTES} bytes")
                            if self.cumulative_bytes_transferred + chunk_len > MAX_COMBINED_BYTES:
                                raise BudgetExceededError(f"Cumulative transfer exceeded combined cap of {MAX_COMBINED_BYTES} bytes")

                            f.write(chunk)
                            file_bytes_transferred += chunk_len
                            self.cumulative_bytes_transferred += chunk_len
                            session_bytes += chunk_len

                            cur_tot = current_part_size + session_bytes
                            if cur_tot - last_log >= 15 * 1024 * 1024 or (total_expected and cur_tot >= total_expected):
                                last_log = cur_tot
                                elapsed = max(0.1, time.time() - t0)
                                speed_mb = (session_bytes / (1024 * 1024)) / elapsed
                                pct = f" ({cur_tot / total_expected * 100:.1f}%)" if total_expected else ""
                                print(f"  [{gid}] {cur_tot / (1024*1024):.1f} MB{pct} | Speed: {speed_mb:.2f} MB/s | Cumulative: {self.cumulative_bytes_transferred / (1024*1024):.1f} MB")
                                sys.stdout.flush()

                final_part_size = part_path.stat().st_size
                if total_expected and final_part_size < total_expected:
                    print(f"[{gid}] Stream truncated: {final_part_size:,} < {total_expected:,}. Resuming from offset {final_part_size:,}...")
                    time.sleep(1)
                    continue

                completed = True
                break

            except (requests.exceptions.RequestException, ConnectionResetError) as exc:
                print(f"[{gid}] Network interruption ({type(exc).__name__}). Reconnecting...")
                time.sleep(2)

        if not completed:
            raise RuntimeError(f"[{gid}] Failed to complete download within {max_attempts} attempts.")

        # Atomic validation and finalization
        print(f"[{gid}] Verifying HDF5 structure on complete staging file...")
        self.verify_hdf5(part_path)
        sha = self.compute_sha256(part_path)
        final_sz = part_path.stat().st_size

        # Atomic move to final destination
        part_path.rename(final_path)
        print(f"[{gid}] Successfully finalized to {final_path}")
        print(f"  File Size : {final_sz:,} bytes")
        print(f"  SHA-256   : {sha}")
        print(f"  Bytes transferred for this file: {file_bytes_transferred:,}")
        print(f"  Total cumulative transferred so far: {self.cumulative_bytes_transferred:,} / {MAX_COMBINED_BYTES:,}")

        return {
            "gid": gid,
            "filename": fname,
            "path": str(final_path),
            "bytes_transferred": file_bytes_transferred,
            "file_size": final_sz,
            "sha256": sha,
            "status": "VERIFIED_ACQUIRED",
        }

    def run(self):
        print("=" * 70)
        print("VAYUMARG P1.3B: CONTROLLED MOSDAC ACQUISITION FOR CYCLONE AMPHAN")
        print(f"Max Granules     : {len(AUTHORIZED_TARGETS)}")
        print(f"Per-File Cap     : {MAX_PER_FILE_BYTES:,} bytes (450 MB)")
        print(f"Combined Cap     : {MAX_COMBINED_BYTES:,} bytes (1.3 GB)")
        print("=" * 70)

        self.get_token()
        print("Authenticated with MOSDAC download gateway.")

        for target in AUTHORIZED_TARGETS:
            res = self.download_target(target)
            self.records.append(res)
            # 5-second courtesy cooldown between granules
            time.sleep(5)

        print("\n" + "=" * 70)
        print("ACQUISITION COMPLETE")
        print(f"Total Cumulative Transferred: {self.cumulative_bytes_transferred:,} bytes ({(self.cumulative_bytes_transferred / (1024*1024)):.2f} MB)")
        print(f"Budget Remaining: {MAX_COMBINED_BYTES - self.cumulative_bytes_transferred:,} bytes")
        print("=" * 70)

        # Save manifest
        ledger_path = Path("data/manifests/p13b_amphan_acquisition_ledger.json")
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with open(ledger_path, "w") as f:
            json.dump({
                "milestone": "P1.3B",
                "cyclone": "AMPHAN",
                "execution_timestamp_utc": datetime.now(UTC).isoformat(),
                "cumulative_bytes_transferred": self.cumulative_bytes_transferred,
                "combined_cap_bytes": MAX_COMBINED_BYTES,
                "per_file_cap_bytes": MAX_PER_FILE_BYTES,
                "records": self.records,
            }, f, indent=2)
        print(f"Saved acquisition ledger to {ledger_path}")


if __name__ == "__main__":
    mgr = AcquisitionManager()
    mgr.run()
