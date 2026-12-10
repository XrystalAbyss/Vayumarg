"""VAYUMARG P1.3A-G1 metadata gate. Read-only, no network or database access.

Usage from repository root:
  python scripts/verification/verify_p13a_g1.py --repo-root . --verify-local
  python scripts/verification/verify_p13a_g1.py --repo-root .  # manifest/report checks only

Exit status: 0 = static metadata valid (not acquisition approval);
             2 = contradictory metadata or local artifact verification failed.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

HEX64 = re.compile(r"^[0-9a-f]{64}$")
EXPECTED = {
    "satellite_cnn_best": ("models/vayumarg/vision/satellite_cnn_best.pt", "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865", [1, 1, 128, 128]),
    "satellite_convlstm_best": ("models/vayumarg/vision/satellite_convlstm_best.pt", "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d", [1, 3, 1, 64, 64]),
    "track_gru_best": ("models/vayumarg/track_gru_best.pt", "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986", [1, 8, 10]),
    "track_hybrid_residual_best": ("models/vayumarg/track_hybrid_residual_best.pt", "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0", [1, 8, 10]),
}
RELEASE_SHA = "51a0a8888aa30df02e070f3511ed27c0e6878919"
REPORTS = ("P1_3A_G1_MANIFEST_CORRECTION.md", "P1_3A_G1_ACQUISITION_READINESS.md")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as reader:
        for block in iter(lambda: reader.read(2 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check_iso_utc(s: str) -> bool:
    if not isinstance(s, str) or not s.endswith("Z"):
        return False
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).utcoffset().total_seconds() == 0
    except (TypeError, ValueError, AttributeError):
        return False


def validate_manifest(m: dict[str, Any]) -> list[str]:
    issues = []
    if m.get("protected_release", {}).get("main_sha") != RELEASE_SHA:
        issues.append("protected main SHA differs from release")
    models = m.get("canonical_checkpoints", [])
    if not isinstance(models, list) or len(models) != 4:
        issues.append("exactly 4 canonical checkpoints required")
        models = []
    seen = set()
    for model in models:
        model_id = model.get("id")
        if model_id in seen:
            issues.append(f"duplicate model {model_id}")
        seen.add(model_id)
        if model_id not in EXPECTED:
            issues.append(f"unexpected model identity {model_id}")
            continue
        want_path, want_sha, want_shape = EXPECTED[model_id]
        if model.get("path") != want_path:
            issues.append(f"wrong path for {model_id}")
        if model.get("sha256") != want_sha or not HEX64.fullmatch(str(model.get("sha256", ""))):
            issues.append(f"wrong or malformed checkpoint SHA for {model_id}")
        if model.get("input_shape") != want_shape:
            issues.append(f"wrong tensor contract for {model_id}")
    if seen != set(EXPECTED):
        issues.append("incomplete canonical model identity set")
    g = m.get("frozen_geometry", {})
    if g.get("crop_shape") != [201, 201] or g.get("convlstm_input_shape") != [1, 3, 1, 64, 64] or g.get("crop_extent_km") != 800 or g.get("nominal_pitch_km") != 4:
        issues.append("frozen image geometry changed")
    if g.get("input_standardization") != {"mean": [0.45], "std": [0.22]}:
        issues.append("frozen ConvLSTM input standardization changed")
    storms = m.get("reported_local_storm_inventory", {})
    candidates = m.get("candidate_granules", [])
    keys = [c.get("candidate_id") for c in candidates]
    if len(keys) != len(set(keys)):
        issues.append("duplicate catalog candidate IDs")
    for c in candidates:
        n = c.get("candidate_id", "?")
        if c.get("storm") not in storms:
            issues.append(f"candidate {n}: unknown storm")
        if not check_iso_utc(c.get("target_slot_utc_unverified")):
            issues.append(f"candidate {n}: invalid timestamp")
        status = c.get("catalog_status")
        if status == "CATALOG_NOT_VERIFIED":
            for required_null in ("catalog_record_id", "catalog_dataset_id", "catalog_verified_filename", "catalog_verified_platform", "catalog_acquisition_time_utc", "catalog_record_evidence_url"):
                if c.get(required_null) is not None:
                    issues.append(f"candidate {n}: unverified status inconsistent with {required_null}")
        elif status == "CATALOG_VERIFIED":
            for key in ("catalog_record_id", "catalog_dataset_id", "catalog_verified_filename", "catalog_verified_platform", "catalog_acquisition_time_utc", "catalog_record_evidence_url"):
                if not c.get(key):
                    issues.append(f"candidate {n}: verified claim missing {key}")
            if not check_iso_utc(c.get("catalog_acquisition_time_utc")):
                issues.append(f"candidate {n}: invalid catalog timestamp")
            if not isinstance(c.get("catalog_record_evidence_url"), str) or not c["catalog_record_evidence_url"].startswith("https://"):
                issues.append(f"candidate {n}: verified record lacks HTTPS evidence")
        else:
            issues.append(f"candidate {n}: unknown verification status")
        if c.get("permission_to_download") is not False:
            issues.append(f"candidate {n}: unsanctioned download permission")
    for name, st in storms.items():
        if not isinstance(st.get("usable_local_frames_reported"), int) or not 0 <= st["usable_local_frames_reported"] <= st.get("target_total", 4):
            issues.append(f"{name}: impossible local count")
            continue
        missing = st["target_total"] - st["usable_local_frames_reported"]
        if name == "BIPARJOY":
            missing = 0
        if len([c for c in candidates if c.get("storm") == name]) != missing:
            issues.append(f"{name}: candidate count disagrees with reported local reusable count")
    for scenario in m.get("scenarios", []):
        ids = scenario.get("storm_ids", [])
        if any(s not in storms for s in ids):
            issues.append(f"{scenario.get('id')}: unknown storm")
            continue
        total = 4 * len(ids)
        usable = sum(storms[s]["usable_local_frames_reported"] for s in ids)
        expected_missing = total - usable
        if (scenario.get("conditional_missing_count") != expected_missing or scenario.get("target_observations") != total or scenario.get("reported_reusable_observations") != usable):
            issues.append(f"{scenario.get('id')}: conditional download count arithmetic mismatch")
        for s in ids:
            n = len([c for c in candidates if c.get("storm") == s])
            if n != 4 - storms[s]["usable_local_frames_reported"]:
                issues.append(f"{scenario.get('id')}: missing candidate records for {s}")
        if scenario.get("catalog_records_verified") != sum(1 for c in candidates if c.get("storm") in ids and c.get("catalog_status") == "CATALOG_VERIFIED"):
            issues.append(f"{scenario.get('id')}: verified catalog count incorrect")
    if m.get("acquisition_ready") is not False:
        issues.append("acquisition_ready cannot be true without external owner approval and direct source verification")
    return issues


def validate_reports(m: dict[str, Any], repo_root: Path) -> list[str]:
    issues = []
    for name in REPORTS:
        report = repo_root / "reports" / "v3" / name
        if not report.exists():
            issues.append(f"missing corrected report {name}")
            continue
        body = report.read_text(encoding="utf-8")
        if "CATALOG_NOT_VERIFIED" not in body or "NO_DOWNLOAD_AUTHORIZATION" not in body:
            issues.append(f"{name}: absent no-download or unknown-catalog disclosure")
        for entry in m["canonical_checkpoints"]:
            if entry["path"] not in body or entry["sha256"] not in body:
                issues.append(f"{name}: canonical model {entry['id']} missing or inconsistent")
        for bad in ("models/checkpoints/best_model_", "models/v3/best_", "256 × 256 is canonical", "256x256 is canonical"):
            if bad in body:
                issues.append(f"{name}: repeated fabricated/canonical-conflicting assertion {bad}")
        for scenario in m["scenarios"]:
            if f"{scenario['id']}: {scenario['conditional_missing_count']}" not in body:
                issues.append(f"{name}: scenario {scenario['id']} not linked to manifest")
    return issues


def verify_repo_models(m: dict[str, Any], repo_root: Path) -> list[str]:
    issues = []
    registry = repo_root / "reports/v3/checkpoint_cloud_registry_v3.json"
    if not registry.is_file():
        issues.append(f"protected model registry not found: {registry}")
    else:
        try:
            items = json.loads(registry.read_text(encoding="utf-8"))["checkpoints"]
            actual = {x["model_id"]: x for x in items}
            for model in m["canonical_checkpoints"]:
                d = actual.get(model["id"], {})
                if (d.get("local_relative_path") != model["path"] or d.get("sha256") != model["sha256"] or d.get("input_tensor_shape") != model["input_shape"]):
                    issues.append(f"registry mismatch for {model['id']}")
        except (ValueError, KeyError, TypeError) as e:
            issues.append(f"invalid registry format: {e}")
    for model in m["canonical_checkpoints"]:
        path = repo_root / model["path"]
        if not path.is_file():
            issues.append(f"checkpoint file inaccessible: {path}")
        elif file_sha256(path) != model["sha256"]:
            issues.append(f"local checkpoint SHA mismatch: {model['id']}")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--verify-local", action="store_true", help="Require local model files and protected registry to match; read-only")
    args = parser.parse_args()
    root = args.repo_root.resolve()
    manifest = args.manifest or root / "data/manifests/p13a_g1_verified_acquisition_candidates.json"
    try:
        m = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(json.dumps({"static_manifest_valid": False, "errors": [str(e)]}, indent=2));return 2
    issues = validate_manifest(m) + validate_reports(m, root)
    if args.verify_local:
        issues += verify_repo_models(m, root)
    result = {
        "static_manifest_valid": len(issues) == 0,
        "local_models_verified": bool(args.verify_local and not issues),
        "catalog_verified_count": sum(c.get("catalog_status") == "CATALOG_VERIFIED" for c in m["candidate_granules"]),
        "acquisition_ready": False,
        "authorization": "NO_DOWNLOAD_AUTHORIZATION",
        "verdict": "P1_3A_G1_BLOCKED" if issues else "P1_3A_G1_CONDITIONAL",
        "errors": issues,
    }
    print(json.dumps(result, indent=2))
    return 2 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
