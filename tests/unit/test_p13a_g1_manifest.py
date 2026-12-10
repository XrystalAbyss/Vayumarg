"""Focused, intentionally mutation-sensitive P1.3A-G1 metadata tests."""
from __future__ import annotations
import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/verification/verify_p13a_g1.py'
spec = importlib.util.spec_from_file_location('p13a_g1_validator', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
M = json.loads((ROOT / 'data/manifests/p13a_g1_verified_acquisition_candidates.json').read_text())


def test_seed_manifest_passes_static_validation():
    assert mod.validate_manifest(M) == []


def test_corrected_reports_match_machine_facts():
    assert mod.validate_reports(M, ROOT) == []


def test_malformed_hash_rejected():
    x = copy.deepcopy(M)
    x['canonical_checkpoints'][1]['sha256'] = 'WJ' * 32
    assert any('SHA' in v for v in mod.validate_manifest(x))


def test_incorrect_model_name_rejected():
    x = copy.deepcopy(M)
    x['canonical_checkpoints'][0]['path'] = 'models/checkpoints/best_model.pt'
    assert any('wrong path' in v for v in mod.validate_manifest(x))


def test_frozen_geometry_mutation_rejected():
    x = copy.deepcopy(M)
    x['frozen_geometry']['crop_shape'] = [256,256]
    assert any('geometry' in v for v in mod.validate_manifest(x))


def test_unverified_catalog_id_must_not_be_filled():
    x = copy.deepcopy(M)
    x['candidate_granules'][0]['catalog_record_id'] = 123456789
    assert any('inconsistent' in v for v in mod.validate_manifest(x))


def test_false_catalog_verified_without_evidence_rejected():
    x = copy.deepcopy(M)
    x['candidate_granules'][0]['catalog_status'] = 'CATALOG_VERIFIED'
    assert any('verified claim missing' in v for v in mod.validate_manifest(x))


def test_scenario_download_count_mutation_rejected():
    x = copy.deepcopy(M)
    x['scenarios'][0]['conditional_missing_count'] = 13
    assert any('arithmetic' in v for v in mod.validate_manifest(x))


def test_duplicate_candidate_id_rejected():
    x = copy.deepcopy(M)
    x['candidate_granules'][1]['candidate_id'] = x['candidate_granules'][0]['candidate_id']
    assert any('duplicate' in v for v in mod.validate_manifest(x))


def test_no_download_authorization_in_manifest():
    assert not M['acquisition_ready']
    assert all(c['permission_to_download'] is False for c in M['candidate_granules'])
