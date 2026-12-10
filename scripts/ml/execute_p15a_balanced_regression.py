"""SUPERSEDED / NOT RE-RUNNABLE — historical P1.5A training script.

This file is retained only so its status is unambiguous. It is NOT a
reproducible training record and must not be cited as one.

Why it cannot be run as written:
  1. It imports `vayumarg.ml.vision.multichannel_cropper`, which does not exist
     anywhere in this repository.
  2. Its Stage 8 block reads an `hdf5_crop_path` field that the frozen benchmark
     JSON (`p14f_canonical_insat_maritime_benchmark.json`) does not contain.
  3. It hard-codes intensity-tier weights (1.0 / 3.0 / 5.0 / 6.0) with no
     train-only or inner-validation selection procedure.

What it did produce (genuine, verified on disk):
  * 20 candidate checkpoints `p15a_b{1,2}_t{0,1}_fold{0..4}.pt`, covered by the
    34-record Gate 0 ledger in `reports/v3/p15a_provenance.json`.
  * Those checkpoints were evaluated out of fold by
    `scripts/ml/evaluate_p15a_candidates.py`; see
    `reports/v3/p14d_diagnostics/p15a_balanced_regression_results.json`.

Replacement:
  * `scripts/ml/run_p15a_balanced_regression.py` — reproducible entrypoint with
    `--dry-run` validation, registered outer folds, train-only normalization,
    versioned config, and an optional inner storm-disjoint validation partition.
  * `scripts/ml/p15a_config.py` — versioned experiment configuration. The B1/B2
    historical settings are preserved verbatim and explicitly marked
    `nested_validation: False`.

Important honesty note: repairing this entrypoint does not retroactively prove
that the frozen B1/B2 checkpoints were produced by the repaired implementation.
The historical execution evidence is the checkpoint metadata, the file
timestamps and the Gate 0 digests, and no more than that.
"""

from __future__ import annotations

SUPERSEDED = True
REPLACEMENT = "scripts/ml/run_p15a_balanced_regression.py"
CONFIG = "scripts/ml/p15a_config.py"

MESSAGE = f"""\
SUPERSEDED / NOT RE-RUNNABLE

This historical P1.5A training script is not a reproducible record.
It is replaced by:
  {REPLACEMENT}
with versioned configuration in:
  {CONFIG}

Do not cite this file as the implementation that produced the frozen
B1/B2 checkpoints. Validate the replacement with:
  python {REPLACEMENT} --dry-run
"""


def main() -> int:
    print(MESSAGE)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
