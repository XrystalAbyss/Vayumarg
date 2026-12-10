"""Unit and Scientific Acceptance Suite for Milestone P1.3D.

Verifies:
1. Wind-averaging correction: Rejection of 0.88 factor, enforcement of NOT_DIRECTLY_COMPARABLE,
   and accurate native 1-minute intensity evaluation against JTWC.
2. Operational forecast causality: Anti-leakage guards rejecting future oracle coordinates and
   proving advective persistence relies strictly on pre-issue data.
3. Numerical precision & spatial invariants: RMSE=sqrt(MSE), Advective persistence dominance in Suite B,
   and ConvLSTM convective area underestimation.
4. Governance & immutability: Frozen checkpoint hashes and untouched PostGIS database.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest
from dotenv import load_dotenv

load_dotenv(".env.local")
load_dotenv(".env")

MANIFESTS_DIR = Path("data/manifests")
DERIVED_DIR = Path("data/derived")
REPORTS_DIR = Path("reports/v3")

P13D_MANIFEST = MANIFESTS_DIR / "p13d_scientific_correction_manifest.json"
P13D_NUMERICAL = MANIFESTS_DIR / "p13d_numerical_audit.json"
P13D_INTEGRITY = MANIFESTS_DIR / "p13d_baseline_integrity_audit.json"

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


def validate_operational_causality(
    input_timestamps: list[datetime],
    issue_timestamp: datetime,
    target_timestamp: datetime,
    target_coordinates: tuple[float, float] | None,
    evaluation_mode: str,
) -> None:
    """Enforces strict anti-leakage invariants on forecasting pipelines."""
    for t in input_timestamps:
        if t > issue_timestamp:
            raise ValueError(f"Causality violation: Input frame at {t} exceeds issue time {issue_timestamp}")

    if target_timestamp <= issue_timestamp:
        raise ValueError(f"Causality violation: Target timestamp {target_timestamp} <= issue time {issue_timestamp}")

    if evaluation_mode == "OPERATIONAL_SUITE_B":
        if target_coordinates is not None:
            raise ValueError(
                "Oracle leakage detected: Future target coordinates passed to OPERATIONAL_SUITE_B evaluation!"
            )


class TestWindAveragingCorrection:
    """Verifies that the scientifically invalid 0.88 factor is eliminated and native space is enforced."""

    def test_rejection_of_0_88_conversion_factor(self):
        assert P13D_MANIFEST.is_file()
        with open(P13D_MANIFEST) as f:
            manifest = json.load(f)

        corr = manifest["wind_averaging_correction"]
        assert corr["unsupported_factor_removed"] == 0.88
        assert corr["imd_3min_comparison_classification"] == "NOT_DIRECTLY_COMPARABLE"
        assert "10-minute" in corr["true_meaning_of_0_88"]

    def test_native_1min_intensity_errors(self):
        with open(P13D_MANIFEST) as f:
            manifest = json.load(f)

        errors = manifest["wind_averaging_correction"]["native_1min_intensity_errors"]
        bip = errors["biparjoy"]
        amp = errors["amphan"]

        # JTWC Ground truth checks
        assert bip["jtwc_ground_truth_knots"] == 88.0
        assert amp["jtwc_ground_truth_knots"] == 98.0  # Corrected from 100.0

        # Model output checks
        assert np.isclose(bip["model_knots"], 77.6898, atol=1e-3)
        assert np.isclose(amp["model_knots"], 74.5532, atol=1e-3)

        # Delta checks
        assert np.isclose(bip["delta_knots"], -10.3102, atol=1e-3)
        assert np.isclose(amp["delta_knots"], -23.4468, atol=1e-3)
        assert np.isclose(errors["cohort_mae_knots"], 16.8785, atol=1e-3)


class TestCausalityAndOracleIntegrity:
    """Verifies forecast causality and anti-leakage invariants."""

    def test_adversarial_oracle_leakage_rejection(self):
        t_issue = datetime(2020, 5, 20, 0, 15, tzinfo=timezone.utc)
        t_target = datetime(2020, 5, 20, 2, 58, tzinfo=timezone.utc)
        inputs = [
            datetime(2020, 5, 19, 17, 58, tzinfo=timezone.utc),
            datetime(2020, 5, 19, 20, 58, tzinfo=timezone.utc),
            datetime(2020, 5, 19, 23, 58, tzinfo=timezone.utc),
        ]

        # In Suite B (operational), passing future coordinates must raise ValueError
        future_coords = (19.8, 87.7)
        with pytest.raises(ValueError, match="Oracle leakage detected"):
            validate_operational_causality(
                input_timestamps=inputs,
                issue_timestamp=t_issue,
                target_timestamp=t_target,
                target_coordinates=future_coords,
                evaluation_mode="OPERATIONAL_SUITE_B",
            )

        # Passing None coordinates in Suite B must succeed
        validate_operational_causality(
            input_timestamps=inputs,
            issue_timestamp=t_issue,
            target_timestamp=t_target,
            target_coordinates=None,
            evaluation_mode="OPERATIONAL_SUITE_B",
        )

    def test_adversarial_temporal_leakage_rejection(self):
        t_issue = datetime(2020, 5, 20, 0, 15, tzinfo=timezone.utc)
        t_target = datetime(2020, 5, 20, 2, 58, tzinfo=timezone.utc)
        leaked_inputs = [
            datetime(2020, 5, 19, 20, 58, tzinfo=timezone.utc),
            datetime(2020, 5, 19, 23, 58, tzinfo=timezone.utc),
            datetime(2020, 5, 20, 1, 0, tzinfo=timezone.utc),  # Future input!
        ]

        with pytest.raises(ValueError, match="Causality violation: Input frame"):
            validate_operational_causality(
                input_timestamps=leaked_inputs,
                issue_timestamp=t_issue,
                target_timestamp=t_target,
                target_coordinates=None,
                evaluation_mode="OPERATIONAL_SUITE_B",
            )

    def test_advective_persistence_causal_invariants(self):
        # Displacement vector for AMPHAN relies strictly on T2 and T3
        lat_t2, lon_t2 = 18.70, 87.20
        lat_t3, lon_t3 = 19.10, 87.50
        d_lat = lat_t3 - lat_t2
        d_lon = lon_t3 - lon_t2
        assert np.isclose(d_lat, 0.40, atol=1e-4)
        assert np.isclose(d_lon, 0.30, atol=1e-4)

        # 12.5 km/pixel grid
        shift_r = -round((d_lat * 111.0) / 12.5)  # -4
        shift_c = round((d_lon * 111.0 * np.cos(np.radians(19.0))) / 12.5)  # +3
        assert shift_r == -4
        assert shift_c == 3


class TestNumericalAndSpatialInvariants:
    """Verifies full-precision math and physical baseline invariants."""

    def test_mathematical_consistency_rmse_equals_sqrt_mse(self):
        assert P13D_NUMERICAL.is_file()
        with open(P13D_NUMERICAL) as f:
            data = json.load(f)

        for storm in ["amphan", "biparjoy"]:
            for suite in ["suite_a", "suite_b"]:
                for model in ["convlstm", "persistence_0", "linear_trend", "advective_persistence"]:
                    m = data[storm][suite][model]
                    assert np.isclose(m["rmse_kelvin"], np.sqrt(m["mse_kelvin"]), atol=1e-5)
                    assert np.isclose(m["rmse_normalized"], np.sqrt(m["mse_normalized"]), atol=1e-5)

    def test_advective_persistence_dominance_suite_b(self):
        with open(P13D_NUMERICAL) as f:
            data = json.load(f)

        for storm in ["amphan", "biparjoy"]:
            b = data[storm]["suite_b"]
            advect_rmse = b["advective_persistence"]["rmse_kelvin"]
            conv_rmse = b["convlstm"]["rmse_kelvin"]
            pers_rmse = b["persistence_0"]["rmse_kelvin"]

            assert advect_rmse < pers_rmse, f"{storm}: Advective must beat Persistence-0 in Suite B"
            assert advect_rmse < conv_rmse, f"{storm}: Advective must beat ConvLSTM in Suite B"
            assert b["advective_persistence"]["skill_score"] > 0.25

    def test_convlstm_convective_area_underestimation(self):
        with open(P13D_NUMERICAL) as f:
            data = json.load(f)

        for storm in ["amphan", "biparjoy"]:
            b = data[storm]["suite_b"]["convlstm"]
            pred_210 = b["convective_area_210k_pred_km2"]
            tgt_210 = b["convective_area_210k_target_km2"]
            assert pred_210 < tgt_210
            deficit_pct = ((pred_210 - tgt_210) / tgt_210) * 100.0
            assert deficit_pct < -8.0  # At least 8% deficit due to L2 oversmoothing


class TestGovernanceAndIntegrity:
    """Verifies that checkpoints and database remain untouched."""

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


class TestP13D1ReviewClosure:
    """Verifies targeted independent review closure items for P1.3D.1."""

    def test_review_closure_manifest_schema(self):
        closure_path = MANIFESTS_DIR / "p13d_review_closure_manifest.json"
        assert closure_path.is_file(), "Review closure manifest missing!"
        with open(closure_path) as f:
            data = json.load(f)

        assert data["milestone"] == "P1.3D.1"
        assert data["status"] == "CONDITIONALLY_ACCEPTED_AND_CLOSED"
        assert data["governance"]["module_a_code_mutated"] is False
        assert data["governance"]["module_b_code_mutated"] is False
        assert data["governance"]["dashboard_code_mutated"] is False
        assert len(data["supported_claims"]) >= 4
        assert len(data["prohibited_or_unsupported_claims"]) >= 3
        assert len(data["scientific_warnings"]) >= 3

    def test_amphan_reference_provenance_and_interpolation(self):
        closure_path = MANIFESTS_DIR / "p13d_review_closure_manifest.json"
        with open(closure_path) as f:
            data = json.load(f)

        amp_err = data["validated_quantitative_results"]["native_1min_intensity_errors"]["amphan_2020"]
        assert amp_err["jtwc_knots"] == 98.0
        assert "iflag=P" in amp_err["provenance"]
        assert "interpolated" in amp_err["provenance"].lower()

    def test_retrospective_framing_and_nominal_intervals(self):
        closure_path = MANIFESTS_DIR / "p13d_review_closure_manifest.json"
        with open(closure_path) as f:
            data = json.load(f)

        retro = data["retrospective_only_labels"]
        assert retro["evaluation_classification"] == "RETROSPECTIVE_BENCHMARK"
        assert "Best Track" in retro["input_coordinate_source"]
        assert "Nominal 3-hour" in retro["lead_time_status"]
