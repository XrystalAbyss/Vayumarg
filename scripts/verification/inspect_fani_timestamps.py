import sys
from pathlib import Path
import json

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from scripts.ml.verify_hybrid_empirical_evidence import (
    load_ibtracs_storms, extract_sliding_windows, split_storm_disjoint
)

csv_path = PROJECT_ROOT / "data/raw/ibtracs_ni_v04r01.csv"
storms = load_ibtracs_storms(csv_path, min_year=1980)
train_storms, val_storms, test_storms = split_storm_disjoint(storms, seed=42)

fani_sid = "2019116N02090"
fani_storm = test_storms[fani_sid]
fani_windows = extract_sliding_windows({fani_sid: fani_storm})

# Let's inspect selected window
selected_window = None
for w in fani_windows:
    lat, lon = w["origin_lat"], w["origin_lon"]
    if 14.0 <= lat <= 18.0 and 84.0 <= lon <= 87.0:
        selected_window = w
        break

print(f"Selected Window Keys: {list(selected_window.keys())}")
print(f"Origin lat, lon: {selected_window['origin_lat']}, {selected_window['origin_lon']}")
print(f"Origin timestamp index in fixes...")

fix0 = fani_storm['fixes'][0]
print("TrackFix fields/attributes:", [a for a in dir(fix0) if not a.startswith('_')])

# find matching fix for origin
for idx, fix in enumerate(fani_storm['fixes']):
    lat = getattr(fix, 'lat', None) or fix.get('lat', None) if isinstance(fix, dict) else fix.lat
    lon = getattr(fix, 'lon', None) or fix.get('lon', None) if isinstance(fix, dict) else fix.lon
    if abs(lat - selected_window['origin_lat']) < 1e-4 and abs(lon - selected_window['origin_lon']) < 1e-4:
        origin_idx = idx
        break

print(f"Origin Fix Index: {origin_idx}")
for f in fani_storm['fixes'][max(0, origin_idx-7):origin_idx+5]:
    # print all fields
    attrs = {a: getattr(f, a) for a in ['time', 'iso_time', 'lat', 'lon', 'wind_kt', 'pressure_hpa'] if hasattr(f, a)}
    print(attrs)
