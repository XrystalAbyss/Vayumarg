"""Phase 0 Forensics & Verification Script for P1.3C.

Addresses:
- Issue A: Verify SHA-256 digests and check for any hex string discrepancies.
- Issue B: Investigate existing AMPHAN anchor identity conflict (302,500,294 vs 327,143,194 bytes).
- Issue C: Analyze temperature LUT monotonicity and polarity across all 4 AMPHAN granules.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import h5py
import numpy as np

FILES_TO_CHECK = [
    "data/staging/satellite/mosdac_p13b/3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5",
    "data/staging/satellite/mosdac_p13b/3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5",
    "data/raw/satellite/insat_real/3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5",
    "data/staging/satellite/mosdac_p13b/3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5",
    "data/processed/satellite/crops/AMPHAN_20200519_1758_MULTICHANNEL.h5",
    "data/processed/satellite/crops/AMPHAN_20200519_2058_MULTICHANNEL.h5",
    "data/processed/satellite/crops/AMPHAN_20200519_2358_MULTICHANNEL.h5",
    "data/processed/satellite/crops/AMPHAN_20200520_0258_MULTICHANNEL.h5",
    "data/processed/satellite/crops/AMPHAN_20200520_0258_EARTH_FIXED_MULTICHANNEL.h5",
    "data/processed/satellite/crops/AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5",
    "data/derived/amphan_convlstm_t3_input.npy",
    "data/derived/amphan_observed_target_t3_gt.npy",
    "data/derived/amphan_observed_target_t3_earth_fixed_gt.npy",
]

def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(2 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

print("=" * 80)
print("ISSUE A: ACTUAL DISK ARTIFACT CHECKSUMS")
print("=" * 80)
results = {}
for fp in FILES_TO_CHECK:
    p = Path(fp)
    if not p.is_file():
        print(f"MISSING: {fp}")
        continue
    sz = p.stat().st_size
    sha = compute_sha256(p)
    is_valid_hex64 = (len(sha) == 64) and all(c in "0123456789abcdef" for c in sha)
    print(f"File: {p.name}")
    print(f"  Path    : {p}")
    print(f"  Size    : {sz:,} bytes")
    print(f"  SHA-256 : {sha}")
    print(f"  ValidHex: {is_valid_hex64}")
    results[p.name] = {"path": str(p), "size": sz, "sha256": sha, "valid": is_valid_hex64}

# Inspect manifest entries
print("\n" + "=" * 80)
print("INSPECTING P1.3B MANIFESTS & REPORTS FOR ISSUE A")
print("=" * 80)
for manifest_name in ["p13b_amphan_acquisition_ledger.json", "p13b_amphan_crop_manifest.json", "p13b_amphan_hdf5_audit.json", "p13b_amphan_sequence_manifest.json"]:
    mp = Path("data/manifests") / manifest_name
    if mp.is_file():
        with open(mp) as f:
            content = json.load(f)
        print(f"\nManifest: {manifest_name}")
        txt = json.dumps(content)
        # Check if 3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5 or AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5 exist in it
        if "3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5" in txt:
            print("  Found 3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5 in manifest")
        if "AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5" in txt:
            print("  Found AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5 in manifest")
