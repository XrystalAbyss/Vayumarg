"""VAYUMARG 3.0 - P1.5A Gate 0: machine-generated checkpoint provenance.

Computes physical SHA-256 digests with Python hashlib and independently
cross-checks every file with Windows PowerShell Get-FileHash. Enforces a strict
64-character lowercase hexadecimal representation and refuses to emit a ledger
when any target is missing, malformed, or inconsistent.

Coverage: the two frozen production checkpoints, the corrected research
candidates, the ten P1.4F B0 fold checkpoints, and the twenty P1.5A B1/B2 fold
candidates. Each P1.5A record carries experiment, architecture, channels, fold,
training metadata and provenance status.

Nothing here is transcribed by hand: the JSON and the terminal log are written
from the same in-memory records the checks validated.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CANDIDATES_DIR = BASE_DIR / "models/vayumarg/vision/candidates"
VISION_DIR = BASE_DIR / "models/vayumarg/vision"
HEX64 = re.compile(r"^[0-9a-f]{64}$")

CANONICAL_PRODUCTION_HASHES = {
    "satellite_cnn_best.pt": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
    "satellite_convlstm_best.pt": "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d",
}

ARCHITECTURES = {
    "A0": {"architecture": "MultispectralCycloneCNN", "ablation_id": "A0", "channels": ["IR1"]},
    "A1": {"architecture": "MultispectralCycloneCNN", "ablation_id": "A1", "channels": ["IR1", "WV"]},
}

TRAINING_METADATA = {
    "B0": {
        "loss": "SmoothL1 (unweighted)",
        "epochs": 5,
        "optimizer": "AdamW",
        "learning_rate": 1e-4,
        "weight_decay": 1e-2,
        "batch_size": 64,
        "pretrained_backbone": True,
        "target_normalization": "outer-training partition only",
        "weight_selection": "not applicable (unweighted)",
    },
    "B1": {
        "loss": "SmoothL1 with bounded intensity-tier sample weights",
        "epochs": 5,
        "optimizer": "AdamW",
        "learning_rate": 1e-4,
        "weight_decay": 1e-2,
        "batch_size": 64,
        "pretrained_backbone": True,
        "target_normalization": "outer-training partition only",
        "weight_selection": "historical hard-coded tier weights 1.0/3.0/5.0/6.0; "
                            "NOT selected on inner validation",
    },
    "B2": {
        "loss": "SmoothL1 (unweighted) with WeightedRandomSampler",
        "epochs": 5,
        "optimizer": "AdamW",
        "learning_rate": 1e-4,
        "weight_decay": 1e-2,
        "batch_size": 64,
        "pretrained_backbone": True,
        "target_normalization": "outer-training partition only",
        "weight_selection": "storm-aware intensity sampling weights (tier / sqrt(storm frames)); "
                            "NOT selected on inner validation",
    },
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest().lower()


def powershell_sha256(path: Path) -> str:
    """Independent second-tool digest via Windows PowerShell Get-FileHash."""
    ps = (
        'powershell -NoProfile -Command "'
        f"(Get-FileHash -Path '{path}' -Algorithm SHA256).Hash.ToLower()"
        '"'
    )
    res = subprocess.run(ps, shell=True, capture_output=True, text=True, check=True)
    return res.stdout.strip().lower()


def target_manifest() -> list[dict[str, Any]]:
    """Ordered Gate 0 scope. Paths are validated before any digest is computed."""
    targets: list[dict[str, Any]] = [
        {
            "path": VISION_DIR / "satellite_cnn_best.pt",
            "experiment": "PRODUCTION_NASA_CNN",
            "role": "frozen_production",
            "fold": None,
            **ARCHITECTURES["A0"],
            "training_metadata": {"note": "frozen NASA production checkpoint; not retrained"},
        },
        {
            "path": VISION_DIR / "satellite_convlstm_best.pt",
            "experiment": "PRODUCTION_CONVLSTM",
            "role": "frozen_production",
            "fold": None,
            "architecture": "ConvLSTM",
            "ablation_id": None,
            "channels": ["IR1"],
            "training_metadata": {"note": "frozen production sequence checkpoint; not retrained"},
        },
        {
            "path": CANDIDATES_DIR / "satellite_cnn_candidate_t0_corrected.pt",
            "experiment": "B0_corrected",
            "role": "research_candidate",
            "fold": None,
            **ARCHITECTURES["A0"],
            "training_metadata": TRAINING_METADATA["B0"],
        },
        {
            "path": CANDIDATES_DIR / "satellite_cnn_candidate_t1_corrected.pt",
            "experiment": "B0_corrected",
            "role": "research_candidate",
            "fold": None,
            **ARCHITECTURES["A1"],
            "training_metadata": TRAINING_METADATA["B0"],
        },
    ]

    for fold in range(5):
        for track, abl in (("t0", "A0"), ("t1", "A1")):
            targets.append({
                "path": CANDIDATES_DIR / f"p14f_{track}_fold{fold}.pt",
                "experiment": "B0_P1_4F_5fold",
                "role": "research_candidate",
                "fold": fold,
                **ARCHITECTURES[abl],
                "training_metadata": TRAINING_METADATA["B0"],
            })

    for experiment, tag in (("B1", "b1"), ("B2", "b2")):
        for fold in range(5):
            for track, abl in (("t0", "A0"), ("t1", "A1")):
                targets.append({
                    "path": CANDIDATES_DIR / f"p15a_{tag}_{track}_fold{fold}.pt",
                    "experiment": f"{experiment}_P1_5A_5fold",
                    "role": "research_candidate",
                    "fold": fold,
                    **ARCHITECTURES[abl],
                    "training_metadata": TRAINING_METADATA[experiment],
                })

    return targets


def build_records(targets: list[dict[str, Any]], strict: bool) -> tuple[list[dict[str, Any]], list[str]]:
    records: list[dict[str, Any]] = []
    failures: list[str] = []

    for spec in targets:
        path: Path = spec["path"]
        name = path.name
        rel = str(path.relative_to(BASE_DIR)).replace("\\", "/")

        if not path.is_file():
            failures.append(f"{name}: file missing at {path}")
            continue

        size = path.stat().st_size
        py_hash = sha256(path)

        if not HEX64.match(py_hash):
            failures.append(f"{name}: computed digest is not strict 64-char lowercase hex: {py_hash!r}")
            continue

        try:
            ps_hash = powershell_sha256(path)
        except subprocess.CalledProcessError as exc:
            failures.append(f"{name}: PowerShell cross-check failed: {exc}")
            continue

        if not HEX64.match(ps_hash):
            failures.append(f"{name}: PowerShell digest malformed: {ps_hash!r}")
            continue
        if ps_hash != py_hash:
            failures.append(f"{name}: python/PowerShell digest mismatch")
            continue

        if name in CANONICAL_PRODUCTION_HASHES and py_hash != CANONICAL_PRODUCTION_HASHES[name]:
            failures.append(
                f"{name}: frozen production digest drift: {py_hash} != {CANONICAL_PRODUCTION_HASHES[name]}"
            )
            continue

        records.append({
            "filename": name,
            "relative_path": rel,
            "absolute_path": str(path.resolve()),
            "size_bytes": size,
            "sha256_hashlib": py_hash,
            "sha256_powershell": ps_hash,
            "hex64_regex_passed": True,
            "hashes_match": True,
            "experiment_id": spec["experiment"],
            "architecture": spec["architecture"],
            "ablation_id": spec["ablation_id"],
            "channels": spec["channels"],
            "fold": spec["fold"],
            "role": spec["role"],
            "training_metadata": spec["training_metadata"],
            "verification_status": "VERIFIED_VALID",
        })

    if strict and failures:
        raise SystemExit("GATE 0 REFUSED TO EMIT AN INCOMPLETE LEDGER:\n  " + "\n  ".join(failures))

    return records, failures


def render_terminal(records: list[dict[str, Any]], failures: list[str]) -> str:
    bar = "=" * 100
    lines = [
        bar,
        "VAYUMARG 3.0 - P1.5A GATE 0: MACHINE-GENERATED CHECKPOINT PROVENANCE",
        f"Scope: {len(records)} verified checkpoint records",
        bar,
    ]
    for r in records:
        lines.append(
            f"[{r['verification_status']}] {r['filename']} | "
            f"Size: {r['size_bytes']:,} bytes | SHA256: {r['sha256_hashlib']} | "
            f"Experiment: {r['experiment_id']} | Fold: {r['fold']}"
        )
    if failures:
        lines.append("")
        lines.append("REFUSED ENTRIES:")
        lines.extend(f"  [REFUSED] {f}" for f in failures)
    lines.append("")
    lines.append(bar)
    lines.append(
        f"{len(records)} checkpoint records verified with strict lowercase 64-hex SHA-256 "
        "(hashlib == PowerShell)."
    )
    if failures:
        lines.append(f"{len(failures)} entr{'y' if len(failures) == 1 else 'ies'} refused.")
    lines.append(bar)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-strict", action="store_true",
                    help="emit a ledger even when a target is missing or inconsistent")
    ap.add_argument("--json-out", default=str(BASE_DIR / "reports/v3/p15a_provenance.json"))
    ap.add_argument("--txt-out", default=str(BASE_DIR / "reports/v3/p15a_terminal_hashes.txt"))
    args = ap.parse_args(argv)

    targets = target_manifest()
    print(f"[GATE 0] {len(targets)} checkpoints in scope")

    try:
        records, failures = build_records(targets, strict=not args.no_strict)
    except SystemExit as exc:
        print(str(exc))
        return 1

    summary = {
        "milestone": "P1.5A",
        "gate": "GATE 0: Machine-Generated Checkpoint Provenance",
        "n_checkpoints_in_scope": len(targets),
        "n_checkpoints_verified": len(records),
        "n_refused": len(failures),
        "all_passed": not failures,
        "coverage": {
            "frozen_production": sum(1 for r in records if r["role"] == "frozen_production"),
            "p14f_b0_fold_candidates": sum(1 for r in records if r["experiment_id"] == "B0_P1_4F_5fold"),
            "p15a_b1_fold_candidates": sum(1 for r in records if r["experiment_id"] == "B1_P1_5A_5fold"),
            "p15a_b2_fold_candidates": sum(1 for r in records if r["experiment_id"] == "B2_P1_5A_5fold"),
            "corrected_research_candidates": sum(1 for r in records if r["experiment_id"] == "B0_corrected"),
        },
        "refused": failures,
        "checkpoints": records,
    }

    txt = render_terminal(records, failures)
    Path(args.json_out).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    Path(args.txt_out).write_text(txt + "\n", encoding="utf-8")
    print(txt)
    print(f"[SAVE] {args.json_out}")
    print(f"[SAVE] {args.txt_out}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
