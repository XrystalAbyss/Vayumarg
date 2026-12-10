import hashlib
import json
import re
import sys
from pathlib import Path
import torch

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

p0 = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_corrected.pt"
p1 = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_corrected.pt"

HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")

results = {}

for name, p in [("T0_CORRECTED", p0), ("T1_CORRECTED", p1)]:
    with open(p, "rb") as f:
        data = f.read()
    h = hashlib.sha256(data).hexdigest()
    sz = len(data)
    ckpt = torch.load(p, map_location="cpu", weights_only=False)
    
    # model architecture
    from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
    channels = ckpt.get("channels", ["IR1"])
    ablation_id = ckpt.get("ablation_id", "A0" if len(channels) == 1 else "A1")
    model = MultispectralCycloneCNN(ablation_id=ablation_id, pretrained_backbone=ckpt.get("pretrained_backbone", True))
    # count parameters
    total_params = sum(p_param.numel() for p_param in model.parameters())
    trainable_params = sum(p_param.numel() for p_param in model.parameters() if p_param.requires_grad)
    
    # manifest hashes
    split_manifest = BASE_DIR / "data/processed/satellite/tcir_splits/split_manifest.json"
    split_hash = hashlib.sha256(split_manifest.read_bytes()).hexdigest() if split_manifest.exists() else "MISSING"
    
    eval_manifest = BASE_DIR / "reports/v3/p14c_preregistered_experiment_manifest.json"
    eval_hash = hashlib.sha256(eval_manifest.read_bytes()).hexdigest() if eval_manifest.exists() else "MISSING"

    results[name] = {
        "file_path": str(p.resolve()),
        "file_size": sz,
        "sha256": h,
        "is_valid_64_hex": bool(HEX64_RE.match(h)),
        "architecture": "MultispectralCycloneCNN (ResNet-18 backbone with multi-channel stem)",
        "channels": channels,
        "total_parameters": total_params,
        "trainable_parameters": trainable_params,
        "best_epoch": ckpt.get("epoch"),
        "best_val_mae": ckpt.get("val_metrics", {}).get("mae"),
        "input_normalization": "Standardized: ( (303.15 - T_kelvin)/100.0 - 0.45 ) / 0.22",
        "output_inverse_transform": "y_wind_kt = z_pred * 23.521965921243144 + 41.40916880891174",
        "split_manifest_path": str(split_manifest),
        "split_manifest_sha256": split_hash,
        "experiment_manifest_sha256": eval_hash,
    }

print(json.dumps(results, indent=2))
