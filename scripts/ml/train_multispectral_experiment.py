"""Controlled Multispectral Training and Ablation Experiment for VAYUMARG P1.4.

Executes controlled training experiments across A0, A1, A2, A3 configurations using
available authentic INSAT multichannel observations, records training trajectories,
saves separate candidate checkpoints in `models/vayumarg/vision/candidates/`, and
evaluates sample adequacy and generalization limitations.
"""

import os
import sys
import json
import hashlib
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

# Add src to path
SRC_DIR = Path(__file__).resolve().parent.parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from vayumarg.ml.vision.multispectral_dataset import (
    ABLATION_CONFIGS,
    INSATMultispectralDataset,
)
from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
CROPS_DIR = BASE_DIR / "data" / "processed" / "satellite" / "crops"
CANDIDATES_DIR = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates"
REPORTS_DIR = BASE_DIR / "reports" / "v3"


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


def get_authentic_insat_samples() -> list[dict]:
    """Retrieve verified authentic INSAT maritime crops with ground truth wind labels."""
    samples = [
        # BIPARJOY (2023) - Arabian Sea
        {
            "sample_id": "BIPARJOY_20230612_1758",
            "cyclone_name": "BIPARJOY",
            "canonical_sid": "2023160N12067",
            "observation_time_utc": "2023-06-12T17:58:00Z",
            "crop_path": str(CROPS_DIR / "BIPARJOY_20230612_1758_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 85.0,
            "partition": "TRAIN",
        },
        {
            "sample_id": "BIPARJOY_20230612_2058",
            "cyclone_name": "BIPARJOY",
            "canonical_sid": "2023160N12067",
            "observation_time_utc": "2023-06-12T20:58:00Z",
            "crop_path": str(CROPS_DIR / "BIPARJOY_20230612_2058_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 85.0,
            "partition": "TRAIN",
        },
        {
            "sample_id": "BIPARJOY_20230612_2358",
            "cyclone_name": "BIPARJOY",
            "canonical_sid": "2023160N12067",
            "observation_time_utc": "2023-06-12T23:58:00Z",
            "crop_path": str(CROPS_DIR / "BIPARJOY_20230612_2358_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 85.0,
            "partition": "TRAIN",
        },
        {
            "sample_id": "BIPARJOY_20230613_0258",
            "cyclone_name": "BIPARJOY",
            "canonical_sid": "2023160N12067",
            "observation_time_utc": "2023-06-13T02:58:00Z",
            "crop_path": str(CROPS_DIR / "BIPARJOY_20230613_0258_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 85.0,
            "partition": "TRAIN",
        },
        # AMPHAN (2020) - Bay of Bengal
        {
            "sample_id": "AMPHAN_20200519_1758",
            "cyclone_name": "AMPHAN",
            "canonical_sid": "2020137N10087",
            "observation_time_utc": "2020-05-19T17:58:00Z",
            "crop_path": str(CROPS_DIR / "AMPHAN_20200519_1758_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 105.0,
            "partition": "TRAIN",
        },
        {
            "sample_id": "AMPHAN_20200519_2058",
            "cyclone_name": "AMPHAN",
            "canonical_sid": "2020137N10087",
            "observation_time_utc": "2020-05-19T20:58:00Z",
            "crop_path": str(CROPS_DIR / "AMPHAN_20200519_2058_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 100.0,
            "partition": "TRAIN",
        },
        {
            "sample_id": "AMPHAN_20200519_2358",
            "cyclone_name": "AMPHAN",
            "canonical_sid": "2020137N10087",
            "observation_time_utc": "2020-05-19T23:58:00Z",
            "crop_path": str(CROPS_DIR / "AMPHAN_20200519_2358_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 98.0,
            "partition": "TRAIN",
        },
        {
            "sample_id": "AMPHAN_20200520_0258",
            "cyclone_name": "AMPHAN",
            "canonical_sid": "2020137N10087",
            "observation_time_utc": "2020-05-20T02:58:00Z",
            "crop_path": str(CROPS_DIR / "AMPHAN_20200520_0258_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 90.0,
            "partition": "TRAIN",
        },
        # REMAL (2024) - Bay of Bengal
        {
            "sample_id": "REMAL_20240526_1802",
            "cyclone_name": "REMAL",
            "canonical_sid": "2024146N18088",
            "observation_time_utc": "2024-05-26T18:02:00Z",
            "crop_path": str(CROPS_DIR / "REMAL_20240526_1802_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 60.0,
            "partition": "VAL",
        },
        # FANI (2019) - Bay of Bengal (Held-out Test)
        {
            "sample_id": "FANI_20190502_2358",
            "cyclone_name": "FANI",
            "canonical_sid": "2019116N02090",
            "observation_time_utc": "2019-05-02T23:58:00Z",
            "crop_path": str(CROPS_DIR / "FANI_20190502_2358_MULTICHANNEL.h5"),
            "ground_truth_wind_kt": 105.0,
            "partition": "TEST",
        },
    ]
    return [s for s in samples if Path(s["crop_path"]).is_file()]


def run_controlled_experiment(
    ablation_id: str = "A3",
    epochs: int = 5,
    lr: float = 1e-4,
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
) -> dict:
    """Run controlled training run for an ablation configuration."""
    torch.manual_seed(42)
    np.random.seed(42)

    all_samples = get_authentic_insat_samples()
    train_samples = [s for s in all_samples if s["partition"] == "TRAIN"]
    val_samples = [s for s in all_samples if s["partition"] == "VAL"]
    test_samples = [s for s in all_samples if s["partition"] == "TEST"]

    print(f"\n=======================================================")
    print(f"Running Ablation Experiment: {ablation_id} ({ABLATION_CONFIGS[ablation_id]})")
    print(f"Dataset Partitioning: Train={len(train_samples)}, Val={len(val_samples)}, Test={len(test_samples)}")
    print(f"Device: {device}")
    print(f"=======================================================")

    train_ds = INSATMultispectralDataset(train_samples, channels=ablation_id, augment=True)
    val_ds = INSATMultispectralDataset(val_samples, channels=ablation_id, augment=False)
    test_ds = INSATMultispectralDataset(test_samples, channels=ablation_id, augment=False)

    train_loader = DataLoader(train_ds, batch_size=4, shuffle=True)

    model = MultispectralCycloneCNN(ablation_id=ablation_id, stem_type="modular")
    model.to(device)

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    loss_history = []

    # Record baseline zero-shot error before training
    model.eval()
    with torch.no_grad():
        test_item = test_ds[0]
        tx = test_item["tensor"].unsqueeze(0).to(device)
        pred_w_init, _ = model(tx)
        init_test_error = abs(pred_w_init.item() - test_item["wind_kt"].item())

    print(f"Pre-training Held-out Test Error (Fani GT=105 kt): Pred={pred_w_init.item():.1f} kt, Error={init_test_error:.1f} kt")

    # Training loop
    model.train()
    for ep in range(epochs):
        epoch_loss = 0.0
        epoch_reg_loss = 0.0
        epoch_cls_loss = 0.0
        batches = 0

        for batch in train_loader:
            x = batch["tensor"].to(device)
            target_w = batch["wind_kt"].to(device)
            target_c = batch["category_idx"].to(device)

            optimizer.zero_grad()
            pred_w, pred_c = model(x)
            losses = model.compute_loss(pred_w, pred_c, target_w, target_c)

            loss = losses["loss"]
            loss.backward()
            optimizer.step()

            epoch_loss += loss.item()
            epoch_reg_loss += losses["loss_regression"].item()
            epoch_cls_loss += losses["loss_classification"].item()
            batches += 1

        avg_loss = epoch_loss / max(1, batches)
        avg_reg = epoch_reg_loss / max(1, batches)
        avg_cls = epoch_cls_loss / max(1, batches)

        loss_history.append({
            "epoch": ep + 1,
            "total_loss": round(avg_loss, 4),
            "regression_loss": round(avg_reg, 4),
            "classification_loss": round(avg_cls, 4),
        })
        print(f"  Epoch {ep+1}/{epochs} | Total Loss: {avg_loss:.4f} (Reg: {avg_reg:.4f}, Cls: {avg_cls:.4f})")

    # Evaluation on held-out test (Fani)
    model.eval()
    with torch.no_grad():
        test_item = test_ds[0]
        tx = test_item["tensor"].unsqueeze(0).to(device)
        pred_w_post, pred_c_post = model(tx)
        post_test_error = abs(pred_w_post.item() - test_item["wind_kt"].item())

    print(f"Post-training Held-out Test Error (Fani GT=105 kt): Pred={pred_w_post.item():.1f} kt, Error={post_test_error:.1f} kt")

    # Save candidate checkpoint (separately from frozen models)
    CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)
    candidate_path = CANDIDATES_DIR / f"satellite_cnn_candidate_{ablation_id.lower()}.pt"

    ckpt_meta = model.get_metadata()
    ckpt_meta.update({
        "epochs_trained": epochs,
        "learning_rate": lr,
        "train_samples_count": len(train_samples),
        "val_samples_count": len(val_samples),
        "test_samples_count": len(test_samples),
        "loss_history": loss_history,
        "init_test_error_kt": round(init_test_error, 2),
        "post_test_error_kt": round(post_test_error, 2),
        "status": "EXPERIMENTAL_CANDIDATE_UNVALIDATED",
        "scientific_verdict": "DATA_INSUFFICIENT_FOR_VALIDATED_FINETUNING",
    })

    torch.save({
        "model_state_dict": model.state_dict(),
        "metadata": ckpt_meta,
    }, candidate_path)

    sha256 = compute_sha256(candidate_path)
    ckpt_meta["sha256"] = sha256
    print(f"Saved candidate checkpoint to: {candidate_path} (SHA-256: {sha256[:16]}...)")

    return ckpt_meta


def main():
    print("Starting VAYUMARG P1.4 Multispectral Experiment Suite...")
    results = {}

    for ablation in ["A0", "A1", "A2", "A3"]:
        res = run_controlled_experiment(ablation_id=ablation, epochs=5)
        results[ablation] = res

    # Save summary report
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = REPORTS_DIR / "p14_multispectral_experiment_log.json"
    with open(summary_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nSaved full experiment log to: {summary_path}")


if __name__ == "__main__":
    main()
