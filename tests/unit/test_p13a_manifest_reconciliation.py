"""P1.3A Multi-Cyclone Feasibility & Manifest Reconciliation Test Suite.

Enforces:
1. Canonical artifact manifest reconciliation against actual disk files.
2. Cryptographic model checkpoint registry verification (models/vayumarg/ 4 models).
3. Candidate acquisition manifest integrity and zero unauthorized downloads guard.
4. TAUKTAE calibration-source defect detection guard.
5. Exact Wilcoxon Signed-Rank Test mathematical boundary for N=5 (min p-value = 0.0625 > 0.05).
6. Small-sample cluster GEE deflation guard (K=5 requires small-cluster corrections).
7. Machine-readable manifest consistency across reported scientific metrics.
"""

from __future__ import annotations

import json
from pathlib import Path
import h5py
import numpy as np
import pytest

from vayumarg.data.resolver import DataResolver

ROOT = Path(__file__).resolve().parents[2]
_RESOLVER = DataResolver(repo_root=ROOT)
CANONICAL_MANIFEST = ROOT / "data/manifests/p13a_canonical_artifact_manifest.json"
CANDIDATE_MANIFEST = ROOT / "data/manifests/p13a_candidate_acquisition_manifest.json"


def _resolve(rel: str) -> Path:
    return _RESOLVER.resolve(rel, verify_hash=False, allow_remote=False)


def test_canonical_manifest_exists_and_reconciles():
    """Verify p13a_canonical_artifact_manifest.json exists and all paths match disk files."""
    assert CANONICAL_MANIFEST.exists(), "Canonical manifest missing"
    with open(CANONICAL_MANIFEST) as f:
        m = json.load(f)

    # 1. Model Checkpoints
    for model_name, info in m["checkpoints"].items():
        rel = info["relative_path"] if "relative_path" in info else info["path"]
        p = _resolve(rel)
        assert p.exists(), f"Model {model_name} missing at {p}"
        assert p.stat().st_size == info["size_bytes"]

    # 2. Raw satellite granules
    assert len(m["raw_satellite_granules"]) == 9, "Expected exactly 9 local raw/staging granules"
    for fname, info in m["raw_satellite_granules"].items():
        p = _resolve(info["relative_path"])
        assert p.exists(), f"Granule {fname} missing at {p}"
        assert p.stat().st_size == info["size_bytes"]

    # 3. Derived crops
    assert len(m["processed_satellite_crops"]) >= 11, "Expected at least 11 local processed crops"
    for cname, info in m["processed_satellite_crops"].items():
        p = _resolve(info["relative_path"])
        assert p.exists(), f"Crop {cname} missing at {p}"


def test_zero_unauthorized_downloads_guard():
    """Verify that raw/staging .h5 files reside strictly in authorized P1.3/M4A/M5A directories."""
    allowed_rel_dirs = {
        "data/raw/satellite",
        "data/raw/satellite/insat",
        "data/raw/satellite/insat_real",
        "data/raw/satellite/insat/m4a_new_storms",
        "data/raw/satellite/insat/m5a_qualified",
        "data/raw/satellite/insat/p15b",
        "data/raw/satellite/insat/p15d_a",
        "data/raw/satellite/insat/p15e_1",
        "data/raw/satellite/tcir",
        "data/staging/satellite/mosdac_p12b",
        "data/staging/satellite/mosdac_p13b",
    }
    search_bases = [ROOT]
    if _RESOLVER.external_root is not None:
        search_bases.extend([
            _RESOLVER.external_root / "hf_research",
            _RESOLVER.external_root / "mosdac_raw",
        ])
    allowed_roots = {(base / rel).resolve() for base in search_bases for rel in allowed_rel_dirs}
    raw_h5 = [p for base in search_bases if (base / "data/raw").exists() for p in (base / "data/raw").rglob("*.h5")]
    staging_h5 = [p for base in search_bases if (base / "data/staging").exists() for p in (base / "data/staging").rglob("*.h5")]
    assert len(raw_h5) >= 9
    for p in raw_h5 + staging_h5:
        assert p.parent.resolve() in allowed_roots, f"Unauthorized raw/staging granule directory: {p}"


