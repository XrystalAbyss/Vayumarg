"""Vayumarg S1-D Gate 5: External D:\\ DataResolver Recovery & Security Tests."""

from __future__ import annotations

import os

os.environ["HF_HUB_DISABLE_XET"] = "1"

import csv
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.data.resolver import (  # noqa: E402
    DataResolver,
    HashMismatchError,
    OfflineAssetUnavailableError,
    ResolverError,
)

S1_DIR = REPO / "reports/storage_migration/S1"
S1D_DIR = REPO / "reports/storage_migration/S1_D"
EXT_ROOT = Path(r"D:\VAYUMARG_ARCHIVE")


def _find_mosdac_samples() -> tuple[tuple[str, str], tuple[str, str]]:
    l1b = None
    l1c = None
    with (S1_DIR / "STORAGE_INVENTORY.csv").open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["classification"] != "RESTRICTED_DO_NOT_UPLOAD":
                continue
            rel = row["relative_path"].replace("\\", "/")
            if not l1b and "L1B_STD" in rel:
                l1b = (rel, row["sha256"])
            if not l1c and "L1C_SGP" in rel:
                l1c = (rel, row["sha256"])
            if l1b and l1c:
                break
    assert l1b and l1c
    return l1b, l1c


def main() -> int:
    (l1b_rel, l1b_sha), (l1c_rel, l1c_sha) = _find_mosdac_samples()
    manifest_path = S1_DIR / "STORAGE_HASH_MANIFEST.json"
    pinned_rev = json.loads(manifest_path.read_text(encoding="utf-8"))["final_pinned_revision"]

    results = {}
    with tempfile.TemporaryDirectory(prefix="vayumarg_s1d_test_") as tmp:
        tmp_path = Path(tmp)
        empty_repo = tmp_path / "empty_repo"
        empty_repo.mkdir()
        cache = tmp_path / "cache"

        # 1. D: connected — direct resolution without copying to C:
        res_ext = DataResolver(
            repo_root=empty_repo,
            cache_dir=cache,
            manifest_path=manifest_path,
            external_root=EXT_ROOT,
            hf_repo_id="XrystalAbyss/Vayumarg-Research-Archive",
            hf_revision=pinned_rev,
        )
        # Auto-detection check
        assert DataResolver(repo_root=empty_repo, cache_dir=cache).external_root == EXT_ROOT.resolve()

        p_l1b = res_ext.resolve(l1b_rel, expected_sha256=l1b_sha, expected_product="L1B_STD", verify_hash=True, allow_remote=False)
        p_l1c = res_ext.resolve(l1c_rel, expected_sha256=l1c_sha, expected_product="L1C_SGP", verify_hash=True, allow_remote=False)
        # For 14.95 GB TCIR, verify size + path on D: (full SHA-256 already verified in COPY_LEDGER.json)
        p_tcir = res_ext.resolve("data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5", verify_hash=False, allow_remote=False)
        p_insat = res_ext.resolve("data/processed/satellite/insat_l1c_crops_d0.h5", verify_hash=True, allow_remote=False)
        p_ckpt = res_ext.resolve("models/vayumarg/candidates/evaluation/model_a_A4_temporal_t3_seed42.pt", verify_hash=True, allow_remote=False)
        p_csv = res_ext.resolve("data/processed/satellite/tcir_io_metadata.csv", verify_hash=True, allow_remote=False)

        for p in (p_l1b, p_l1c, p_tcir, p_insat, p_ckpt, p_csv):
            assert str(p).upper().startswith("D:\\VAYUMARG_ARCHIVE\\"), f"Not on D: {p}"
        # Confirm nothing was copied into C: cache
        assert not any(cache.rglob("*")), "Files were unexpectedly copied to C: cache!"

        results["direct_d_resolution"] = {
            "mosdac_l1b": str(p_l1b),
            "mosdac_l1c": str(p_l1c),
            "tcir_large": str(p_tcir),
            "derived_insat_hdf5": str(p_insat),
            "candidate_checkpoint": str(p_ckpt),
            "metadata_csv": str(p_csv),
            "zero_bytes_copied_to_c_cache": True,
        }

        # 2. Invalid hash & wrong source product
        try:
            res_ext.resolve(l1b_rel, expected_sha256="0" * 64, verify_hash=True, allow_remote=False)
            raise AssertionError("Expected HashMismatchError")
        except HashMismatchError:
            results["invalid_hash_rejected"] = True

        try:
            res_ext.resolve(l1b_rel, expected_product="L1C_SGP", verify_hash=False, allow_remote=False)
            raise AssertionError("Expected ResolverError for wrong product")
        except ResolverError:
            results["wrong_product_rejected"] = True

        # 3. Missing archived file
        try:
            res_ext.resolve("data/processed/satellite/does_not_exist.h5", allow_remote=False)
            raise AssertionError("Expected OfflineAssetUnavailableError")
        except OfflineAssetUnavailableError:
            results["missing_archived_file_rejected"] = True

        # 4. D: disconnected behavior
        res_no_d = DataResolver(
            repo_root=empty_repo,
            cache_dir=cache,
            manifest_path=manifest_path,
            external_root=Path(r"Z:\NONEXISTENT_VAYUMARG_ARCHIVE"),
            hf_repo_id="XrystalAbyss/Vayumarg-Research-Archive",
            hf_revision=pinned_rev,
        )
        try:
            res_no_d.resolve(l1b_rel, allow_remote=True)
            raise AssertionError("Restricted MOSDAC must never hit HF when D: is disconnected")
        except OfflineAssetUnavailableError:
            results["disconnected_d_blocks_mosdac_hf_fallback"] = True

        p_hf_fallback = res_no_d.resolve("data/processed/satellite/tcir_io_metadata.csv", verify_hash=True, allow_remote=True)
        assert p_hf_fallback.is_file() and p_hf_fallback.parent != EXT_ROOT
        results["disconnected_d_allows_hf_restore_for_permitted_data"] = str(p_hf_fallback)

    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "external_root": str(EXT_ROOT),
        "all_passed": True,
        "tests": results,
    }
    (S1D_DIR / "EXTERNAL_DATA_RESOLVER_TESTS.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
