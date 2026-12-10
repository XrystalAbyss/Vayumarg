import hashlib
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

candidates = {
    "satellite_cnn_candidate_t0_corrected.pt": BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_corrected.pt",
    "satellite_cnn_candidate_t1_corrected.pt": BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_corrected.pt",
    "satellite_cnn_best.pt": BASE_DIR / "models/vayumarg/vision/satellite_cnn_best.pt",
    "satellite_convlstm_best.pt": BASE_DIR / "models/vayumarg/vision/satellite_convlstm_best.pt",
}

results = {}
for name, p in candidates.items():
    if not p.is_file():
        raise FileNotFoundError(f"Missing checkpoint file: {p}")
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    digest = h.hexdigest().lower()
    sz = p.stat().st_size
    is_valid = bool(HEX64_RE.match(digest))
    assert is_valid, f"Invalid hex digest: {digest}"
    results[name] = {
        "path": str(p),
        "size_bytes": sz,
        "sha256": digest,
        "is_valid_64_hex": is_valid,
    }
    print(f"{name:42s}: {digest} ({sz} bytes, valid_64_hex={is_valid})")

out_file = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_verified_checkpoint_hashes.json"
with open(out_file, "w") as f:
    json.dump(results, f, indent=2)

print(f"\nSaved verified hashes to {out_file}")
