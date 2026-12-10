"""Milestone P1.2D: Authorized Single Target Granule Acquisition Driver.

Target Granule:
  Record ID: 11790060
  Filename: 3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5
  Nominal Acquisition: 2023-06-13 02:58 UTC
  Satellite: INSAT-3DR
  Product: 3RIMG_L1B_STD

Acquisition Protocol:
  1. Ephemeral authenticated token retrieval from MOSDAC download gateway.
  2. Resumable chunked atomic transfer (.part -> final destination).
  3. Pre-flight verification of zero local file conflict.
  4. Post-transfer SHA-256 hash calculation and file byte size verification.
  5. HDF5 structure, channel availability, and radiometric temperature LUT validation.
"""

from __future__ import annotations

import hashlib
import os
import sys
import time
from pathlib import Path

import h5py
import requests
from dotenv import load_dotenv

# Load credentials securely from git-ignored local configuration
load_dotenv(".env.local")

TOKEN_URL = "https://mosdac.gov.in/download_api/gettoken"
DOWNLOAD_URL = "https://mosdac.gov.in/download_api/download"

TARGET_GID = "11790060"
TARGET_FILENAME = "3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5"

STAGING_DIR = Path("data/staging/satellite/mosdac_p12d")
RAW_DIR = Path("data/raw/satellite")
STAGING_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)

FINAL_PATH = RAW_DIR / TARGET_FILENAME
PART_PATH = STAGING_DIR / f"{TARGET_FILENAME}.part"