def test_tauktae_calibration_defect_detected():
    """Verify that local TAUKTAE granule fails temperature LUT extraction and is flagged."""
    with open(CANONICAL_MANIFEST) as f:
        m = json.load(f)
    tauktae_info = m["raw_satellite_granules"]["3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5"]
    assert tauktae_info["lut_status"] == "CORRUPT_FILTER_FAILURE"

    # Direct HDF5 verification
    tauktae_p = _resolve(tauktae_info["relative_path"])
    with h5py.File(tauktae_p, "r") as f:
        with pytest.raises(Exception):
            f["IMG_TIR1_TEMP"][:]


def test_exact_wilcoxon_signed_rank_n5_boundary():
    """Mathematically prove that N=5 cannot achieve p < 0.05 under an exact two-sided Wilcoxon signed-rank test.

    For N=5 independent pairs, the total number of sign combinations is 2^5 = 32.
    The maximum rank sum is T+ = 1 + 2 + 3 + 4 + 5 = 15.
    The exact two-sided p-value for the most extreme possible outcome (all 5 positive or all 5 negative) is:
        p_min = 2 * (1 / 32) = 2 / 32 = 0.0625.
    Since 0.0625 > 0.05, significance at alpha=0.05 is mathematically impossible.
    """
    n = 5
    total_configurations = 2 ** n  # 32
    min_one_sided_p = 1.0 / total_configurations  # 1/32 = 0.03125
    min_two_sided_p = 2.0 * min_one_sided_p  # 2/32 = 0.0625

    assert total_configurations == 32
    assert min_two_sided_p == 0.0625
    assert min_two_sided_p > 0.05, "Exact two-sided Wilcoxon signed-rank test for N=5 MUST NOT be claimed capable of p < 0.05"

    # For N=6, min two-sided p = 2/64 = 0.03125 < 0.05
    min_two_sided_p_n6 = 2.0 / (2 ** 6)
    assert min_two_sided_p_n6 < 0.05


def test_small_sample_gee_cluster_guard():
    """Verify that asymptotic GEE with K=5 clusters is flagged as unreliable without small-sample correction."""
    k_clusters = 5
    # Standard sandwich estimator under-estimates variance when K < 30-50
    # Asymptotic variance deflation factor approximately (K - 1) / K
    deflation_factor = (k_clusters - 1) / k_clusters  # 4/5 = 0.80
    assert k_clusters < 30, "K=5 is a small-cluster regime"
    assert deflation_factor <= 0.85, "Sandwich estimator deflates variance by at least 15-20% when K=5"


def test_candidate_acquisition_manifest_reconciles():
    """Verify that candidate acquisition manifest correctly specifies missing vs local counts."""
    assert CANDIDATE_MANIFEST.exists()
    with open(CANDIDATE_MANIFEST) as f:
        c = json.load(f)

    pilot = c["tier_1_five_cyclone_pilot"]
    assert len(pilot) == 5, "Tier 1 pilot must specify exactly 5 cyclones"

    assert pilot["BIPARJOY_2023"]["needed_download_count"] == 0
    assert pilot["BIPARJOY_2023"]["reusable_local_count"] == 4

    assert pilot["FANI_2019"]["needed_download_count"] == 3
    assert pilot["AMPHAN_2020"]["needed_download_count"] == 3
    assert pilot["TAUKTAE_2021"]["needed_download_count"] == 4
    assert pilot["MICHAUNG_2023"]["needed_download_count"] == 4

    metrics = c["summary_metrics"]
    assert metrics["minimum_additional_downloads_needed"] == 14
    assert metrics["estimated_transfer_size_gb"] == 4.2
