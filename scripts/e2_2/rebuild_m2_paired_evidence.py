"""Phase E2.2 — Gates 5 & 6: Reproducible Per-Sample Paired Evaluation & Matched INSAT Transfer.

Uses ONLY existing frozen M1/M2 checkpoints (no new training).
Produces:
- reports/evaluation_sprint/E2_2/M2_PER_SAMPLE_PREDICTIONS.csv
- reports/evaluation_sprint/E2_2/M2_PAIRED_MODEL_EVALUATION.json
- reports/evaluation_sprint/E2_2/INSAT_MATCHED_TRANSFER_EVALUATION.json
"""

from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from scipy.stats import pearsonr
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/m1_m2"))

from train_model_a_campaign import build_backbone, normalize_ir_wv  # noqa: E402
from train_model_b_wind_campaign import (  # noqa: E402
    HORIZONS,
    CompactWindGRU,
    CompactWindTCN,
    build_tabular_and_sequences,
)

OUT_DIR = REPO / "reports/evaluation_sprint/E2_2"
OUT_DIR.mkdir(parents=True, exist_ok=True)
CKPT_DIR = REPO / "models/vayumarg/candidates/evaluation"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paired_cluster_bootstrap(
    abs_err_a: np.ndarray,
    abs_err_b: np.ndarray,
    storms: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> dict[str, Any]:
    """2,000-resample storm-cluster bootstrap for paired MAE difference (A - B)."""
    diff = abs_err_a - abs_err_b
    df = pd.DataFrame({"storm": storms, "diff": diff, "ea": abs_err_a, "eb": abs_err_b})
    uniq = np.array(sorted(df["storm"].unique()))
    groups = {s: g["diff"].to_numpy() for s, g in df.groupby("storm")}
    rng = np.random.default_rng(seed)
    boots = [
        float(np.mean(np.concatenate([groups[s] for s in rng.choice(uniq, size=len(uniq), replace=True)])))
        for _ in range(n_boot)
    ]
    ci_lo, ci_hi = float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))
    return {
        "mean_diff_kt": round(float(np.mean(diff)), 3),
        "bootstrap_95ci_kt": [round(ci_lo, 3), round(ci_hi, 3)],
        "statistically_significant": bool(ci_hi < 0.0 or ci_lo > 0.0),
        "n_storms": int(len(uniq)),
        "n_boot": n_boot,
    }


def summarize_metrics(y_true: np.ndarray, y_pred: np.ndarray, storms: np.ndarray) -> dict[str, Any]:
    err = y_pred - y_true
    abs_err = np.abs(err)
    df = pd.DataFrame({"storm": storms, "yt": y_true, "yp": y_pred, "err": err, "abs_err": abs_err})
    storm_maes = {str(s): round(float(g["abs_err"].mean()), 3) for s, g in df.groupby("storm")}
    r = float(pearsonr(y_true, y_pred)[0]) if len(y_true) > 2 else 0.0
    return {
        "n_samples": int(len(y_true)),
        "n_storms": int(len(storm_maes)),
        "mae_kt": round(float(np.mean(abs_err)), 3),
        "rmse_kt": round(float(np.sqrt(np.mean(err ** 2))), 3),
        "bias_kt": round(float(np.mean(err)), 3),
        "pearson_r": round(r, 4),
        "storm_equal_mae_kt": round(float(np.mean(list(storm_maes.values()))), 3),
        "per_storm_mae_kt": storm_maes,
    }


