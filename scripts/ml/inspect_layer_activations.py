"""Inspect layer-by-layer activations in MultispectralCycloneCNN."""

import torch
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = BASE_DIR / "src"
import sys
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN

CKPT_T0 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_ir1.pt"


def main():
    m_t0 = MultispectralCycloneCNN(ablation_id="A0", pretrained_backbone=False)
    ckpt_t0 = torch.load(CKPT_T0, map_location="cpu", weights_only=False)
    m_t0.load_state_dict(ckpt_t0["model_state_dict"])
    m_t0.eval()

    # Create tensor in standard range: mean 0, std 1
    x = torch.randn(1, 1, 128, 128)

    print("Input: mean=", x.mean().item(), "std=", x.std().item())
    s0 = m_t0.stems[0](x)
    print("Stem 0 output: shape=", s0.shape, "min=", s0.min().item(), "max=", s0.max().item(), "mean=", s0.mean().item())

    proj = m_t0.stem_projector(s0)
    print("Stem Projector output: shape=", proj.shape, "min=", proj.min().item(), "max=", proj.max().item(), "mean=", proj.mean().item())

    l1 = m_t0.layer1(proj)
    print("Layer 1 output: min=", l1.min().item(), "max=", l1.max().item(), "mean=", l1.mean().item())

    l2 = m_t0.layer2(l1)
    print("Layer 2 output: min=", l2.min().item(), "max=", l2.max().item(), "mean=", l2.mean().item())

    l3 = m_t0.layer3(l2)
    print("Layer 3 output: min=", l3.min().item(), "max=", l3.max().item(), "mean=", l3.mean().item())

    l4 = m_t0.layer4(l3)
    print("Layer 4 output: min=", l4.min().item(), "max=", l4.max().item(), "mean=", l4.mean().item())

    ap = m_t0.avgpool(l4)
    feat = torch.flatten(ap, 1)
    print("Features (Flattened AvgPool): min=", feat.min().item(), "max=", feat.max().item(), "mean=", feat.mean().item())

    # Now inspect running mean and var of all BatchNorms in the model!
    print("\n--- Inspecting BatchNorm Running Statistics ---")
    for name, module in m_t0.named_modules():
        if isinstance(module, (torch.nn.BatchNorm2d, torch.nn.BatchNorm1d)):
            rm = module.running_mean
            rv = module.running_var
            print(f"  {name}: running_mean min={rm.min().item():.3f}, max={rm.max().item():.3f} | running_var min={rv.min().item():.3f}, max={rv.max().item():.3f}")


if __name__ == "__main__":
    main()
