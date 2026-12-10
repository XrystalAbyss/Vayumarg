"""Phase 1: Evidence Freezing and Checkpoint Forensics Audit.

Verifies cryptographic hashes, file sizes, and records immutable baseline ledger.
"""

import hashlib
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUT_DIR = BASE_DIR / "reports" / "v3" / "p14d_diagnostics"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FILES_TO_VERIFY = {
    "archive_tar_gz": BASE_DIR / "data" / "raw" / "satellite" / "tcir" / "TCIR-CPAC_IO_SH.h5.tar.gz",
    "extracted_hdf5": BASE_DIR / "data" / "raw" / "satellite" / "tcir" / "TCIR-CPAC_IO_SH.h5",
    "p14c_candidate_t0": BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_ir1.pt",
    "p14c_candidate_t1": BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t1_ir_wv.pt",
    "frozen_nasa_cnn": BASE_DIR / "models" / "vayumarg" / "vision" / "satellite_cnn_best.pt",
    "frozen_convlstm": BASE_DIR / "models" / "vayumarg" / "vision" / "satellite_convlstm_best.pt",
    "frozen_track_gru": BASE_DIR / "models" / "vayumarg" / "track_gru_best.pt",
    "frozen_track_hybrid": BASE_DIR / "models" / "vayumarg" / "track_hybrid_residual_best.pt",
    "p14c_split_manifest": BASE_DIR / "reports" / "v3" / "p14c_preregistered_experiment_manifest.json",
    "p14c_results_json": BASE_DIR / "reports" / "v3" / "p14c_authentic_experiment_results.json",
    "p14c_evaluation_manifest": BASE_DIR / "reports" / "v3" / "p14c_tcir_evaluation_manifest.json",
}


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    return h.hexdigest()


def main():
    ledger = {}
    print("=======================================================")
    print("PHASE 1: IMMUTABLE EVIDENCE LEDGER VERIFICATION")
    print("=======================================================")

    for key, path in FILES_TO_VERIFY.items():
        if not path.is_file():
            print(f"[MISSING] {key} -> {path}")
            ledger[key] = {"path": str(path), "status": "MISSING"}
            continue
        size_bytes = path.stat().st_size
        sha256 = compute_sha256(path)
        ledger[key] = {
            "path": str(path.relative_to(BASE_DIR)),
            "size_bytes": size_bytes,
            "sha256": sha256,
            "status": "VERIFIED_PRESENT",
        }
        print(f"[{key}] {size_bytes:,} bytes | SHA: {sha256}")

    out_file = OUT_DIR / "p14d_phase1_evidence_ledger.json"
    with open(out_file, "w") as f:
        json.dump(ledger, f, indent=2)

    print(f"\n[SAVED] Evidence ledger written to: {out_file}")


if __name__ == "__main__":
    main()
