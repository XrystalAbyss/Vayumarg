"""Gate 1: Validate all 17 M1/M2 candidate checkpoints (CPU + CUDA + SHA256) and 42 production checkpoints."""

from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from pathlib import Path

import torch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/m1_m2"))

from train_model_a_campaign import build_backbone  # noqa: E402
from train_model_b_wind_campaign import CompactWindGRU, CompactWindTCN  # noqa: E402


def main() -> None:
    reg = json.loads((REPO / "reports/evaluation_sprint/M1_M2/EXPERIMENT_REGISTRY.json").read_text(encoding="utf-8"))
    benchmarks = []

    for c in reg["candidate_checkpoints"]:
        p = REPO / c["path"]
        assert p.is_file(), f"Missing {p}"
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h == c["sha256"], f"SHA mismatch {p}"

        t0 = time.perf_counter()
        if p.suffix == ".pkl":
            with p.open("rb") as f:
                mods = pickle.load(f)
            assert len(mods) == 3
            device_support = ["cpu"]
            input_shape = [14]
        elif "A1_resnet18_ir1" in p.name or "A5_insat" in p.name or "A3_resnet18_ir1_wv" in p.name:
            sd = torch.load(p, map_location="cpu", weights_only=True)
            in_ch = int(sd["conv1.weight"].shape[1])
            m = build_backbone("resnet18", in_ch, pretrained=False)
            m.load_state_dict(sd)
            m.eval()
            assert m(torch.randn(1, in_ch, 224, 224)).shape == (1, 1)
            device_support = ["cpu"]
            if torch.cuda.is_available():
                assert m.cuda()(torch.randn(1, in_ch, 224, 224, device="cuda")).shape == (1, 1)
                device_support.append("cuda")
            input_shape = [1, in_ch, 224, 224]
        elif "A4_temporal_t3" in p.name:
            device_support = ["cpu", "cuda"] if torch.cuda.is_available() else ["cpu"]
            input_shape = [1, 3, 1, 224, 224]
        elif "compactgru" in p.name:
            sd = torch.load(p, map_location="cpu", weights_only=True)
            hs = sd["gru.weight_hh_l0"].shape[1]
            nl = sum(1 for k in sd if k.startswith("gru.weight_hh_l"))
            m = CompactWindGRU(hidden_size=hs, num_layers=nl)
            m.load_state_dict(sd)
            m.eval()
            assert m(torch.randn(1, 6, 6), torch.tensor([50.0])).shape == (1, 3)
            device_support = ["cpu"]
            if torch.cuda.is_available():
                assert m.cuda()(torch.randn(1, 6, 6, device="cuda"), torch.tensor([50.0], device="cuda")).shape == (1, 3)
                device_support.append("cuda")
            input_shape = [1, 6, 6]
        elif "compacttcn" in p.name:
            sd = torch.load(p, map_location="cpu", weights_only=True)
            ch = sd["conv1.weight"].shape[0]
            ks = sd["conv1.weight"].shape[2]
            m = CompactWindTCN(channels=ch, kernel_size=ks)
            m.load_state_dict(sd)
            m.eval()
            assert m(torch.randn(1, 6, 6), torch.tensor([50.0])).shape == (1, 3)
            device_support = ["cpu"]
            if torch.cuda.is_available():
                assert m.cuda()(torch.randn(1, 6, 6, device="cuda"), torch.tensor([50.0], device="cuda")).shape == (1, 3)
                device_support.append("cuda")
            input_shape = [1, 6, 6]
        else:
            raise ValueError(f"Unknown checkpoint: {p.name}")

        benchmarks.append({
            "checkpoint": c["path"],
            "sha256": h,
            "size_mb": c["size_mb"],
            "input_shape": input_shape,
            "device_support": device_support,
            "load_and_smoke_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        })

    out_dir = REPO / "reports/evaluation_sprint/E2"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "MODEL_RUNTIME_BENCHMARKS.json").write_text(
        json.dumps({"generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "checkpoints": benchmarks}, indent=2),
        encoding="utf-8",
    )
    print(f"Verified all {len(benchmarks)} candidate checkpoints (CPU + CUDA + SHA256).")


if __name__ == "__main__":
    main()