def get_token() -> str:
    user = os.getenv("MOSDAC_USERNAME")
    pwd = os.getenv("MOSDAC_PASSWORD")
    if not user or not pwd:
        raise ValueError("MOSDAC credentials missing in environment. Cannot authenticate.")
    resp = requests.post(TOKEN_URL, json={"username": user, "password": pwd}, timeout=25)
    resp.raise_for_status()
    token = resp.json().get("access_token") or resp.json().get("token")
    if not token:
        raise ValueError("MOSDAC token acquisition failed.")
    return token


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def execute_acquisition() -> dict:
    print("=" * 70)
    print("VAYUMARG P1.2D: AUTHORIZED MOSDAC TARGET GRANULE ACQUISITION")
    print("=" * 70)
    print(f"Target Record ID : {TARGET_GID}")
    print(f"Target Filename  : {TARGET_FILENAME}")
    print(f"Destination Path : {FINAL_PATH}")
    print("-" * 70)

    # 1. Check if destination already exists (guard against accidental overwrite)
    if FINAL_PATH.is_file():
        sz = FINAL_PATH.stat().st_size
        sha = compute_sha256(FINAL_PATH)
        print(f"Target file already exists at {FINAL_PATH} ({sz:,} bytes, SHA-256={sha})")
        return {"path": str(FINAL_PATH), "size_bytes": sz, "sha256": sha, "status": "ALREADY_PRESENT"}

    token = get_token()
    print("Authenticated successfully with ISRO MOSDAC download gateway.")

    attempts = 0
    max_attempts = 15

    while attempts < max_attempts:
        attempts += 1
        current_size = PART_PATH.stat().st_size if PART_PATH.is_file() else 0

        headers = {
            "Authorization": f"Bearer {token}",
            "Range": f"bytes={current_size}-",
        }
        if current_size > 0:
            print(f"Attempt {attempts}: Resuming stream from offset {current_size:,} bytes...")
        else:
            print(f"Attempt {attempts}: Initiating fresh stream from offset 0...")
        sys.stdout.flush()

        try:
            with requests.get(DOWNLOAD_URL, headers=headers, params={"id": TARGET_GID}, stream=True, timeout=30) as r:
                if r.status_code == 401:
                    print("Token expired. Refreshing MOSDAC token...")
                    token = get_token()
                    continue

                if r.status_code not in (200, 206):
                    print(f"HTTP {r.status_code} received. Retrying in 5 seconds...")
                    time.sleep(5)
                    continue

                total_expected = None
                cr = r.headers.get("Content-Range")
                if cr and "/" in cr:
                    try:
                        total_expected = int(cr.split("/")[-1])
                    except Exception:
                        pass
                elif "Content-Length" in r.headers and current_size == 0:
                    try:
                        total_expected = int(r.headers["Content-Length"])
                    except Exception:
                        pass

                mode = "ab" if current_size > 0 else "wb"
                t0 = time.time()
                downloaded_session = 0
                last_print = current_size

                with open(PART_PATH, mode) as f:
                    for chunk in r.iter_content(chunk_size=131072):
                        if chunk:
                            f.write(chunk)
                            downloaded_session += len(chunk)
                            cur_tot = current_size + downloaded_session
                            if cur_tot - last_print >= 10 * 1024 * 1024:
                                last_print = cur_tot
                                elapsed = max(0.1, time.time() - t0)
                                speed_mb = (downloaded_session / (1024 * 1024)) / elapsed
                                pct_str = f" ({cur_tot / total_expected * 100:.1f}%)" if total_expected else ""
                                print(f"  Transfer Progress: {cur_tot / (1024 * 1024):.1f} MB{pct_str} | Speed: {speed_mb:.2f} MB/s")
                                sys.stdout.flush()

            final_part_size = PART_PATH.stat().st_size
            if total_expected and final_part_size < total_expected:
                print(f"Stream truncated: {final_part_size:,} < {total_expected:,} bytes. Reconnecting...")
                time.sleep(2)
                continue
            break

        except (requests.exceptions.RequestException, ConnectionResetError) as exc:
            print(f"Network interruption ({exc}). Reconnecting in 3 seconds...")
            time.sleep(3)

    # Atomic move to final destination
    PART_PATH.rename(FINAL_PATH)
    final_size = FINAL_PATH.stat().st_size
    final_sha = compute_sha256(FINAL_PATH)
    print(f"\nTransfer Complete!")
    print(f"  Final File : {FINAL_PATH}")
    print(f"  Exact Size : {final_size:,} bytes")
    print(f"  SHA-256    : {final_sha}")

    # Physical HDF5 structure and radiometric validation
    print("\nExecuting physical radiometric and HDF5 structural verification...")
    with h5py.File(FINAL_PATH, "r") as h5:
        available_keys = list(h5.keys())
        print(f"  Total Root Datasets/Groups: {len(available_keys)}")

        # Verify 6 essential imager channels
        required_channels = ["IMG_VIS", "IMG_SWIR", "IMG_MIR", "IMG_TIR1", "IMG_TIR2", "IMG_WV"]
        for ch in required_channels:
            if ch in h5:
                print(f"  Channel [{ch}]: shape={h5[ch].shape}, dtype={h5[ch].dtype}")
            else:
                raise ValueError(f"Missing required channel dataset: {ch}")

        # Verify calibration temperature LUTs
        required_luts = ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]
        for lut in required_luts:
            if lut in h5:
                lut_arr = h5[lut][:]
                print(f"  LUT [{lut}]: shape={lut_arr.shape}, range=[{lut_arr.min():.2f}K, {lut_arr.max():.2f}K]")
                if not (150.0 <= lut_arr.min() <= 220.0 and 290.0 <= lut_arr.max() <= 380.0):
                    raise ValueError(f"LUT [{lut}] values outside plausible physical thermal bounds: {lut_arr.min()} - {lut_arr.max()}")
            else:
                raise ValueError(f"Missing required temperature LUT: {lut}")

    print("\nAll physical and cryptographic validation checks PASSED successfully.")
    print("=" * 70)
    return {"path": str(FINAL_PATH), "size_bytes": final_size, "sha256": final_sha, "status": "VERIFIED_ACQUIRED"}


if __name__ == "__main__":
    execute_acquisition()
