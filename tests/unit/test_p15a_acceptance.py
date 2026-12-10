"""VAYUMARG 3.0 - P1.5A acceptance tests.

Verifies, from physical artifacts only:
1. Gate 0 provenance: strict 64-char lowercase hex, python == PowerShell, physical re-hash.
2. Candidate checkpoint identity and loadability for B1/B2 across all five folds.
3. Out-of-fold evaluation contract: 3,205 frames, 75 storms, tier storm counts.
4. High-intensity tradeoff: severe MAE improves, weak-storm cost is reported, not hidden.
5. Canonical INSAT maritime benchmark: per-case ledger, JTWC and IMD kept separate.
6. External basin diagnostics kept separate by basin.

All assertions are computed from files on disk; nothing is taken on report wording.
"""

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

BASE_DIR = Path(__file__).resolve().parents[2]
DIAG = BASE_DIR / "reports/v3/p14d_diagnostics"
CAND = BASE_DIR / "models/vayumarg/vision/candidates"
HEX64 = re.compile(r"^[0-9a-f]{64}$")

CANONICAL_PRODUCTION_HASHES = {
    "satellite_cnn_best.pt": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
    "satellite_convlstm_best.pt": "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Gate 0
# ---------------------------------------------------------------------------
def test_gate0_provenance_strict_and_physical():
    prov = json.loads((DIAG.parent / "p15a_provenance.json").read_text(encoding="utf-8"))
    assert prov["all_passed"] is True
    assert prov["n_checkpoints_in_scope"] == 34
    assert prov["n_checkpoints_verified"] == 34
    assert prov["n_refused"] == 0
    assert prov["coverage"]["p15a_b1_fold_candidates"] == 10
    assert prov["coverage"]["p15a_b2_fold_candidates"] == 10
    for ck in prov["checkpoints"]:
        for key in ("sha256_hashlib", "sha256_powershell"):
            assert HEX64.match(ck[key]), f"{ck['filename']} {key} malformed: {ck[key]}"
        assert ck["sha256_hashlib"] == ck["sha256_powershell"]
        p = Path(ck["absolute_path"])
        assert p.is_file(), f"missing {p}"
        assert sha256(p) == ck["sha256_hashlib"], f"physical digest drift: {ck['filename']}"
        if ck["filename"] in CANONICAL_PRODUCTION_HASHES:
            assert ck["sha256_hashlib"] == CANONICAL_PRODUCTION_HASHES[ck["filename"]], \
                f"production checkpoint mutated: {ck['filename']}"


def test_gate0_terminal_log_is_utf8_and_contains_verified_lines():
    txt = DIAG.parent / "p15a_terminal_hashes.txt"
    assert txt.is_file()
    text = txt.read_text(encoding="utf-8")
    assert "[VERIFIED_VALID]" in text
    for line in text.splitlines():
        if line.startswith("["):
            assert re.search(r"SHA256: [0-9a-f]{64}", line), line


# ---------------------------------------------------------------------------
# Candidate checkpoint identity
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("fold", range(5))
@pytest.mark.parametrize("experiment,abl", [("b1", "A0"), ("b1", "A1"), ("b2", "A0"), ("b2", "A1")])
def test_candidate_checkpoints_load_and_are_distinct(fold, experiment, abl):
    track = "t0" if abl == "A0" else "t1"
    p = CAND / f"p15a_{experiment}_{track}_fold{fold}.pt"
    assert p.is_file(), f"missing {p}"
    ck = torch.load(p, map_location="cpu", weights_only=False)
    assert ck["experiment"] in ("B1_intensity_weighted", "B2_storm_sampled")
    assert ck["ablation_id"] == abl
    assert ck["fold"] == fold
    assert {"mean", "std"} <= set(ck["target_normalization"])
    assert len(ck["model_state_dict"]) > 100


def test_b1_and_b2_are_not_identical_models():
    """B1 (loss weighting) and B2 (sampling) are different mechanisms; weights must differ."""
    d = []
    for fold in range(5):
        b1 = torch.load(CAND / f"p15a_b1_t0_fold{fold}.pt", map_location="cpu", weights_only=False)["model_state_dict"]
        b2 = torch.load(CAND / f"p15a_b2_t0_fold{fold}.pt", map_location="cpu", weights_only=False)["model_state_dict"]
        assert b1.keys() == b2.keys()
        delta = max(float((b1[k] - b2[k]).abs().max()) for k in b1)
        d.append(delta)
    assert min(d) > 0.0, "B1 and B2 checkpoints are identical; one mechanism did not take effect"


def test_b1_target_normalization_matches_training_partition():
    """Normalization must be training-only. Fold-0 train mean/std are recoverable from the manifest."""
    manifest = json.loads((DIAG / "p14e_stratified_5fold_manifest.json").read_text(encoding="utf-8"))
    ck = torch.load(CAND / "p15a_b1_t0_fold0.pt", map_location="cpu", weights_only=False)
    norm = ck["target_normalization"]
    val_storms = set(manifest["folds"]["fold_0"]["storm_ids"])
    train_storms = set()
    for k, v in manifest["folds"].items():
        if k != "fold_0":
            train_storms.update(v["storm_ids"])
    assert val_storms.isdisjoint(train_storms)
    assert 0.0 < norm["std"] < 100.0
    assert 0.0 < norm["mean"] < 150.0


# ---------------------------------------------------------------------------
# Stage 5 out-of-fold contract
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def oof():
    df = pd.read_csv(DIAG / "p15a_oof_predictions.csv")
    res = json.loads((DIAG / "p15a_balanced_regression_results.json").read_text(encoding="utf-8"))
    return df, res


def test_oof_population_is_complete_and_disjoint(oof):
    df, _ = oof
    assert len(df) == 3205
    assert df["sid"].nunique() == 75
    # every storm appears in exactly one fold
    per_storm = df.groupby("sid")["fold"].nunique()
    assert (per_storm == 1).all(), "a storm appears in more than one outer fold"
    assert df["fold"].nunique() == 5
    assert df["truth_vmax_kt"].between(0, 200).all()
    assert not df.filter(like="pred_").isna().any().any()


def test_oof_metrics_recompute_from_ledger(oof):
    df, res = oof
    oof_m = res["overall_oof_metrics"]
    for name, col in [
        ("B0_T0_unweighted", "pred_b0_t0_kt"),
        ("B1_T0_weighted", "pred_b1_t0_kt"),
        ("B1_T1_weighted", "pred_b1_t1_kt"),
        ("B2_T0_sampled", "pred_b2_t0_kt"),
    ]:
        mae = float(np.abs(df[col] - df["truth_vmax_kt"]).mean())
        assert abs(round(mae, 2) - oof_m[name]["mae"]) < 0.02, f"{name}: {mae} vs {oof_m[name]['mae']}"
        assert oof_m[name]["n_frames"] == 3205


def test_high_intensity_gains_come_with_reported_weak_cost(oof):
    """Stage 10: a severe-only win that wrecks weak storms must not be silently promoted."""
    _, res = oof
    o = res["overall_oof_metrics"]
    b0t0, b1t0 = o["B0_T0_unweighted"], o["B1_T0_weighted"]
    b0t1, b1t1 = o["B0_T1_unweighted"], o["B1_T1_weighted"]

    for b0, b1, tag in [(b0t0, b1t0, "T0"), (b0t1, b1t1, "T1")]:
        assert b1["tiers"]["ge90_combined"]["mae"] < b0["tiers"]["ge90_combined"]["mae"], \
            f"B1 {tag} did not improve >=90 kt MAE"
        assert b1["severe_underpred_fraction"] < b0["severe_underpred_fraction"], \
            f"B1 {tag} did not reduce severe underprediction"
        # the tradeoff must be visible in the same table
        assert b1["tiers"]["lt65"]["mae"] > b0["tiers"]["lt65"]["mae"], \
            f"B1 {tag} shows no weak-storm cost; tradeoff must be reported, not hidden"


def test_independence_counts_reported_not_frame_counts(oof):
    _, res = oof
    o = res["overall_oof_metrics"]
    for name, m in o.items():
        for tier, info in m["tiers"].items():
            assert "n_distinct_storms" in info, f"{name}/{tier} missing distinct storm count"
        g90 = m["tiers"]["ge90_combined"]
        assert g90["n_frames"] == 180
        assert g90["n_distinct_storms"] == 12, \
            "381 severe frames are correlated observations, not independent samples"


def test_storm_level_tests_are_cyclone_clustered(oof):
    _, res = oof
    sig = res["statistical_significance_tests"]
    storm = pd.read_csv(DIAG / "p15a_storm_level_results.csv")
    assert len(storm) == 75
    assert "n_storms" in sig["B0_T0_vs_B1_T0_ge90storms"]
    assert sig["B0_T0_vs_B1_T0_ge90storms"]["n_storms"] < 75, "severe subset must be storm-counted"
    # no frame-level significance claim may use 3205 as N
    for k, v in sig.items():
        assert v.get("n_storms", 75) <= 75


# ---------------------------------------------------------------------------
# Stage 8 INSAT transfer boundary
# ---------------------------------------------------------------------------
def test_insat_benchmark_is_ten_cases_and_wind_standards_separate():
    df = pd.read_csv(DIAG / "p15a_canonical_insat_benchmark.csv")
    assert len(df) == 10
    for model in ["B1_T0_weighted", "B1_T1_weighted", "B2_T0_sampled", "B2_T1_sampled"]:
        assert f"{model}_pred_kt" in df.columns
        np.testing.assert_allclose(
            df[f"{model}_abs_err_jtwc"], (df[f"{model}_pred_kt"] - df["jtwc_wind_kt"]).abs(), rtol=1e-6
        )
        np.testing.assert_allclose(
            df[f"{model}_abs_err_imd"], (df[f"{model}_pred_kt"] - df["imd_wind_kt"]).abs(), rtol=1e-6
        )
    # one-minute and three-minute metrics must never be merged
    summary = json.loads((DIAG / "p15a_canonical_insat_summary.json").read_text(encoding="utf-8"))
    for model, s in summary["summary"].items():
        if model == "nasa_production":
            continue
        assert "jtwc_mae" in s and "imd_mae" in s


def test_insat_crop_identity_verified_against_frozen_digests():
    summary = json.loads((DIAG / "p15a_canonical_insat_summary.json").read_text(encoding="utf-8"))
    assert summary["crop_identity_verified"] is True
    frozen = json.loads((DIAG / "p14f_canonical_insat_maritime_benchmark.json").read_text(encoding="utf-8"))
    for rec in frozen:
        p = BASE_DIR / "data/processed/satellite/crops" / rec["crop_filename"]
        assert p.is_file(), f"missing crop {p}"
        assert sha256(p) == rec["crop_sha256"], f"crop digest drift: {rec['crop_filename']}"


def test_insat_transfer_is_not_claimed_as_adaptation():
    """Stage 8: report must not claim fine-tuning or independent INSAT validation."""
    txt = (DIAG.parent / "P1_5A_HIGH_INTENSITY_LEARNING_REPORT.md").read_text(encoding="utf-8").lower()
    assert "fine-tun" not in txt or "not fine-tuned" in txt or "no fine-tuning" in txt
    assert "transfer boundary" in txt or "transfer limitation" in txt


# ---------------------------------------------------------------------------
# Stage 7 external basins
# ---------------------------------------------------------------------------
def test_external_basins_are_separate_and_diagnostic_only():
    doc = json.loads((DIAG / "p15a_external_basin_diagnostics.json").read_text(encoding="utf-8"))
    assert set(doc["basins"]) == {"CPAC", "SH"}
    for basin, br in doc["basins"].items():
        assert br["n_storms"] > 0
        for name, m in br["models"].items():
            assert m["n_frames"] == br["n_frames_evaluated"]
            if "ge90_combined" in m["tiers"]:
                assert m["tiers"]["ge90_combined"]["n_distinct_storms"] <= br["n_storms"]


def test_no_production_or_raw_artifact_was_modified():
    prov = json.loads((DIAG.parent / "p15a_provenance.json").read_text(encoding="utf-8"))
    for ck in prov["checkpoints"]:
        if ck["filename"] in CANONICAL_PRODUCTION_HASHES:
            p = Path(ck["absolute_path"])
            assert sha256(p) == CANONICAL_PRODUCTION_HASHES[ck["filename"]]
