"""Phase M1/M2 Acceptance Tests: Reports, Checkpoints, Provenance, and Production Preservation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from vayumarg.data.resolver import DataResolver

REPO = Path(__file__).resolve().parents[2]
M_DIR = REPO / "reports/evaluation_sprint/M1_M2"
_RESOLVER = DataResolver(repo_root=REPO)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def test_all_13_m1_m2_reports_exist() -> None:
    required = [
        "EXPERIMENT_REGISTRY.json",
        "TRAINING_CONFIGURATION.json",
        "HYPERPARAMETER_TRIALS.csv",
        "TRAINING_CURVES.csv",
        "MODEL_A_RESULTS.json",
        "MODEL_B_WIND_RESULTS.json",
        "TRACK_COMPARISON.json",
        "STORMWISE_EVALUATION.json",
        "MODEL_COMPARISON.md",
        "MODEL_CARDS.md",
        "MODEL_SELECTION_DECISION.md",
        "COMPUTE_USAGE.json",
        "FINAL_TRAINING_REPORT.md",
    ]
    for name in required:
        p = M_DIR / name
        assert p.is_file() and p.stat().st_size > 0, f"Missing or empty M1/M2 output: {p}"


def test_candidate_checkpoints_exist_and_production_unchanged() -> None:
    reg = json.loads((REPO / "reports/consolidation/U2/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    for _mid, m in reg["models"].items():
        cp = REPO / m["checkpoint_path"]
        assert cp.is_file()
        assert sha256_file(cp) == m["trusted_sha256"], f"Production checkpoint mutated: {cp}"

    exp_reg = json.loads((M_DIR / "EXPERIMENT_REGISTRY.json").read_text(encoding="utf-8"))
    assert exp_reg["status"] == "M2_TRAINED_MODELS_READY_FOR_ACCEPTANCE"
    assert len(exp_reg["candidate_checkpoints"]) >= 10
    for c in exp_reg["candidate_checkpoints"]:
        p = _RESOLVER.resolve(c["path"], verify_hash=False, allow_remote=False)
        assert p.is_file()
        assert sha256_file(p) == c["sha256"]


def test_optuna_trials_and_curves_populated() -> None:
    trials = pd.read_csv(M_DIR / "HYPERPARAMETER_TRIALS.csv")
    curves = pd.read_csv(M_DIR / "TRAINING_CURVES.csv")
    assert "MODEL_A_TCIR" in set(trials["task"])
    assert "MODEL_B_WIND" in set(trials["task"])
    assert len(trials) >= 25
    assert len(curves) >= 100
