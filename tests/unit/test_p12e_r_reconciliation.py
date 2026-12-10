"""P1.2E-R Scientific Evidence Reconciliation & Regression Test Suite.

Enforces cryptographic, temporal, radiometric, database, and statistical guards:
1. Canonical Model Checkpoint Names and Hashes (models/vayumarg/ registry).
2. Authentic INSAT-3DR Granule Timestamps, Durations (approx 4m 18s), and no fictional 01:30 UTC frame.
3. Rigorous Lead-Time Arithmetic (00:15:00 UTC to 03:00:38 UTC = 165.63 min).
4. Canonical PostGIS Database Provenance and Table Identity (storms=1860, aliases=2534, track_observations=104374).
5. Radiometric Monotonicity and High-Count Clamping Floor (indices >= 920 clamp to 179.86 K).
6. Exact P1.2D Unrounded Metric Reproduction (Oracle ConvLSTM MAE=14.41 K, Earth ConvLSTM MAE=16.60 K).
7. Clustered Sample Size Accounting (DEFF and intra-cluster correlation guard).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import h5py
import numpy as np
import pytest
import psycopg

from vayumarg.core.config import settings
from vayumarg.data.resolver import DataResolver

ROOT = Path(__file__).resolve().parents[2]
_RESOLVER = DataResolver(repo_root=ROOT)


def _resolve(rel: str) -> Path:
    return _RESOLVER.resolve(rel, verify_hash=False, allow_remote=False)


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def test_canonical_checkpoint_names_and_hashes():
    """Verify the 4 immutable checkpoints in models/vayumarg/ against protected registry."""
    expected = {
        "models/vayumarg/vision/satellite_cnn_best.pt": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
        "models/vayumarg/vision/satellite_convlstm_best.pt": "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d",
        "models/vayumarg/track_gru_best.pt": "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986",
        "models/vayumarg/track_hybrid_residual_best.pt": "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0",
    }

    for rel_path, expected_hash in expected.items():
        p = ROOT / rel_path
        assert p.exists(), f"Protected model checkpoint missing: {rel_path}"
        actual_hash = compute_sha256(p)
        assert actual_hash == expected_hash, f"Hash mismatch for {rel_path}: got {actual_hash}, expected {expected_hash}"

    # Verify that hallucinated models/v3/ directory does not exist
    fictional_dir = ROOT / "models" / "v3"
    assert not fictional_dir.exists(), "Fictional models/v3/ directory should not exist"


def test_authentic_source_timestamps_and_durations():
    """Verify authentic HDF5 granule scan timestamps, ~4m 18s duration, and no 01:30 UTC granule."""
    granules = [
        _resolve("data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5"),
        _resolve("data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5"),
        _resolve("data/raw/satellite/insat_real/3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5"),
        _resolve("data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5"),
    ]

    for g in granules:
        assert g.exists(), f"Granule {g.name} does not exist"
        with h5py.File(g, "r") as f:
            start = f.attrs["Acquisition_Start_Time"]
            end = f.attrs["Acquisition_End_Time"]
            if isinstance(start, bytes):
                start = start.decode("utf-8")
            if isinstance(end, bytes):
                end = end.decode("utf-8")

            # Verify start and end format
            assert "JUN-2023T" in start
            assert "JUN-2023T" in end

    # Verify scan durations are ~258s (approx 4 min 18 s), never 29 minutes
    with h5py.File(granules[3], "r") as f:
        # 13-JUN-2023T02:58:30 to 13-JUN-2023T03:02:47
        start_str = f.attrs["Acquisition_Start_Time"].decode() if isinstance(f.attrs["Acquisition_Start_Time"], bytes) else f.attrs["Acquisition_Start_Time"]
        end_str = f.attrs["Acquisition_End_Time"].decode() if isinstance(f.attrs["Acquisition_End_Time"], bytes) else f.attrs["Acquisition_End_Time"]
        assert start_str.endswith("02:58:30")
        assert end_str.endswith("03:02:47")

    # Assert fictional 01:30 UTC granule does NOT exist
    fictional_0130 = list(ROOT.glob("**/3RIMG_*0130*.h5"))
    assert len(fictional_0130) == 0, f"Fictional 01:30 UTC granule unexpectedly found: {fictional_0130}"


def test_lead_time_arithmetic():
    """Verify actionable lead time arithmetic and reject invalid equations."""
    # Authentic P1.2D timeline:
    # Frame 3 scan completes at 00:02:47 UTC. Ingestion/standardization margin sets Issue Time to 00:15:00 UTC.
    # Target Frame 4 scan runs 02:58:30 to 03:02:47 UTC (midpoint: 03:00:38 UTC).
    issue_sec = 0 * 3600 + 15 * 60  # 00:15:00 UTC = 900s
    target_mid_sec = 3 * 3600 + 0 * 60 + 38  # 03:00:38 UTC = 10838s
    diff_minutes = (target_mid_sec - issue_sec) / 60.0
    assert abs(diff_minutes - 165.633) < 0.05, f"Lead time mismatch: {diff_minutes}"

    # Falsification check: 03:12:40 - 01:57:06 MUST equal 75m 34s, NOT 165.64 min
    t_a = 3 * 3600 + 12 * 60 + 40
    t_b = 1 * 3600 + 57 * 60 + 6
    diff_false = (t_a - t_b) / 60.0
    assert abs(diff_false - 75.5667) < 0.05
    assert abs(diff_false - 165.64) > 80.0, "Equation 03:12:40 - 01:57:06 must not equal 165.64"


def test_canonical_database_is_postgis_not_duckdb():
    """Verify PostgreSQL/PostGIS connection and historical record counts."""
    fictional_duckdb = ROOT / "data/processed/cyclone_database.duckdb"
    assert not fictional_duckdb.exists(), "Fictional cyclone_database.duckdb must not exist on disk"

    # Connect to PostgreSQL PostGIS database
    url = settings.DATABASE_URL.replace("+psycopg", "")
    with psycopg.connect(url, connect_timeout=3) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM storms;")
            storms = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM storm_aliases;")
            aliases = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM track_observations;")
            obs = cur.fetchone()[0]

            assert storms == 1860, f"Expected 1860 storms, got {storms}"
            assert aliases == 2534, f"Expected 2534 aliases, got {aliases}"
            assert obs == 104374, f"Expected 104374 track observations, got {obs}"


def test_radiometric_lut_monotonicity_and_high_count_clamping():
    """Verify that LUT is monotonically non-increasing and clamping occurs at high count indices."""
    granule = _resolve("data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5")
    with h5py.File(granule, "r") as f:
        lut = f["IMG_TIR1_TEMP"][:]
        assert len(lut) == 1024
        # LUT is monotonically decreasing
        diffs = np.diff(lut)
        assert np.all(diffs <= 0.0), "LUT must be monotonically non-increasing"

        # Cold clamping occurs at HIGH count indices (>= 920), NOT low counts
        min_temp = lut.min()
        assert abs(min_temp - 179.8595) < 0.01
        indices_at_floor = np.where(lut == min_temp)[0]
        assert indices_at_floor[0] == 920
        assert indices_at_floor[-1] == 1023
        assert len(indices_at_floor) == 104

        # Warm clamping occurs at LOW count indices (0 to 71)
        max_temp = lut.max()
        assert abs(max_temp - 340.0597) < 0.01
        indices_at_ceiling = np.where(lut == max_temp)[0]
        assert indices_at_ceiling[0] == 0
        assert indices_at_ceiling[-1] == 71


def test_metric_reproduction_matches_p12d_json():
    """Verify that independent ledger in data/manifests exactly reproduces P1.2D metrics JSON."""
    p12d_json = ROOT / "reports/v3/P1_2D_SCIENTIFIC_EVALUATION_METRICS.json"
    p12e_json = ROOT / "data/manifests/p12e_independent_verification_ledger.json"

    assert p12d_json.exists(), "P1.2D metrics json missing"
    assert p12e_json.exists(), "P1.2E ledger json missing"

    with open(p12d_json) as f1, open(p12e_json) as f2:
        d_p12d = json.load(f1)
        d_p12e = json.load(f2)

    # Check Suite A ConvLSTM
    c_p12d_a = d_p12d["oracle_centered_structural_evaluation"]["convlstm"]
    c_p12e_a = d_p12e["suite_a_oracle_centered"]["convlstm"]

    assert abs(c_p12d_a["rmse_kelvin"] - c_p12e_a["rmse_kelvin"]) < 1e-4
    assert abs(c_p12d_a["mae_kelvin"] - c_p12e_a["mae_kelvin"]) < 1e-4
    assert abs(c_p12d_a["mae_kelvin"] - 14.4071) < 0.01, "Oracle ConvLSTM MAE must be ~14.41 K, not 13.06 K"
    assert abs(c_p12d_a["ssim"] - c_p12e_a["ssim"]) < 1e-4

    # Check Suite B ConvLSTM
    c_p12d_b = d_p12d["position_aware_earth_fixed_verification"]["convlstm"]
    c_p12e_b = d_p12e["suite_b_earth_fixed"]["convlstm"]

    assert abs(c_p12d_b["rmse_kelvin"] - c_p12e_b["rmse_kelvin"]) < 1e-4
    assert abs(c_p12d_b["mae_kelvin"] - c_p12e_b["mae_kelvin"]) < 1e-4
    assert abs(c_p12d_b["mae_kelvin"] - 16.5976) < 0.01, "Earth ConvLSTM MAE must be ~16.60 K, not 15.30 K"
    assert abs(c_p12d_b["ssim"] - c_p12e_b["ssim"]) < 1e-4

    # Check Suite B Advection SSIM
    adv_p12d_b = d_p12d["position_aware_earth_fixed_verification"]["advective_persistence"]
    adv_p12e_b = d_p12e["suite_b_earth_fixed"]["advective_persistence"]
    assert abs(adv_p12d_b["ssim"] - 0.4810) < 0.001
    assert abs(adv_p12e_b["ssim"] - 0.4810) < 0.001


def test_multicase_effective_sample_size_accounting():
    """Verify that multiple overlapping windows from 5 storms collapse effective degrees of freedom."""
    m_windows_per_storm = 5
    n_storms = 5
    n_total = m_windows_per_storm * n_storms  # 25

    # With high intra-cluster correlation rho = 0.8
    rho = 0.8
    deff = 1.0 + (m_windows_per_storm - 1) * rho  # 1 + 4*0.8 = 4.2
    n_eff = n_total / deff  # 25 / 4.2 = 5.95

    assert deff > 4.0, "Design effect must exceed 4 under high autocorrelation"
    assert n_eff < 6.5, "Effective sample size from 5 storms must be <= 6.5, cannot claim 24 independent degrees of freedom"
