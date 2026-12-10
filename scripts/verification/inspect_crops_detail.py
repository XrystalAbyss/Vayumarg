import os
import glob
import h5py

crops_dir = str(Path(__file__).resolve().parent.parent.parent / "data" / "processed" / "satellite" / "crops")
files = glob.glob(os.path.join(crops_dir, "*.h5"))
print(f"Found {len(files)} crop files in {crops_dir}:")
for f in sorted(files):
    name = os.path.basename(f)
    try:
        with h5py.File(f, "r") as h5:
            keys = list(h5.keys())
            attrs = {k: str(h5.attrs[k]) for k in h5.attrs.keys()}
            shapes = {k: h5[k].shape for k in keys if hasattr(h5[k], "shape")}
            storm = attrs.get("cyclone_name", attrs.get("storm_id", attrs.get("storm_name", "UNKNOWN")))
            sid = attrs.get("canonical_sid", attrs.get("storm_sid", attrs.get("sid", "?")))
            timestamp = attrs.get("timestamp_utc", attrs.get("observation_time", "?"))
            print(f"  {name}:")
            print(f"    storm={storm}, sid={sid}, ts={timestamp}")
            print(f"    keys={keys}")
            print(f"    shapes={shapes}")
            for k in keys:
                if hasattr(h5[k], "shape") and len(h5[k].shape) >= 2:
                    d = h5[k][:]
                    print(f"      {k}: dtype={d.dtype}, min={d.min():.2f}, max={d.max():.2f}")
    except Exception as e:
        print(f"  {name}: Error {e}")
