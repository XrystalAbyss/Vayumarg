import sys
from pathlib import Path
import pandas as pd
import h5py

BASE_DIR = Path(__file__).resolve().parent.parent.parent
p_tcir = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"

with h5py.File(p_tcir, "r") as f:
    print("TCIR file root attrs:", dict(f.attrs))
    print("TCIR matrix attrs:", dict(f['matrix'].attrs))
    print("TCIR info attrs:", dict(f['info'].attrs))

df = pd.read_hdf(p_tcir, key="info")
print("\nDataFrame columns:", df.columns.tolist())
print(df.head(5))
print("\nAttributes/metadata in df if any:")
if hasattr(df, 'attrs'):
    print(df.attrs)
