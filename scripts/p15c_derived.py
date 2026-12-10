# -*- coding: utf-8 -*-
"""P1.5C Stage 5 - reproducible derived four-channel dataset + comparison gallery.

A0: TIR-1
A1: TIR-1 + WV
A2: TIR-1 + TIR-2 + WV
A3: TIR-1 + TIR-2 + WV + MIR

Physical brightness temperatures (K) are retained; no normalised model input is
written, so the original physical values are preserved by construction.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.insat_l1c import (  # noqa: E402
    FOUR_CHANNELS,
    brightness_temperature_k,
    crop_window,
    open_granule,
)

DEST = REPO / "data/raw/satellite/insat/p15b"
OUT = REPO / "reports/v3/p15c_derived"
OUT.mkdir(parents=True, exist_ok=True)

CROP_EXTENT_KM = 1000.0
SETS = {"A0": ["TIR1"], "A1": ["TIR1", "WV"], "A2": ["TIR1", "TIR2", "WV"], "A3": list(FOUR_CHANNELS)}


def main() -> int:
    quality = json.loads((REPO / "reports/v3/p15c_granule_quality_ledger.json").read_text(encoding="utf-8"))
    crops = {r["identifier"]: r for r in json.loads((REPO / "reports/v3/p15c_crop_provenance.json").read_text(encoding="utf-8"))}
    labels = {r["identifier"]: r for r in json.loads((REPO / "reports/v3/p15c_besttrack_labels.json").read_text(encoding="utf-8"))}
    verification = {r["identifier"]: r for r in json.loads((REPO / "reports/v3/p15b_verification.json").read_text(encoding="utf-8"))["rows"]}

    usable = [r for r in quality if r["status"] == "VALID_FOUR_CHANNEL_LABELED"]
    manifest = []
    with h5py.File(OUT / "p15c_derived_channels.h5", "w") as h5:
        for spec in ("A0", "A1", "A2", "A3"):
            h5.create_group(spec)
        for row in usable:
            name = row["identifier"]
            g = open_granule(DEST / name)
            lat, lon = g.latlon()
            cw = crops[name]
            r0, r1 = cw["row_slice"]
            c0, c1 = cw["col_slice"]
            with h5py.File(DEST / name, "r") as src:
                stacks = {}
                for ch in FOUR_CHANNELS:
                    bt = brightness_temperature_k(src, ch)[r0:r1, c0:c1]
                    bt = np.where(np.isfinite(bt), bt, np.nan).astype(np.float32)
                    stacks[ch] = bt
                    h5.create_dataset(f"channels/{ch}/{row['gId']}", data=bt, compression="gzip", shuffle=True)
            for spec, chans in SETS.items():
                h5.create_dataset(
                    f"{spec}/{row['gId']}",
                    data=np.stack([stacks[c] for c in chans]).astype(np.float32),
                    compression="gzip",
                    shuffle=True,
                )
            imd = labels[name]["imd"]
            manifest.append(
                {
                    "identifier": name,
                    "gId": row["gId"],
                    "storm": row["storm"],
                    "acquisition_utc": row["acquisition_utc"],
                    "source_sha256": verification[name]["sha256"],
                    "product_code": "3RIMG_L1C_SGP",
                    "calibration_version": "L1C_V01R00 LUT (direct DN indexing)",
                    "geolocation": "spherical Mercator, lon0=75, R=6378137",
                    "crop_center_lat": cw["actual_center_lat"],
                    "crop_center_lon": cw["actual_center_lon"],
                    "crop_extent_km": cw["extent_km_actual"],
                    "crop_shape": cw["shape"],
                    "channels": {c: "brightness_temperature_K" for c in FOUR_CHANNELS},
                    "channel_quality": {
                        c: {
                            "valid_fraction": row["crop_valid_fraction"],
                        }
                        for c in FOUR_CHANNELS
                    },
                    "label_status": "IMD_RSMC_3MIN_DIRECT",
                    "imd_wind_kt": imd["wind_kt"],
                    "imd_valid_utc": imd["valid_utc"],
                    "imd_dt_seconds": imd["dt_seconds"],
                }
            )
        h5.attrs["description"] = "P1.5C derived INSAT-3DR L1C brightness-temperature crops"
        h5.attrs["crop_extent_km"] = CROP_EXTENT_KM
        h5.attrs["units"] = "K"

    with open(OUT / "p15c_derived_manifest.jsonl", "w", encoding="utf-8") as f:
        for rec in manifest:
            f.write(json.dumps(rec) + "\n")

    print(f"wrote {OUT / 'p15c_derived_channels.h5'}")
    print(f"wrote {OUT / 'p15c_derived_manifest.jsonl'} ({len(manifest)} observations)")
    print("A0/A1/A2/A3 shapes:", {k: list(v) for k, v in SETS.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