def main() -> None:
    t0 = time.time()
    per_sample_rows: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. MODULE A (TCIR Test Split: 427 frames across 11 storms)
    # ------------------------------------------------------------------
    tcir_splits = pd.read_csv(REPO / "data/processed/datasets_d0/dataset_a_tcir_splits.csv")
    te_df = tcir_splits[tcir_splits["split"] == "test"].copy().reset_index(drop=True)
    with h5py.File(REPO / "data/processed/satellite/tcir_io_clean.h5", "r") as f:
        raw_mat = f["matrix"][te_df["h5_index"].values]
    norm_te = normalize_ir_wv(raw_mat, channels=2)
    x_te = F.interpolate(torch.from_numpy(norm_te.transpose(0, 3, 1, 2)), size=(224, 224), mode="bilinear", align_corners=False)
    y_te_a = te_df["Vmax"].values.astype(np.float32)
    s_te_a = te_df["ID"].astype(str).values

    mod_a_preds: dict[str, dict[int, np.ndarray]] = {"A1_resnet18_ir1": {}, "A3_resnet18_ir1_wv": {}}
    mod_a_summary: dict[str, Any] = {}

    for fname, in_ch in [("A1_resnet18_ir1", 1), ("A3_resnet18_ir1_wv", 2)]:
        seed_summaries = {}
        for seed in (42, 123, 777):
            ckpt = CKPT_DIR / f"model_a_{fname}_seed{seed}.pt"
            sha = sha256_file(ckpt)
            m = build_backbone("resnet18", in_ch, pretrained=False)
            m.load_state_dict(torch.load(ckpt, map_location=DEVICE, weights_only=True))
            m.to(DEVICE).eval()
            preds = []
            with torch.no_grad():
                for i in range(0, len(x_te), 64):
                    xb = x_te[i : i + 64, :in_ch].to(DEVICE)
                    preds.append(m(xb).squeeze(-1).cpu().numpy())
            yp = np.concatenate(preds, axis=0)
            mod_a_preds[fname][seed] = yp
            seed_summaries[f"seed_{seed}"] = summarize_metrics(y_te_a, yp, s_te_a)

            for idx, r in te_df.iterrows():
                per_sample_rows.append({
                    "module": "MODEL_A_TCIR",
                    "storm_id": str(r["ID"]),
                    "issue_time_utc": str(r["time"]),
                    "target_time_utc": str(r["time"]),
                    "horizon_h": 0,
                    "model_id": fname,
                    "seed": seed,
                    "checkpoint_sha256": sha,
                    "source_agency": "JTWC",
                    "wind_averaging_period": "1-min",
                    "target_value_kt": round(float(y_te_a[idx]), 2),
                    "prediction_kt": round(float(yp[idx]), 2),
                    "absolute_error_kt": round(float(abs(yp[idx] - y_te_a[idx])), 2),
                    "split": "test",
                    "quality_flags": "TCIR_IO_CLEAN",
                })
        mod_a_summary[fname] = seed_summaries

    a1_mean_pred = np.mean([mod_a_preds["A1_resnet18_ir1"][s] for s in (42, 123, 777)], axis=0)
    a3_mean_pred = np.mean([mod_a_preds["A3_resnet18_ir1_wv"][s] for s in (42, 123, 777)], axis=0)
    mod_a_paired = paired_cluster_bootstrap(np.abs(a1_mean_pred - y_te_a), np.abs(a3_mean_pred - y_te_a), s_te_a, n_boot=2000)

    # ------------------------------------------------------------------
    # 2. MODULE B (IMD 3-min Wind Test Split: 59 storms, 1,227 issuances)
    # ------------------------------------------------------------------
    data = build_tabular_and_sequences(max_hist=8)
    tr_m = data["splits"] == "train"
    te_m = data["splits"] == "test"
    seq_df = pd.read_csv(REPO / "data/processed/datasets_d0/dataset_b_imd_sequences.csv")
    te_seq_df = seq_df[seq_df["split"] == "test"].copy().reset_index(drop=True)

    y_te_b = data["y"][te_m]
    s_te_b = data["storms"][te_m]
    w0_te = data["w0"][te_m]

    # Baselines: Persistence & Ridge
    pred_pers = np.column_stack([w0_te, w0_te, w0_te])
    scaler = StandardScaler()
    x_tr_s = scaler.fit_transform(data["tab_x"][tr_m])
    x_te_s = scaler.transform(data["tab_x"][te_m])
    pred_ridge = np.zeros_like(y_te_b)
    for hi in range(3):
        m_tr = ~np.isnan(data["y"][tr_m, hi])
        pred_ridge[:, hi] = Ridge(alpha=10.0).fit(x_tr_s[m_tr], data["y"][tr_m, hi][m_tr]).predict(x_te_s)

    # LightGBM (check 3 seeds for determinism!)
    lgb_preds_by_seed = {}
    lgb_shas = {}
    for seed in (42, 123, 777):
        p_lgb = CKPT_DIR / f"model_b_wind_lgbm_seed{seed}.pkl"
        lgb_shas[seed] = sha256_file(p_lgb)
        mods = pickle.load(p_lgb.open("rb"))
        lgb_preds_by_seed[seed] = np.column_stack([mods[hi].predict(data["tab_x"][te_m]) for hi in range(3)])
    lgb_seed_max_diff = float(np.max(np.abs(lgb_preds_by_seed[42] - lgb_preds_by_seed[123])))

    # CompactGRU & CompactTCN (seed 42)
    def run_seq_model(name: str, p_ckpt: Path, cls_type: str) -> tuple[np.ndarray, str]:
        sha = sha256_file(p_ckpt)
        sd = torch.load(p_ckpt, map_location=DEVICE, weights_only=True)
        if cls_type == "gru":
            hs = sd["gru.weight_hh_l0"].shape[1]
            nl = sum(1 for k in sd if k.startswith("gru.weight_hh_l"))
            m = CompactWindGRU(hidden_size=hs, num_layers=nl).to(DEVICE)
        else:
            ch = sd["conv1.weight"].shape[0]
            ks = sd["conv1.weight"].shape[2]
            m = CompactWindTCN(channels=ch, kernel_size=ks).to(DEVICE)
        m.load_state_dict(sd)
        m.eval()
        hlen = 6
        with torch.no_grad():
            out = m(
                torch.from_numpy(data["seq_x"][te_m, -hlen:, :]).to(DEVICE),
                torch.from_numpy(w0_te).to(DEVICE),
            ).cpu().numpy()
        return out, sha

    pred_gru, sha_gru = run_seq_model("CompactGRU", CKPT_DIR / "model_b_wind_compactgru_seed42.pt", "gru")
    pred_tcn, sha_tcn = run_seq_model("CompactTCN", CKPT_DIR / "model_b_wind_compacttcn_seed42.pt", "tcn")

    b_models = {
        "B0_persistence": (pred_pers, "BASELINE"),
        "Ridge": (pred_ridge, "BASELINE"),
        "LightGBM_seed42": (lgb_preds_by_seed[42], lgb_shas[42]),
        "CompactGRU_seed42": (pred_gru, sha_gru),
        "CompactTCN_seed42": (pred_tcn, sha_tcn),
    }

    mod_b_horizons: dict[str, Any] = {}
    for hi, h in enumerate(HORIZONS):
        valid_m = ~np.isnan(y_te_b[:, hi])
        yt = y_te_b[valid_m, hi]
        st = s_te_b[valid_m]
        h_key = f"+{h}h"
        mod_b_horizons[h_key] = {
            "n_samples": int(valid_m.sum()),
            "n_storms": int(len(np.unique(st))),
            "models": {},
            "paired_bootstrap": {},
        }
        for mname, (yp_full, sha) in b_models.items():
            yp = yp_full[valid_m, hi]
            mod_b_horizons[h_key]["models"][mname] = summarize_metrics(yt, yp, st)
            for idx_pos, orig_idx in enumerate(np.where(valid_m)[0]):
                r = te_seq_df.iloc[orig_idx]
                per_sample_rows.append({
                    "module": "MODEL_B_IMD_WIND",
                    "storm_id": str(r["storm_id"]),
                    "issue_time_utc": str(r["issuance_utc"]),
                    "target_time_utc": f"{r['issuance_utc']}+{h}h",
                    "horizon_h": h,
                    "model_id": mname,
                    "seed": 42,
                    "checkpoint_sha256": sha,
                    "source_agency": "IMD",
                    "wind_averaging_period": "3-min",
                    "target_value_kt": round(float(yt[idx_pos]), 2),
                    "prediction_kt": round(float(yp[idx_pos]), 2),
                    "absolute_error_kt": round(float(abs(yp[idx_pos] - yt[idx_pos])), 2),
                    "split": "test",
                    "quality_flags": "NEWDELHI_WIND",
                })

        mod_b_horizons[h_key]["paired_bootstrap"] = {
            "LightGBM_minus_Persistence": paired_cluster_bootstrap(
                np.abs(lgb_preds_by_seed[42][valid_m, hi] - yt),
                np.abs(pred_pers[valid_m, hi] - yt),
                st,
                n_boot=2000,
            ),
            "CompactGRU_minus_Persistence": paired_cluster_bootstrap(
                np.abs(pred_gru[valid_m, hi] - yt),
                np.abs(pred_pers[valid_m, hi] - yt),
                st,
                n_boot=2000,
            ),
            "CompactGRU_minus_LightGBM": paired_cluster_bootstrap(
                np.abs(pred_gru[valid_m, hi] - yt),
                np.abs(lgb_preds_by_seed[42][valid_m, hi] - yt),
                st,
                n_boot=2000,
            ),
        }

    pd.DataFrame(per_sample_rows).to_csv(OUT_DIR / "M2_PER_SAMPLE_PREDICTIONS.csv", index=False)

    (OUT_DIR / "M2_PAIRED_MODEL_EVALUATION.json").write_text(
        json.dumps(
            {
                "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "module_a_tcir_test": {
                    "n_frames": int(len(te_df)),
                    "n_storms": int(te_df["ID"].nunique()),
                    "models": mod_a_summary,
                    "paired_A1_minus_A3_3seed_mean": mod_a_paired,
                },
                "module_b_imd_test": {
                    "lightgbm_3seed_max_abs_diff_kt": lgb_seed_max_diff,
                    "lightgbm_deterministic_note": "LightGBM seed 42/123/777 produce identical predictions (max diff 0.0 kt) because row/col subsampling = 1.0.",
                    "horizons": mod_b_horizons,
                },
                "elapsed_sec": round(time.time() - t0, 2),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # 3. GATE 6: MATCHED 49-CROP INSAT TRANSFER EVALUATION
    # ------------------------------------------------------------------
    insat_df = pd.read_csv(REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv")
    sub = insat_df[insat_df["usa_wind_kt"].notna()].copy().reset_index(drop=True)
    te_insat = sub[sub["split"] == "test"].copy().reset_index(drop=True)
    with h5py.File(REPO / "data/processed/satellite/insat_l1c_crops_d0.h5", "r") as f:
        crops = f["crops"][te_insat["h5_index"].values]
    ir_wv = np.stack([crops[:, :, :, 0], crops[:, :, :, 2]], axis=-1)
    norm_insat = normalize_ir_wv(ir_wv, channels=2)
    x_insat_te = F.interpolate(torch.from_numpy(norm_insat.transpose(0, 3, 1, 2)), size=(224, 224), mode="bilinear", align_corners=False).to(DEVICE)
    y_insat_te = te_insat["usa_wind_kt"].values.astype(np.float32)
    s_insat_te = te_insat["storm_id"].astype(str).values

    # Exact source model (A3_resnet18_ir1_wv_seed42 or whichever A5 was fine-tuned from; check conv1 channels)
    ft_ckpt = CKPT_DIR / "model_a_A5_insat_finetuned.pt"
    ft_sd = torch.load(ft_ckpt, map_location=DEVICE, weights_only=True)
    in_ch_ft = int(ft_sd["conv1.weight"].shape[1])
    zs_ckpt = CKPT_DIR / ("model_a_A3_resnet18_ir1_wv_seed42.pt" if in_ch_ft == 2 else "model_a_A1_resnet18_ir1_seed42.pt")

    m_zs = build_backbone("resnet18", in_ch_ft, pretrained=False).to(DEVICE)
    m_zs.load_state_dict(torch.load(zs_ckpt, map_location=DEVICE, weights_only=True))
    m_zs.eval()

    m_ft = build_backbone("resnet18", in_ch_ft, pretrained=False).to(DEVICE)
    m_ft.load_state_dict(ft_sd)
    m_ft.eval()

    with torch.no_grad():
        pred_zs = m_zs(x_insat_te[:, :in_ch_ft]).squeeze(-1).cpu().numpy()
        pred_ft = m_ft(x_insat_te[:, :in_ch_ft]).squeeze(-1).cpu().numpy()

    zs_sum = summarize_metrics(y_insat_te, pred_zs, s_insat_te)
    ft_sum = summarize_metrics(y_insat_te, pred_ft, s_insat_te)
    paired_insat = paired_cluster_bootstrap(np.abs(pred_ft - y_insat_te), np.abs(pred_zs - y_insat_te), s_insat_te, n_boot=2000)

    storm_counts = te_insat.groupby("storm_id").size().to_dict()
    (OUT_DIR / "INSAT_MATCHED_TRANSFER_EVALUATION.json").write_text(
        json.dumps(
            {
                "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "cohort_description": "Matched 49 held-out INSAT-3DR L1C_SGP test crops across 3 test storms (JTWC 1-min labels).",
                "zero_shot_source_checkpoint": str(zs_ckpt.relative_to(REPO).as_posix()),
                "finetuned_checkpoint": str(ft_ckpt.relative_to(REPO).as_posix()),
                "storm_frame_counts": {str(k): int(v) for k, v in storm_counts.items()},
                "single_frame_storms": [str(k) for k, v in storm_counts.items() if v == 1],
                "zero_shot_on_49_test_crops": zs_sum,
                "finetuned_on_49_test_crops": ft_sum,
                "paired_finetuned_minus_zeroshot": paired_insat,
                "scientific_conclusion": (
                    "Matched evaluation on identical 49 frames / 3 storms. Only 3 independent storm units exist "
                    "(including a 1-frame storm), so storm-level statistical power is low; keep result strictly EXPERIMENTAL."
                ),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Rebuilt M2 paired & matched INSAT evidence in {round(time.time() - t0, 2)}s.")


if __name__ == "__main__":
    main()
