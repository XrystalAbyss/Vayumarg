"""Unit and Scientific Acceptance Suite for Milestone P1.3C (Two-Cyclone Benchmark).

Verifies:
1. Existence and integrity of P1.3C derived inference output (amphan_convlstm_predicted_t4.npy).
2. Deterministic numerical reproducibility of the frozen ConvLSTM prediction.
3. Existence and schema validity of P1.3C evaluation metrics JSON.
4. Numerical consistency of forecast metrics (RMSE, MSE, MAE, SSIM, PSNR, Skill Scores).
5. Cross-basin baseline ranking invariants:
   - Advective persistence exhibits positive skill over stationary persistence in Suite B for both storms.
   - Linear trend extrapolation diverges across all evaluations.
6. Primary database immutability and frozen checkpoint integrity.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest
from dotenv import load_dotenv

from vayumarg.data.resolver import DataResolver

load_dotenv(".env.local")
load_dotenv(".env")

_RESOLVER = DataResolver()
DERIVED_DIR = Path("data/derived")
MANIFESTS_DIR = Path("data/manifests")
REPORTS_DIR = Path("reports/v3")

PRED_CONVLSTM_NPY = _RESOLVER.resolve(
    "data/derived/amphan_convlstm_predicted_t4.npy",
    verify_hash=False,
    allow_remote=False,
)
AUDIT_JSON = MANIFESTS_DIR / "p13c_amphan_inference_audit.json"
METRICS_AMPHAN_JSON = REPORTS_DIR / "P1_3C_AMPHAN_SCIENTIFIC_EVALUATION_METRICS.json"
METRICS_BIPARJOY_JSON = REPORTS_DIR / "P1_2D_SCIENTIFIC_EVALUATION_METRICS.json"

CHECKPOINTS = {
    "satellite_convlstm": ("models/vayumarg/vision/satellite_convlstm_best.pt", "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"),
    "satellite_cnn": ("models/vayumarg/vision/satellite_cnn_best.pt", "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"),
    "track_gru": ("models/vayumarg/track_gru_best.pt", "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986"),
    "track_hybrid_residual": ("models/vayumarg/track_hybrid_residual_best.pt", "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"),
}


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class TestP13CInferenceAndArtifacts:
    """Verifies frozen ConvLSTM inference outputs and audit metadata."""

    def test_predicted_output_array_properties(self):
        assert PRED_CONVLSTM_NPY.is_file(), "Predicted next-frame array missing!"
        arr = np.load(PRED_CONVLSTM_NPY)
        assert arr.shape == (1, 1, 64, 64)
        assert arr.dtype == np.float32
        assert 0.0 <= arr.min() and arr.max() <= 1.0
        assert np.isclose(arr.min(), 0.15485, atol=1e-3)
        assert np.isclose(arr.max(), 0.88959, atol=1e-3)
        assert np.isclose(arr.mean(), 0.70136, atol=1e-3)

        expected_sha = "1df6486fd860df372a8bb230c038d791106009c780ecddce701beab3c444d661"
        assert compute_sha256(PRED_CONVLSTM_NPY) == expected_sha

    def test_inference_audit_manifest(self):
        assert AUDIT_JSON.is_file()
        with open(AUDIT_JSON) as f:
            audit = json.load(f)

        assert audit["milestone"] == "P1.3C"
        assert audit["storm"] == "AMPHAN"
        assert audit["benchmarking"]["runs"] == 10
        assert audit["benchmarking"]["mean_latency_ms"] < 1000.0  # CPU latency under 1 second
        assert np.isclose(audit["output"]["predicted_wind_knots"], 74.553, atol=1e-2)


class TestP13CMetricsAndScientificInvariants:
    """Verifies forecast verification metrics and scientific invariants across storms."""

    def test_amphan_metrics_schema_and_math(self):
        assert METRICS_AMPHAN_JSON.is_file()
        with open(METRICS_AMPHAN_JSON) as f:
            data = json.load(f)

        for suite_name in ["oracle_centered_structural_evaluation", "position_aware_earth_fixed_verification"]:
            suite = data[suite_name]
            for model_name in ["convlstm", "persistence_0", "linear_trend", "advective_persistence"]:
                m = suite[model_name]
                # Mathematical consistency: RMSE = sqrt(MSE)
                assert np.isclose(m["rmse_kelvin"], np.sqrt(m["mse_kelvin"]), atol=1e-4)
                assert np.isclose(m["rmse_normalized"], np.sqrt(m["mse_normalized"]), atol=1e-4)
                assert 0.0 <= m["ssim"] <= 1.0
                assert m["psnr_db"] > 0.0

    def test_cross_storm_baseline_rankings(self):
        """Verifies consistent physical baseline behavior across both BIPARJOY and AMPHAN."""
        with open(METRICS_AMPHAN_JSON) as f:
            amphan = json.load(f)
        with open(METRICS_BIPARJOY_JSON) as f:
            biparjoy = json.load(f)

        # 1. Linear trend extrapolation severely degrades across both storms
        assert amphan["position_aware_earth_fixed_verification"]["linear_trend"]["skill_score"] < -0.5
        assert biparjoy["position_aware_earth_fixed_verification"]["linear_trend"]["skill_score"] < -0.5

        # 2. Advective persistence achieves positive skill in Suite B for both storms
        assert amphan["position_aware_earth_fixed_verification"]["advective_persistence"]["skill_score"] > 0.20
        assert biparjoy["position_aware_earth_fixed_verification"]["advective_persistence"]["skill_score"] > 0.20

        # 3. Advective persistence achieves lowest RMSE in Suite B for both storms
        amphan_b = amphan["position_aware_earth_fixed_verification"]
        assert amphan_b["advective_persistence"]["rmse_kelvin"] < amphan_b["persistence_0"]["rmse_kelvin"]
        assert amphan_b["advective_persistence"]["rmse_kelvin"] < amphan_b["convlstm"]["rmse_kelvin"]

        biparjoy_b = biparjoy["position_aware_earth_fixed_verification"]
        assert biparjoy_b["advective_persistence"]["rmse_kelvin"] < biparjoy_b["persistence_0"]["rmse_kelvin"]
        assert biparjoy_b["advective_persistence"]["rmse_kelvin"] < biparjoy_b["convlstm"]["rmse_kelvin"]


class TestP13CGovernanceAndSecurity:
    """Verifies that model checkpoints and the primary database remain untouched."""

    def test_checkpoints_unmutated(self):
        for name, (path_str, exp_sha) in CHECKPOINTS.items():
            p = Path(path_str)
            assert p.is_file(), f"Missing checkpoint: {p}"
            actual_sha = compute_sha256(p)
            assert actual_sha == exp_sha, f"Model checkpoint {name} mutated! Expected {exp_sha}, got {actual_sha}"

    def test_primary_database_untouched(self):
        import psycopg
        user = os.getenv("POSTGRES_USER", "vayumarg_user")
        pwd = os.getenv("POSTGRES_PASSWORD", "")
        host = os.getenv("POSTGRES_HOST", "127.0.0.1")
        port = os.getenv("POSTGRES_PORT", "5433")
        db = os.getenv("POSTGRES_DB", "vayumarg")

        try:
            conn = psycopg.connect(f"postgresql://{user}:{pwd}@{host}:{port}/{db}", connect_timeout=2)
        except Exception as exc:
            pytest.skip(f"Database connection unavailable: {exc}")

        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM storms;")
            assert cur.fetchone()[0] == 1860
            cur.execute("SELECT count(*) FROM track_observations;")
            assert cur.fetchone()[0] == 104374
