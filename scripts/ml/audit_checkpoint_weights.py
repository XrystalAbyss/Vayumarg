"""Phase 4: Forensics on Checkpoint Weights, Regression Head, and Training Dynamics."""

import json
from pathlib import Path
import numpy as np
import torch

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = BASE_DIR / "src"
import sys
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

CKPT_T0 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_ir1.pt"
CKPT_T1 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t1_ir_wv.pt"
CKPT_NASA = BASE_DIR / "models" / "vayumarg" / "vision" / "satellite_cnn_best.pt"


def audit_checkpoint(ckpt_path: Path, name: str):
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    state = ckpt.get("model_state_dict", ckpt)
    print(f"\n=======================================================")
    print(f"AUDITING CHECKPOINT: {name} ({ckpt_path.name})")
    print(f"=======================================================")
    print(f"Keys stored in checkpoint: {list(ckpt.keys()) if isinstance(ckpt, dict) else 'direct state dict'}")
    if isinstance(ckpt, dict) and "epoch" in ckpt:
        print(f"Stored epoch: {ckpt['epoch']}, val metrics: {ckpt.get('val_metrics')}")

    # Inspect regressor final layer weights and bias
    for k in state.keys():
        if "regress" in k.lower() and ("weight" in k or "bias" in k):
            w = state[k].numpy()
            print(f"  {k} shape={w.shape}: min={w.min():.4f}, max={w.max():.4f}, mean={w.mean():.4f}, std={w.std():.4f}")

    # Check backbone weights to see if it was trained or random
    conv1_key = next((k for k in state.keys() if "conv1.weight" in k or "stems.0.conv1.weight" in k), None)
    if conv1_key:
        w = state[conv1_key].numpy()
        print(f"  First conv layer ({conv1_key}): min={w.min():.4f}, max={w.max():.4f}, mean={w.mean():.4f}, std={w.std():.4f}")

    layer4_key = next((k for k in state.keys() if "layer4.1.conv2.weight" in k), None)
    if layer4_key:
        w = state[layer4_key].numpy()
        print(f"  Deep layer ({layer4_key}): min={w.min():.4f}, max={w.max():.4f}, mean={w.mean():.4f}, std={w.std():.4f}")


def main():
    audit_checkpoint(CKPT_T0, "T0 Candidate (IR1)")
    audit_checkpoint(CKPT_T1, "T1 Candidate (IR1+WV)")
    audit_checkpoint(CKPT_NASA, "NASA Reference (Single IR)")


if __name__ == "__main__":
    main()
