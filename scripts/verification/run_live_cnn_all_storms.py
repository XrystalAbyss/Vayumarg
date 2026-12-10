import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from vayumarg.ml.vision.inference import SatelliteInferenceEngine

bin_names = [
    "Bin 0 (<28 kt)",
    "Bin 1 (28-33 kt)",
    "Bin 2 (34-47 kt)",
    "Bin 3 (48-63 kt)",
    "Bin 4 (64-89 kt)",
    "Bin 5 (>=90 kt)",
]

def get_source_wind_bin(w: float) -> tuple[int, str]:
    if w is None or w < 0:
        return -1, "Invalid"
    if w < 28.0:
        return 0, bin_names[0]
    elif w < 34.0:
        return 1, bin_names[1]
    elif w < 48.0:
        return 2, bin_names[2]
    elif w < 64.0:
        return 3, bin_names[3]
    elif w < 90.0:
        return 4, bin_names[4]
    else:
        return 5, bin_names[5]

engine = SatelliteInferenceEngine()
storms = ["BIPARJOY", "AMPHAN", "REMAL", "FANI", "DANA"]

print(f"{'Storm':<10} | {'Reg Wind (kt)':<14} | {'Reg Bin':<18} | {'Cls Bin':<18} | {'Agree?':<8} | {'Status'}")
print("-" * 85)

for storm in storms:
    try:
        res = engine.evaluate_insat_crop(storm, channel="TIR-1")
        w = res["predicted_max_sustained_wind_knots"]
        cls_idx = res["predicted_category_index"]
        cls_name = bin_names[cls_idx] if 0 <= cls_idx < len(bin_names) else f"Bin {cls_idx}"
        reg_idx, reg_name = get_source_wind_bin(w)
        agree = (reg_idx == cls_idx)
        print(f"{storm:<10} | {w:<14.2f} | {reg_name:<18} | {cls_name:<18} | {str(agree):<8} | SUCCESS")
    except Exception as e:
        print(f"{storm:<10} | {'N/A':<14} | {'N/A':<18} | {'N/A':<18} | {'N/A':<8} | ERROR: {e}")
