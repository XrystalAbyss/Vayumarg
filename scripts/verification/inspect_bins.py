import json
from pathlib import Path

print("=== SEARCHING BIN DEFINITIONS IN SRC ===")
for p in Path("src").rglob("*.py"):
    txt = p.read_text(encoding="utf-8")
    for line in txt.splitlines():
        if any(w in line.lower() for w in ["bin 0", "bin 1", "bin 2", "bin 3", "bin 4", "bin 5", "category_edges", "bin_edges", "intensity_bins"]):
            print(f"{p.name}: {line.strip()}")

print("\n=== SEARCHING MANIFESTS FOR BINS ===")
for p in Path("data/manifests").glob("*.json"):
    txt = p.read_text(encoding="utf-8")
    if "bin" in txt.lower():
        print(f"Manifest {p.name}")
