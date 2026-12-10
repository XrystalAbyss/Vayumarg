"""Unit and Acceptance Tests for P1.4E-R / P1.4F Integrity and Cross-Validation."""

import hashlib
import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parents[2]
HEX64_REGEX = re.compile(r"^[0-9a-f]{64}$")

EXPECTED_HASHES = {
    "satellite_cnn_candidate_t0_corrected.pt": "710062d9030880bf972e4f8f977024844c104168b2934f3957c754a352397df3",
    "satellite_cnn_candidate_t1_corrected.pt": "e4f129cdacca1a204de7d4b81576e22ae6492978a8bb12a31a88f6a113b2d6b7",
    "satellite_cnn_best.pt": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
    "satellite_convlstm_best.pt": "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d",
}


def compute_physical_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest().lower()


def test_physical_checkpoint_hashes_regex_and_equality():
    """Gate 1: Verify physical hashes strictly match regex and expected 64-hex string."""
    for filename, expected_hash in EXPECTED_HASHES.items():
        if "candidate" in filename:
            path = BASE_DIR / "models/vayumarg/vision/candidates" / filename
        else:
            path = BASE_DIR / "models/vayumarg/vision" / filename
            
        assert path.is_file(), f"Checkpoint {filename} missing at {path}"
        actual_hash = compute_physical_sha256(path)
        assert HEX64_REGEX.match(actual_hash), f"Hash {actual_hash} is not valid lowercase 64-hex!"
        assert actual_hash == expected_hash, f"Hash mismatch for {filename}: expected {expected_hash}, got {actual_hash}"


def test_canonical_maritime_benchmark_consistency():
    """Gate 2: Verify canonical 10-observation maritime benchmark and mathematical identity."""
    json_path = BASE_DIR / "reports/v3/p14d_diagnostics/p14f_canonical_insat_maritime_benchmark.json"
    assert json_path.is_file(), "Canonical benchmark JSON missing"
    
    with open(json_path, "r") as f:
        records = json.load(f)
        
    df = pd.DataFrame(records)
    # 1. Exactly 10 primary eligible maritime observations
    assert len(df) == 10
    
    # 2. Composition: 4 Biparjoy, 4 Amphan, 1 Remal, 1 Fani
    counts = df["cyclone_name"].value_counts()
    assert counts["BIPARJOY"] == 4
    assert counts["AMPHAN"] == 4
    assert counts["REMAL"] == 1
    assert counts["FANI"] == 1
    
    # 3. Mathematical Identity: reported_MAE == mean(abs(truth - prediction))
    for truth_col, err_col, abs_col, model_pred in [
        ("jtwc_wind_kt", "nasa_err_jtwc", "nasa_abs_err_jtwc", "nasa_pred_kt"),
        ("imd_wind_kt", "nasa_err_imd", "nasa_abs_err_imd", "nasa_pred_kt"),
        ("jtwc_wind_kt", "t0_corr_err_jtwc", "t0_corr_abs_err_jtwc", "t0_corr_pred_kt"),
        ("imd_wind_kt", "t0_corr_err_imd", "t0_corr_abs_err_imd", "t0_corr_pred_kt"),
        ("jtwc_wind_kt", "t1_corr_err_jtwc", "t1_corr_abs_err_jtwc", "t1_corr_pred_kt"),
        ("imd_wind_kt", "t1_corr_err_imd", "t1_corr_abs_err_imd", "t1_corr_pred_kt"),
    ]:
        manual_abs_err = np.abs(df[model_pred] - df[truth_col])
        np.testing.assert_allclose(df[abs_col].values, manual_abs_err.values, rtol=1e-5, atol=1e-5)
        reported_mae = float(df[abs_col].mean())
        direct_calc_mae = float(manual_abs_err.mean())
        assert abs(reported_mae - direct_calc_mae) < 1e-6, "MAE calculation identity violated!"
        
    # 4. Check that NASA production baseline matches documented 23.97 kt (JTWC) and 20.87 kt (IMD)
    assert abs(df["nasa_abs_err_jtwc"].mean() - 23.97) < 0.05
    assert abs(df["nasa_abs_err_imd"].mean() - 20.87) < 0.05


def test_five_fold_cross_validation_integrity():
    """Phase 4: Verify 5-fold cross-validation results and strong-cyclone underprediction."""
    res_path = BASE_DIR / "reports/v3/p14d_diagnostics/p14f_5fold_cross_validation_results.json"
    assert res_path.is_file(), "5-fold cross-validation results JSON missing"
    
    with open(res_path, "r") as f:
        res = json.load(f)
        
    assert res["n_total_storms"] == 75
    assert res["n_total_frames"] == 3205
    assert len(res["fold_results"]) == 5
    
    oof = res["overall_oof_metrics"]
    t0_mae = oof["T0_ir1"]["mae"]
    t1_mae = oof["T1_ir_wv"]["mae"]
    base_mae = oof["baseline_median"]["mae"]
    
    # Both beat baseline
    assert t0_mae < base_mae
    assert t1_mae < base_mae
    
    # Severe underprediction rate is measured and severe (>70%)
    assert oof["T0_ir1"]["severe_underpred_fraction"] > 0.70
    assert oof["T1_ir_wv"]["severe_underpred_fraction"] > 0.70
    
    # Tier breakdown shows monotonic error increase with intensity
    tiers = oof["T0_ir1"]["tiers"]
    assert tiers["lt65"]["mae"] < tiers["ge65_89"]["mae"]
    assert tiers["ge65_89"]["mae"] < tiers["ge90_114"]["mae"]
    assert tiers["ge90_114"]["mae"] < tiers["ge115"]["mae"]
