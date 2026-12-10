import sys
from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Let's inspect the crops metadata
crop_dir = BASE_DIR / "data/processed/satellite/crops"
for h5_file in sorted(crop_dir.glob("*.h5")):
    import h5py
    with h5py.File(h5_file, "r") as f:
        attrs = dict(f.attrs)
        print(f"FILE: {h5_file.name}")
        for k, v in attrs.items():
            print(f"  {k}: {v}")
        print("-" * 40)
