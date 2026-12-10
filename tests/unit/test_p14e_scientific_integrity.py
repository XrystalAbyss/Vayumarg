"""P1.4E Scientific Integrity, High-Intensity Evaluation & Governance Tests."""

import hashlib
import json
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parents[2]
FROZEN_NASA_HASH = "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"


def test_governance_no_promotion_enforcement():
    """Ensure production checkpoint remains unaltered and unpromoted."""
    prod_path = BASE_DIR / "models/vayumarg/vision/satellite_cnn_best.pt"
    assert prod_path.is_file(), "Production checkpoint missing"
    
    with open(prod_path, "rb") as f:
        actual_hash = hashlib.sha256(f.read()).hexdigest()
    assert actual_hash == FROZEN_NASA_HASH, "Production checkpoint was tampered with!"


def test_external_evaluation_manifest_integrity():
    """Verify external high-intensity evaluation manifest exists and covers CPAC and SH."""
    manifest_path = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_external_high_intensity_manifest.json"
    assert manifest_path.is_file(), "External high intensity manifest missing"
    with open(manifest_path, "r") as f:
        data = json.load(f)
    assert "cpac" in data and "sh" in data
    assert data["cpac"]["n_storms"] == 19
    assert data["cpac"]["n_frames_total"] == 1479
    assert data["sh"]["n_storms"] == 330
    assert data["sh"]["n_frames_total"] == 18434
    assert data["sh"]["n_frames_ge65"] == 4255


def test_spatial_fov_experiment_consistency():
    """Verify spatial FOV results file and test degradation when TCIR is cropped to 800 km."""
    fov_path = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_spatial_fov_experiment.json"
    assert fov_path.is_file(), "Spatial FOV experiment results missing"
    with open(fov_path, "r") as f:
        data = json.load(f)
    part_a = data["part_a_tcir_fov"]
    assert part_a["T0_1560km_native"]["mae"] == 7.14
    assert part_a["T0_800km_cropped"]["mae"] > part_a["T0_1560km_native"]["mae"]
    assert part_a["T0_800km_cropped"]["bias"] > part_a["T0_1560km_native"]["bias"]


def test_stratified_5fold_manifest_balance():
    """Verify pre-registered 5-fold cross-validation scheme."""
    kfold_path = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_stratified_5fold_manifest.json"
    assert kfold_path.is_file(), "Stratified 5-fold manifest missing"
    with open(kfold_path, "r") as f:
        data = json.load(f)
    assert data["n_storms_total"] == 75
    assert data["n_frames_total"] == 3205
    folds = data["folds"]
    assert len(folds) == 5
    all_sids = set()
    for fold_key, fold_info in folds.items():
        assert fold_info["n_storms"] == 15
        assert fold_info["n_storms_ge90"] >= 2
        for sid in fold_info["storm_ids"]:
            assert sid not in all_sids, f"Storm {sid} duplicated across folds!"
            all_sids.add(sid)
    assert len(all_sids) == 75


def test_multispectral_sensitivity_significance():
    """Verify statistical significance of T1 degradation vs T0."""
    sens_path = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_multispectral_sensitivity_analysis.json"
    assert sens_path.is_file(), "Multispectral sensitivity analysis missing"
    with open(sens_path, "r") as f:
        data = json.load(f)
    stats = data["nio_test_paired_stats"]
    assert stats["n_frames"] == 444
    assert stats["t0_mae"] == 7.14
    assert stats["t1_mae"] == 8.06
    assert stats["mean_delta_ae"] == 0.92
    assert stats["paired_t_pval"] < 0.001
    assert stats["wilcoxon_pval"] < 0.01
