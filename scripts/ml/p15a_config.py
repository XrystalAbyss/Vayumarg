"""VAYUMARG 3.0 - P1.5A versioned experiment configuration.

Single source of truth for the balanced-regression experiments. Historical B1
and B2 settings are preserved verbatim and explicitly marked as NOT selected by
nested validation. Future settings may set `weight_selection.mode` to
`inner_validation` to use the inner storm-disjoint partition.
"""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CONFIG_PATH = BASE_DIR / "configs/p15a_experiments.json"

COMMON = {
    "seed": 42,
    "epochs": 5,
    "batch_size": 64,
    "optimizer": "AdamW",
    "learning_rate": 1e-4,
    "weight_decay": 1e-2,
    "pretrained_backbone": True,
    "target_size": 128,
    "standardize_mean": 0.45,
    "standardize_std": 0.22,
    "inner_validation": {
        "enabled": False,
        "note": "Historical P1.5A runs used a fixed schedule with no inner validation. "
                "Enable for future candidates; never for the frozen B1/B2 checkpoints.",
    },
}

CONFIG = {
    "schema_version": "1.0",
    "milestone": "P1.5A",
    "manifest": "reports/v3/p14d_diagnostics/p14e_stratified_5fold_manifest.json",
    "experiments": {
        "B1": {
            **COMMON,
            "experiment_id": "B1_intensity_weighted",
            "loss": "weighted_smooth_l1",
            "tier_weights": {"lt65": 1.0, "ge65_89": 3.0, "ge90_114": 5.0, "ge115": 6.0},
            "weight_selection": {
                "mode": "historical_fixed",
                "selected_on": "none (hard-coded before the run)",
                "nested_validation": False,
                "provenance_note": "These exact weights produced the frozen B1 checkpoints. "
                                   "They were NOT selected on an inner validation partition.",
            },
        },
        "B2": {
            **COMMON,
            "experiment_id": "B2_storm_sampled",
            "loss": "smooth_l1",
            "sampler": "weighted_random",
            "sampling_weights": "tier_weight / sqrt(storm_frame_count)",
            "tier_weights": {"lt65": 1.0, "ge65_89": 3.0, "ge90_114": 5.0, "ge115": 6.0},
            "weight_selection": {
                "mode": "historical_fixed",
                "selected_on": "none (hard-coded before the run)",
                "nested_validation": False,
                "provenance_note": "These exact sampling weights produced the frozen B2 checkpoints. "
                                   "They were NOT selected on an inner validation partition.",
            },
        },
    },
    "architectures": {
        "T0": {"ablation_id": "A0", "channels": ["IR1"]},
        "T1": {"ablation_id": "A1", "channels": ["IR1", "WV"]},
    },
}


def load_config() -> dict:
    if not CONFIG_PATH.is_file():
        return CONFIG
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


if __name__ == "__main__":
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(CONFIG, indent=2), encoding="utf-8")
    print(f"[SAVE] {CONFIG_PATH}")
