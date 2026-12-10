import sys
from pathlib import Path
import h5py

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Check INSAT crop
p_insat = BASE_DIR / "data/processed/satellite/crops/BIPARJOY_20230612_1758_MULTICHANNEL.h5"
with h5py.File(p_insat, "r") as f:
    print(f"INSAT crop {p_insat.name}:")
    def walk(name, obj):
        if isinstance(obj, h5py.Dataset):
            print(f"  dataset: {name}, shape: {obj.shape}, dtype: {obj.dtype}")
        elif isinstance(obj, h5py.Group):
            print(f"  group: {name}")
    f.visititems(walk)
    for k, v in f.attrs.items():
        print(f"  attr: {k} = {v}")

# Check TCIR HDF5
p_tcir = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
with h5py.File(p_tcir, "r") as f:
    print(f"\nTCIR HDF5 {p_tcir.name}:")
    print("Keys in root:", list(f.keys()))
    for k in list(f.keys())[:3]:
        ds = f[k]
        print(f"  key: {k}, type: {type(ds)}")
        if isinstance(ds, h5py.Dataset):
            print(f"    shape: {ds.shape}, dtype: {ds.dtype}")
        elif isinstance(ds, h5py.Group):
            print(f"    subkeys: {list(ds.keys())}")
    for k, v in f.attrs.items():
        print(f"  attr: {k} = {v}")
