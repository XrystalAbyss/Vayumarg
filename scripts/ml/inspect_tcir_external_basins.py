import sys
from pathlib import Path
import json
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.tcir_dataset import TCIRMultispectralDataset

HDF5_PATH = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
ds = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
df = ds.metadata_df

print("Columns in metadata_df:", df.columns.tolist())
region_col = "basin" if "basin" in df.columns else "region"
print(f"Regions/Basins in dataset: {df[region_col].value_counts().to_dict()}")

# Check Southern Hemisphere (SH) and Central Pacific (CPAC)
for reg in df[region_col].unique():
    sub = df[df[region_col] == reg]
    vmax = sub["vmax"].dropna().values.astype(float)
    storms = sub["sid"].unique()
    print(f"\nRegion: {reg}")
    print(f"  Total frames: {len(sub)}, Unique storms: {len(storms)}")
    print(f"  Vmax min: {vmax.min():.1f}, max: {vmax.max():.1f}, mean: {vmax.mean():.1f}, median: {np.median(vmax):.1f}")
    print(f"  Frames >= 65 kt: {np.sum(vmax >= 65)} ({np.sum(vmax >= 65)/len(vmax)*100:.1f}%)")
    print(f"  Frames >= 90 kt: {np.sum(vmax >= 90)} ({np.sum(vmax >= 90)/len(vmax)*100:.1f}%)")
    print(f"  Frames >= 115 kt: {np.sum(vmax >= 115)} ({np.sum(vmax >= 115)/len(vmax)*100:.1f}%)")
