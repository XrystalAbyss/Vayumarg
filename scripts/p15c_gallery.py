# -*- coding: utf-8 -*-
"""P1.5C Stage 5 - physically-labelled channel-comparison gallery."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

OUT = REPO / "reports/v3/p15c_derived"

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

manifest = [json.loads(line) for line in (OUT / "p15c_derived_manifest.jsonl").read_text(encoding="utf-8").splitlines()]
by_wind = sorted(manifest, key=lambda r: r["imd_wind_kt"])
picks = {
    "weak": by_wind[0],
    "moderate": by_wind[len(by_wind) // 2],
    "intense": by_wind[-1],
}
print("gallery picks:")
for k, v in picks.items():
    print(f"  {k:9s} {v['identifier']}  {v['imd_wind_kt']} kt  {v['acquisition_utc']}")

CHANNELS = ["TIR1", "WV", "MIR"]
VMIN, VMAX = 180.0, 320.0  # shared physical scale in K - no per-panel stretching

fig, axes = plt.subplots(3, 3, figsize=(13, 12), constrained_layout=True)
with h5py.File(OUT / "p15c_derived_channels.h5", "r") as h5:
    for row, (stage, rec) in enumerate(picks.items()):
        for col, ch in enumerate(CHANNELS):
            ax = axes[row, col]
            data = np.asarray(h5[f"channels/{ch}/{rec['gId']}"][()], dtype=float)
            im = ax.imshow(data, cmap="turbo", vmin=VMIN, vmax=VMAX, origin="upper")
            ax.set_title(f"{ch}  (K)", fontsize=10)
            ax.set_xticks([])
            ax.set_yticks([])
            if col == 0:
                ax.set_ylabel(
                    f"{stage}\n{rec['storm']} {rec['acquisition_utc'][:16]}\n"
                    f"IMD {rec['imd_wind_kt']:.0f} kt",
                    fontsize=9,
                )
cbar = fig.colorbar(im, ax=axes, shrink=0.6, pad=0.02)
cbar.set_label("Brightness temperature (K)  — shared 180–320 K scale", fontsize=10)
fig.suptitle(
    "P1.5C INSAT-3DR L1C four-channel crops (1000 km extent, 4 km grid)\n"
    "weak / moderate / intense stages",
    fontsize=12,
)
png = OUT / "p15c_channel_gallery.png"
fig.savefig(png, dpi=110)
print("wrote", png)
