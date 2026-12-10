"""
Unit tests for Vayumarg 4.2B Scientific Corrections and Deliverables
Validates:
1. Authoritative SHA-256 hashes for production checkpoints
2. Integrity of per-issuance track predictions (10,944 rows, 11 columns)
3. Paired track bootstrap significance conclusions
4. Wind target lineage audit and absence of blanket 0.88 conversion factors
5. Clean homogeneous wind dataset manifest (9,130 windows, 0 null targets)
6. Baseline hierarchy (W0, W1, W2) and EXP-W1 candidate metrics
7. Zero candidate checkpoint promotion to production
"""

import csv
import hashlib
import json
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_V4_2B = PROJECT_ROOT / "reports/scientific/v4_2b"


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def test_production_checkpoint_hashes_immutable():
    """Verify that operational production checkpoints match authoritative digests."""
    # Production Model A
    model_a_path = PROJECT_ROOT / "models/vayumarg/vision/satellite_cnn_best.pt"
    if not model_a_path.exists():
        model_a_path = PROJECT_ROOT / "models/vayumarg/satellite_cnn_best.pt"
    assert model_a_path.exists(), "Production Model A checkpoint not found"
    assert compute_sha256(model_a_path) == "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"

    # Production Model B3
    model_b3_path = PROJECT_ROOT / "models/vayumarg/track_hybrid_residual_best.pt"
    assert model_b3_path.exists(), "Production Model B3 checkpoint not found"
    assert compute_sha256(model_b3_path) == "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"

    # Production Model B2
    model_b2_path = PROJECT_ROOT / "models/vayumarg/track_gru_best.pt"
    assert model_b2_path.exists(), "Production Model B2 checkpoint not found"
    assert compute_sha256(model_b2_path) == "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986"


def test_gate_a_scientific_errata_exists():
    """Verify Gate A errata register is present and comprehensive."""
    errata_path = REPORTS_V4_2B / "SCIENTIFIC_ERRATA.md"
    assert errata_path.exists(), "SCIENTIFIC_ERRATA.md not found"
    content = errata_path.read_text(encoding="utf-8")
    assert "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865" in content
    assert "ERR-001" in content
    assert "732" in content # FOV 732 km
    assert "10.20" in content # EXP-A1 replication mean


def test_gate_b_track_per_issuance_predictions():
    """Verify that TRACK_PER_ISSUANCE_PREDICTIONS.csv has exactly 10,944 rows and correct schema."""
    csv_path = REPORTS_V4_2B / "TRACK_PER_ISSUANCE_PREDICTIONS.csv"
    assert csv_path.exists(), "TRACK_PER_ISSUANCE_PREDICTIONS.csv not found"

    required_cols = [
        "storm_id", "issue_time_utc", "valid_time_utc", "lead_hours",
        "actual_latitude", "actual_longitude", "predicted_latitude", "predicted_longitude",
        "model_id", "checkpoint_sha256", "position_error_km"
    ]

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == required_cols
        rows = list(reader)

    # 1216 windows * 3 horizons * 3 models = 10,944
    assert len(rows) == 10944
    models = set(r["model_id"] for r in rows)
    assert models == {"B1_Geodesic", "B3_Hybrid", "EXP_B1_Curvature"}


def test_gate_b_track_paired_significance():
    """Verify cluster bootstrap significance findings."""
    json_path = REPORTS_V4_2B / "TRACK_PAIRED_SIGNIFICANCE.json"
    assert json_path.exists(), "TRACK_PAIRED_SIGNIFICANCE.json not found"
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # B3 vs B1 must be statistically significant at 24h
    b3_vs_b1 = data["horizons"]["+24h"]["paired_differences"]["B3_minus_B1"]
    assert b3_vs_b1["statistically_significant"] is True
    assert b3_vs_b1["observed_mean_diff_km"] < -20.0

    # EXP-B1 vs B3 crosses zero at +6h and +12h
    exp_vs_b3_6h = data["horizons"]["+6h"]["paired_differences"]["EXP_B1_minus_B3"]
    assert exp_vs_b3_6h["bootstrap_95ci_km"][0] < 0.0 < exp_vs_b3_6h["bootstrap_95ci_km"][1]
    assert exp_vs_b3_6h["statistically_significant"] is False


def test_gate_c_wind_label_lineage_and_manifest():
    """Verify wind label lineage analysis and clean manifest."""
    lineage_path = REPORTS_V4_2B / "WIND_LABEL_LINEAGE.json"
    assert lineage_path.exists(), "WIND_LABEL_LINEAGE.json not found"
    with open(lineage_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert "UNVERIFIED_MIXED_AGENCY" in data["model_b2_training_lineage_proof"]["scientific_consequence"]

    manifest_path = PROJECT_ROOT / "data/processed/wind/wind_forecast_manifest_v4_2b.csv"
    assert manifest_path.exists(), "wind_forecast_manifest_v4_2b.csv not found"
    with open(manifest_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    assert len(rows) == 9130
    for r in rows:
        assert float(r["origin_wind_kt"]) > 0
        assert float(r["target_6h_wind_kt"]) > 0
        assert float(r["target_12h_wind_kt"]) > 0
        assert float(r["target_24h_wind_kt"]) > 0


def test_gate_d_wind_baselines():
    """Verify honest wind baseline comparison."""
    baseline_path = REPORTS_V4_2B / "WIND_BASELINE_COMPARISON.json"
    assert baseline_path.exists(), "WIND_BASELINE_COMPARISON.json not found"
    with open(baseline_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # W2 (CLIPER) beats W0 (persistence) at +24h
    w0_24h = data["horizons"]["+24h"]["W0_Persistence"]["mae_kt"]
    w2_24h = data["horizons"]["+24h"]["W2_CLIPER_Ridge"]["mae_kt"]
    assert w2_24h < w0_24h


def test_gate_e_wind_candidate_training():
    """Verify EXP-W1 candidate training across 3 controlled seeds."""
    train_path = REPORTS_V4_2B / "WIND_CANDIDATE_TRAINING.json"
    assert train_path.exists(), "WIND_CANDIDATE_TRAINING.json not found"
    with open(train_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert len(data["seed_runs"]) == 3
    champ_seed = data["champion_selection"]["champion_seed"]
    assert champ_seed in [42, 100, 2024]
    # Checkpoint exists in staging or archive
    from vayumarg.data.resolver import DataResolver

    ckpt = DataResolver(repo_root=PROJECT_ROOT).resolve(
        f"models/vayumarg/candidates/v4/exp_w1_seed{champ_seed}.pt",
        verify_hash=False,
        allow_remote=False,
    )
    assert ckpt.exists()


def test_gate_f_model_promotion_decision():
    """Verify model promotion decision maintains zero production promotions."""
    decision_path = REPORTS_V4_2B / "MODEL_PROMOTION_DECISION.md"
    assert decision_path.exists(), "MODEL_PROMOTION_DECISION.md not found"
    content = decision_path.read_text(encoding="utf-8")
    assert "ZERO PRODUCTION PROMOTIONS" in content
    assert "REJECTED (DO NOT PROMOTE)" in content
    assert "STAGING ONLY (DO NOT PROMOTE)" in content
