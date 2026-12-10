"""Non-destructive Gate 6 tests for Vayumarg S1 DataResolver & HF Private Archive scripts."""

from __future__ import annotations

import csv
import hashlib
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts/storage_migration"))

from generate_manifest import build_manifest  # noqa: E402
from vayumarg.data.resolver import (  # noqa: E402
    DataResolver,
    HashMismatchError,
    OfflineAssetUnavailableError,
    PathTraversalError,
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_local_dataset_path_works_and_verifies_hash(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    target = repo / "data/processed/sample.h5"
    target.parent.mkdir(parents=True)
    payload = b"valid-hdf5-payload"
    target.write_bytes(payload)

    resolver = DataResolver(repo_root=repo, cache_dir=tmp_path / "cache")
    resolved = resolver.resolve("data/processed/sample.h5", expected_sha256=_sha256(payload), allow_remote=False)
    assert resolved == target.resolve()


def test_simulated_missing_local_restores_and_caches(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    cache = tmp_path / "cache"
    payload = b"remote-tcir-chunk"
    digest = _sha256(payload)
    calls: list[tuple[str, str | None]] = []

    def fake_fetch(rel: str, part_dest: Path, rev: str | None) -> Path:
        calls.append((rel, rev))
        part_dest.write_bytes(payload)
        return part_dest

    resolver = DataResolver(repo_root=repo, cache_dir=cache, hf_revision="rev-pin-1", fetcher=fake_fetch)
    p1 = resolver.resolve("data/raw/satellite/tcir/TCIR-ATLN.h5", expected_sha256=digest)
    assert p1.is_file()
    assert p1.read_bytes() == payload
    assert not p1.with_name(p1.name + ".part").exists()

    # Second call uses cache without calling fetcher again
    p2 = resolver.resolve("data/raw/satellite/tcir/TCIR-ATLN.h5", expected_sha256=digest)
    assert p2 == p1
    assert len(calls) == 1
    assert calls[0][1] == "rev-pin-1"


def test_offline_unavailable_raises_clear_error(tmp_path: Path) -> None:
    resolver = DataResolver(repo_root=tmp_path / "repo", cache_dir=tmp_path / "cache")
    with pytest.raises(OfflineAssetUnavailableError, match="offline mode"):
        resolver.resolve("data/raw/satellite/tcir/missing.h5", allow_remote=False)

    with pytest.raises(OfflineAssetUnavailableError, match="VAYUMARG_HF_ARCHIVE_REPO"):
        resolver.resolve("data/raw/satellite/tcir/missing.h5", allow_remote=True)


def test_hash_mismatch_rejected_and_temp_cleaned(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    cache = tmp_path / "cache"

    def corrupt_fetch(_rel: str, part_dest: Path, _rev: str | None) -> Path:
        part_dest.write_bytes(b"corrupted-bytes")
        return part_dest

    resolver = DataResolver(repo_root=repo, cache_dir=cache, fetcher=corrupt_fetch)
    with pytest.raises(HashMismatchError, match="SHA-256"):
        resolver.resolve("data/raw/satellite/tcir/bad.h5", expected_sha256="0" * 64)

    assert not (cache / "data/raw/satellite/tcir/bad.h5").exists()
    assert not (cache / "data/raw/satellite/tcir/bad.h5.part").exists()


def test_partial_download_recovery_and_atomic_replace(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    cache = tmp_path / "cache"
    part = cache / "data/processed/crops.h5.part"
    part.parent.mkdir(parents=True)
    part.write_bytes(b"stale-partial-data")

    payload = b"complete-recovered-data"

    def resume_fetch(_rel: str, part_dest: Path, _rev: str | None) -> Path:
        assert part_dest.exists()
        part_dest.write_bytes(payload)
        return part_dest

    resolver = DataResolver(repo_root=repo, cache_dir=cache, fetcher=resume_fetch)
    resolved = resolver.resolve("data/processed/crops.h5", expected_sha256=_sha256(payload))
    assert resolved.read_bytes() == payload
    assert not part.exists()


def test_cache_eviction_respects_pinned_in_use_files(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    cache = tmp_path / "cache"
    resolver = DataResolver(repo_root=repo, cache_dir=cache, max_cache_bytes=25)

    f_old_pinned = cache / "a_old_pinned.bin"
    f_mid_free = cache / "b_mid_free.bin"
    f_old_pinned.parent.mkdir(parents=True)
    f_old_pinned.write_bytes(b"1" * 15)
    f_mid_free.write_bytes(b"2" * 15)
    os.utime(f_old_pinned, (1000, 1000))
    os.utime(f_mid_free, (2000, 2000))

    with resolver.pin(f_old_pinned):
        evicted = resolver.evict_cache()

    assert "b_mid_free.bin" in evicted
    assert f_old_pinned.exists()
    assert not f_mid_free.exists()


@pytest.mark.parametrize("bad_path", ["../secret.txt", "../../etc/passwd", "/abs/path.h5", "C:\\Windows\\win.ini", ""])
def test_path_traversal_rejected(tmp_path: Path, bad_path: str) -> None:
    resolver = DataResolver(repo_root=tmp_path / "repo", cache_dir=tmp_path / "cache")
    with pytest.raises(PathTraversalError):
        resolver.resolve(bad_path, allow_remote=False)


def test_offline_demo_assets_resolve_locally() -> None:
    resolver = DataResolver(repo_root=REPO)
    demo_assets = [
        "data/processed/satellite/crops/BIPARJOY_20230612_2058_MULTICHANNEL.h5",
        "data/processed/satellite/crops/REMAL_20240526_1802_MULTICHANNEL.h5",
        "data/processed/satellite/crops/ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
        "data/raw/ibtracs_ni_v04r01.csv",
    ]
    for rel in demo_assets:
        p = resolver.resolve(rel, verify_hash=False, allow_remote=False)
        assert p.is_file(), f"Required offline demo asset missing: {rel}"


def test_manifest_excludes_restricted_mosdac_granules(tmp_path: Path) -> None:
    inv = tmp_path / "inv.csv"
    out = tmp_path / "manifest.json"
    with inv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=[
                "relative_path",
                "logical_bytes",
                "allocated_bytes",
                "sha256",
                "classification",
                "dataset_identity",
                "runtime_referenced",
                "notes",
            ],
        )
        w.writeheader()
        w.writerow(
            {
                "relative_path": "data/raw/satellite/insat/raw.h5",
                "logical_bytes": "1000",
                "allocated_bytes": "1000",
                "sha256": "a" * 64,
                "classification": "RESTRICTED_DO_NOT_UPLOAD",
                "dataset_identity": "mosdac_raw_l1b_l1c",
                "runtime_referenced": "False",
                "notes": "restricted",
            }
        )
        w.writerow(
            {
                "relative_path": "data/raw/satellite/tcir/TCIR-ATLN.h5",
                "logical_bytes": "2000",
                "allocated_bytes": "2000",
                "sha256": "b" * 64,
                "classification": "RESEARCH_ON_DEMAND",
                "dataset_identity": "tcir_ntu_typhoon_corpus",
                "runtime_referenced": "False",
                "notes": "eligible",
            }
        )
    m = build_manifest(inventory_csv=inv, output_json=out, hf_repo_id="user/Vayumarg-Research-Archive")
    assert m["eligible_file_count"] == 1
    assert m["excluded_restricted_count"] == 1
    assert m["files"][0]["relative_path"] == "data/raw/satellite/tcir/TCIR-ATLN.h5"
