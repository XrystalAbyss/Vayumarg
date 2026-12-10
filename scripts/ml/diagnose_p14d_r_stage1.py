import hashlib
import os
import sys
from pathlib import Path
import torch

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

p0 = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_corrected.pt"
p1 = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_corrected.pt"

for p in [p0, p1]:
    if not p.exists():
        print(f"NOT FOUND: {p}")
        continue
    with open(p, "rb") as f:
        data = f.read()
    h = hashlib.sha256(data).hexdigest()
    sz = os.path.getsize(p)
    print(f"FILE: {p}")
    print(f"SIZE: {sz}")
    print(f"SHA256: {h}")
    is_valid_hex = len(h) == 64 and all(c in "0123456789abcdef" for c in h)
    print(f"VALID_64_HEX: {is_valid_hex}")
    
    ckpt = torch.load(p, map_location="cpu", weights_only=False)
    print(f"KEYS: {list(ckpt.keys())}")
    for k in ckpt:
        if k != "state_dict":
            print(f"  {k}: {ckpt[k]}")
    if "state_dict" in ckpt:
        param_count = sum(v.numel() for v in ckpt["state_dict"].values())
        print(f"  param_count: {param_count}")
    print("=" * 60)
