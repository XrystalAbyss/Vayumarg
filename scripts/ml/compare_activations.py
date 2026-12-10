"""Test feature activations between NASA model and T0 candidate."""

import torch
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = BASE_DIR / "src"
import sys
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from vayumarg.ml.vision.models import CycloneCNNRegressor
from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN

CKPT_T0 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_ir1.pt"
CKPT_NASA = BASE_DIR / "models" / "vayumarg" / "vision" / "satellite_cnn_best.pt"


def main():
    m_nasa = CycloneCNNRegressor(pretrained_backbone=False)
    ckpt_n = torch.load(CKPT_NASA, map_location="cpu", weights_only=False)
    m_nasa.load_state_dict(ckpt_n["model_state_dict"])
    m_nasa.eval()

    m_t0 = MultispectralCycloneCNN(ablation_id="A0", pretrained_backbone=False)
    ckpt_t0 = torch.load(CKPT_T0, map_location="cpu", weights_only=False)
    m_t0.load_state_dict(ckpt_t0["model_state_dict"])
    m_t0.eval()

    # Create dummy image
    x = torch.randn(1, 1, 128, 128)

    # NASA pass
    f_nasa = m_nasa.extract_features(x)
    pred_nasa = m_nasa.regressor(f_nasa)

    # T0 pass
    f_t0 = m_t0.extract_features(x)
    pred_t0 = m_t0.regressor_head(f_t0)

    print("--- NASA Model ---")
    print(f"Features: min={f_nasa.min().item():.3f}, max={f_nasa.max().item():.3f}, mean={f_nasa.mean().item():.3f}")
    h1_nasa = m_nasa.regressor[0](f_nasa)
    h2_nasa = m_nasa.regressor[1](h1_nasa)
    h3_nasa = m_nasa.regressor[2](h2_nasa)
    h4_nasa = m_nasa.regressor[4](h3_nasa)
    h5_nasa = m_nasa.regressor[5](h4_nasa)
    print(f"Layer 1 (Linear 512->128): min={h1_nasa.min():.3f}, max={h1_nasa.max():.3f}, mean={h1_nasa.mean():.3f}")
    print(f"Layer 2 (BatchNorm1d):    min={h2_nasa.min():.3f}, max={h2_nasa.max():.3f}, mean={h2_nasa.mean():.3f}")
    print(f"Layer 5 (Linear 128->32): min={h4_nasa.min():.3f}, max={h4_nasa.max():.3f}, mean={h4_nasa.mean():.3f}")
    print(f"Output: {pred_nasa.item():.2f} kt")

    print("\n--- T0 Model ---")
    print(f"Features: min={f_t0.min().item():.3f}, max={f_t0.max().item():.3f}, mean={f_t0.mean():.3f}")
    h1_t0 = m_t0.regressor_head[0](f_t0)
    h2_t0 = m_t0.regressor_head[1](h1_t0)
    h3_t0 = m_t0.regressor_head[2](h2_t0)
    print(f"Layer 1 (Linear 512->128): min={h1_t0.min():.3f}, max={h1_t0.max():.3f}, mean={h1_t0.mean():.3f}")
    print(f"Layer 2 (BatchNorm1d):    min={h2_t0.min():.3f}, max={h2_t0.max():.3f}, mean={h2_t0.mean():.3f}")
    print(f"Output: {pred_t0.item():.2f} kt")


if __name__ == "__main__":
    main()
