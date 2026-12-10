"""P1.2B BIPARJOY Temporal Pair Acquisition Driver.

Acquires two authorized historical MOSDAC granules:
1. gId 11787480: 3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5 (2023-06-12 17:58 UTC)
2. gId 11788602: 3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5 (2023-06-12 20:58 UTC)

Together with existing 3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5, these form
the first genuine 3-hour authentic temporal sequence for Cyclone BIPARJOY.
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

load_dotenv()

TOKEN_URL = "https://mosdac.gov.in/download_api/gettoken"
DOWNLOAD_URL = "https://mosdac.gov.in/download_api/download"
STAGING_DIR = Path("data/staging/satellite/mosdac_p12b")
STAGING_DIR.mkdir(parents=True, exist_ok=True)

TARGETS = [
    {
        "name": "BIPARJOY_1758",
        "gid": "11787480",
        "filename": "3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5",
        "timestamp_utc": "2023-06-12T17:58:00Z",
        "expected_size": 294490783,
    },
    {
        "name": "BIPARJOY_2058",
        "gid": "11788602",
        "filename": "3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5",
        "timestamp_utc": "2023-06-12T20:58:00Z",
        "expected_size": 297072551,  # Approx 283 MB
    },
]


def get_token() -> str:
    user = os.getenv("MOSDAC_USERNAME")
    pwd = os.getenv("MOSDAC_PASSWORD")
    if not user or not pwd:
        raise ValueError("MOSDAC_USERNAME and MOSDAC_PASSWORD environment variables must be set.")
    resp = requests.post(TOKEN_URL, json={"username": user, "password": pwd}, timeout=25)
    resp.raise_for_status()
    token = resp.json().get("access_token")
    if not token:
        raise ValueError("Failed to retrieve MOSDAC access token.")
    return token


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def download_target(target: dict, token: str) -> tuple[str, Path, int, str]:
    gid = target["gid"]
    fname = target["filename"]
    final_path = STAGING_DIR / fname
    part_path = STAGING_DIR / f"{fname}.part"

    if final_path.is_file():
        sz = final_path.stat().st_size
        sha = compute_sha256(final_path)
        print(f"[{target['name']}] File already complete on disk: {final_path} ({sz:,} bytes, sha256={sha[:16]}...)")
        return token, final_path, sz, sha

    print(f"\n[{target['name']}] Initiating download for gId={gid} ({fname})...")

    attempts = 0
    max_attempts = 15

    while attempts < max_attempts:
        attempts += 1
        current_size = part_path.stat().st_size if part_path.is_file() else 0

        headers = {
            "Authorization": f"Bearer {token}",
            "Range": f"bytes={current_size}-",
        }
        if current_size > 0:
            print(f"[{target['name']}] Attempt {attempts}: Resuming from offset {current_size:,} bytes...")
        else:
            print(f"[{target['name']}] Attempt {attempts}: Starting stream from offset 0...")
        sys.stdout.flush()

        try:
            with requests.get(DOWNLOAD_URL, headers=headers, params={"id": gid}, stream=True, timeout=30) as r:
                if r.status_code == 401:
                    print(f"[{target['name']}] Token expired. Refreshing token...")
                    token = get_token()
                    continue

                if r.status_code not in (200, 206):
                    print(f"[{target['name']}] HTTP {r.status_code}. Retrying in 5s...")
                    time.sleep(5)
                    continue

                # Total content length from Content-Range or Content-Length
                total_expected = None
                cr = r.headers.get("Content-Range")
                if cr and "/" in cr:
                    try:
                        total_expected = int(cr.split("/")[-1])
                    except Exception:
                        pass

                mode = "ab" if current_size > 0 else "wb"
                t0 = time.time()
                downloaded_session = 0
                last_print = 0

                with open(part_path, mode) as f:
                    for chunk in r.iter_content(chunk_size=65536):
                        if chunk:
                            f.write(chunk)
                            downloaded_session += len(chunk)
                            cur_tot = current_size + downloaded_session
                            if cur_tot - last_print >= 5 * 1024 * 1024:
                                last_print = cur_tot
                                elapsed = max(0.1, time.time() - t0)
                                speed_mb = (downloaded_session / (1024 * 1024)) / elapsed
                                pct_str = f" ({cur_tot / total_expected * 100:.1f}%)" if total_expected else ""
                                print(f"  [{target['name']}] {cur_tot / (1024 * 1024):.1f} MB{pct_str} | Speed: {speed_mb:.2f} MB/s")
                                sys.stdout.flush()

            # Check if download finished
            final_size = part_path.stat().st_size
            if total_expected and final_size < total_expected:
                print(f"[{target['name']}] Stream truncated: {final_size:,} < {total_expected:,}. Re-establishing stream...")
                time.sleep(2)
                continue
            break

        except (requests.exceptions.RequestException, ConnectionResetError) as e:
            print(f"[{target['name']}] Network interruption: {e}. Reconnecting in 3s...")
            time.sleep(3)

    # Move part to final
    part_path.rename(final_path)
    final_size = final_path.stat().st_size
    final_sha = compute_sha256(final_path)
    print(f"[{target['name']}] Download Complete! Size={final_size:,} bytes | SHA-256={final_sha}")

    # Validate HDF5
    with h5py.File(final_path, "r") as h5:
        print(f"[{target['name']}] HDF5 Integrity Verified! Datasets: {len(h5.keys())}")
        for lut in ["IMG_TIR1_TEMP", "IMG_TIR2_TEMP", "IMG_WV_TEMP", "IMG_MIR_TEMP"]:
            arr = h5[lut][:]
            print(f"  LUT {lut}: min={arr.min():.2f}K, max={arr.max():.2f}K, shape={arr.shape}")

    return token, final_path, final_size, final_sha


def main():
    print("=" * 70)
    print("VAYUMARG P1.2B: BIPARJOY AUTHENTIC TEMPORAL PAIR ACQUISITION")
    print("=" * 70)
    token = get_token()
    print("Authenticated with MOSDAC download gateway successfully.")

    results = []
    for target in TARGETS:
        token, path, sz, sha = download_target(target, token)
        results.append({
            "target": target["name"],
            "gid": target["gid"],
            "filename": target["filename"],
            "timestamp_utc": target["timestamp_utc"],
            "path": str(path),
            "size_bytes": sz,
            "sha256": sha,
        })

    print("\n" + "=" * 70)
    print("ACQUISITION SUMMARY:")
    for r in results:
        print(f"  {r['target']}: {r['filename']} ({r['size_bytes']:,} bytes, SHA-256={r['sha256']})")
    print("=" * 70)


if __name__ == "__main__":
    main()
