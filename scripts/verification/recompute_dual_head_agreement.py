import json
from pathlib import Path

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

# Load manifest
manifest_path = Path("data/manifests/p13e_module_a_benchmark_manifest.json")
with open(manifest_path, "r", encoding="utf-8") as f:
    manifest = json.load(f)

obs = manifest.get("detailed_observations", [])
print(f"Total observations in manifest: {len(obs)}")

results = []
for row in obs:
    case_id = row.get("case_id")
    storm_name = row.get("storm_name")
    utc = row.get("observation_timestamp_utc")
    reg_w = row.get("predicted_native_wind_kt")
    cls_idx = row.get("predicted_category_index")
    
    reg_idx, reg_name = get_source_wind_bin(reg_w)
    cls_name = bin_names[cls_idx] if 0 <= cls_idx < len(bin_names) else f"Bin {cls_idx}"
    
    agree = (reg_idx == cls_idx)
    
    results.append({
        "case_id": case_id,
        "storm_name": storm_name,
        "utc": utc,
        "regression_kt": reg_w,
        "regression_bin_idx": reg_idx,
        "regression_bin_name": reg_name,
        "classification_bin_idx": cls_idx,
        "classification_bin_name": cls_name,
        "heads_agree": agree
    })
    print(f"[{case_id}] Reg={reg_w} kt -> {reg_name} | Cls -> {cls_name} | Agree={agree}")

# Let's also check Dana
# In DANA, what were the outputs?
for r in results:
    if "DANA" in r["case_id"]:
        print(f"DANA check: {r}")
