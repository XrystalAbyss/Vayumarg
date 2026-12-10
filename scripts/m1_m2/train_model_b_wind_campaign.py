"""Phase M1/M2 — Model B (IMD 3-Minute Future Wind +6h/+12h/+24h) Optuna HPO & Evaluation.

Strict Invariants:
- Native IMD 3-minute sustained wind (NEWDELHI_WIND) only. Never mixes JTWC 1-min.
- Strictly causal past-only features with explicit time-delta (dt_hours) and missingness flags.
- Baselines: Persistence, Bounded Tendency, Ridge/ElasticNet, LightGBM (Optuna).
- Neural Candidates: Compact GRU (Optuna), Temporal Convolution Network (TCN, Optuna).
- Finalists trained with 3 seeds (42, 123, 777), evaluated on frozen storm-disjoint test split.
"""

from __future__ import annotations

import hashlib
import json
import math
import pickle
import time
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import optuna
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

optuna.logging.set_verbosity(optuna.logging.WARNING)

REPO = Path(__file__).resolve().parents[2]
SEQ_CSV = REPO / "data/processed/datasets_d0/dataset_b_imd_sequences.csv"
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
CKPT_DIR = REPO / "models/vayumarg/candidates/evaluation"
CKPT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = REPO / "reports/evaluation_sprint/M1_M2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
HORIZONS = [6, 12, 24]
TARGET_COLS = ["target_p6h_imd_3min_kt", "target_p12h_imd_3min_kt", "target_p24h_imd_3min_kt"]


def set_seed(seed: int) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def build_tabular_and_sequences(max_hist: int = 8) -> dict[str, Any]:
    """Build both tabular features and past-only padded sequences with explicit dt_hours."""
    seq_df = pd.read_csv(SEQ_CSV)
    ib = pd.read_csv(IBTRACS_CSV, low_memory=False)
    if "units" in str(ib.iloc[0]["SID"]).lower() or ib.iloc[0]["ISO_TIME"] == "YYYY-MM-DD HH:MM:SS":
        ib = ib.iloc[1:].copy()
    ib["ISO_TIME"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    for col in ("NEWDELHI_WIND", "LAT", "LON"):
        ib[col] = pd.to_numeric(ib[col], errors="coerce")
    valid_ib = ib[ib["NEWDELHI_WIND"].notna() & (ib["NEWDELHI_WIND"] > 0) & ib["ISO_TIME"].notna()].copy()
    valid_ib = valid_ib.sort_values(["SID", "ISO_TIME"])

    storm_histories: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
    for sid, grp in valid_ib.groupby("SID"):
        t_sec = np.array([int(t.timestamp()) for t in grp["ISO_TIME"]], dtype=np.int64)
        w = grp["NEWDELHI_WIND"].values.astype(np.float32)
        lat = grp["LAT"].values.astype(np.float32)
        lon = grp["LON"].values.astype(np.float32)
        storm_histories[str(sid).strip()] = (t_sec, w, lat, lon)

    seq_df["t_sec"] = [int(pd.to_datetime(t, utc=True).timestamp()) for t in seq_df["issuance_utc"]]
    n = len(seq_df)
    # Sequence features per step: [wind_kt, lat, lon, dt_from_t0_h, dw_since_prev_kt, valid_flag]
    seq_x = np.zeros((n, max_hist, 6), dtype=np.float32)
    tab_rows = []

    for i, r in enumerate(seq_df.itertuples(index=False)):
        sid = str(r.storm_id).strip()
        t0 = int(r.t_sec)
        t_arr, w_arr, lat_arr, lon_arr = storm_histories[sid]
        # Strictly causal: only fixes <= t0
        mask = t_arr <= t0
        idxs = np.where(mask)[0][-max_hist:]
        pad_start = max_hist - len(idxs)
        prev_w = float(w_arr[idxs[0]])
        for j, k in enumerate(idxs):
            pos = pad_start + j
            dt_h = (t0 - int(t_arr[k])) / 3600.0
            dw = float(w_arr[k]) - prev_w if j > 0 else 0.0
            prev_w = float(w_arr[k])
            seq_x[i, pos, 0] = float(w_arr[k]) / 100.0
            seq_x[i, pos, 1] = float(lat_arr[k]) / 30.0
            seq_x[i, pos, 2] = float(lon_arr[k]) / 100.0
            seq_x[i, pos, 3] = dt_h / 24.0
            seq_x[i, pos, 4] = dw / 30.0
            seq_x[i, pos, 5] = 1.0

        has_m6 = 0.0 if pd.isna(r.wind_tm6h_kt) else 1.0
        has_m12 = 0.0 if pd.isna(r.wind_tm12h_kt) else 1.0
        w0 = float(r.wind_t0_imd_3min_kt)
        wm6 = float(r.wind_tm6h_kt) if has_m6 else w0
        wm12 = float(r.wind_tm12h_kt) if has_m12 else w0
        dt_prev = (t0 - int(t_arr[idxs[-2]])) / 3600.0 if len(idxs) >= 2 else 6.0
        month = int(str(r.issuance_utc)[5:7])
        tab_rows.append([
            w0,
            float(r.lat),
            float(r.lon),
            1.0 if str(r.subbasin) == "BB" else 0.0,
            1.0 if str(r.subbasin) == "AS" else 0.0,
            math.sin(2 * math.pi * month / 12.0),
            math.cos(2 * math.pi * month / 12.0),
            wm6,
            has_m6,
            wm12,
            has_m12,
            w0 - wm6 if has_m6 else 0.0,
            w0 - wm12 if has_m12 else 0.0,
            dt_prev,
        ])

    tab_x = np.array(tab_rows, dtype=np.float32)
    y = seq_df[TARGET_COLS].values.astype(np.float32)
    w0_arr = seq_df["wind_t0_imd_3min_kt"].values.astype(np.float32)
    splits = seq_df["split"].values
    storms = seq_df["storm_id"].astype(str).values
    return {"seq_x": seq_x, "tab_x": tab_x, "y": y, "w0": w0_arr, "splits": splits, "storms": storms}


class CompactWindGRU(nn.Module):
    def __init__(self, in_dim: int = 6, hidden_size: int = 64, num_layers: int = 2, dropout: float = 0.15, residual_bound: float = 60.0):
        super().__init__()
        self.residual_bound = residual_bound
        self.gru = nn.GRU(in_dim, hidden_size, num_layers=num_layers, batch_first=True, dropout=dropout if num_layers > 1 else 0.0)
        self.head = nn.Sequential(nn.Linear(hidden_size, 32), nn.ReLU(), nn.Dropout(dropout), nn.Linear(32, 3))

    def forward(self, x: torch.Tensor, w0: torch.Tensor) -> torch.Tensor:
        out, _ = self.gru(x)
        delta = torch.tanh(self.head(out[:, -1, :])) * self.residual_bound
        return torch.clamp(w0.unsqueeze(-1) + delta, min=5.0, max=160.0)


class CompactWindTCN(nn.Module):
    def __init__(self, in_dim: int = 6, channels: int = 48, kernel_size: int = 3, dropout: float = 0.15, residual_bound: float = 60.0):
        super().__init__()
        self.residual_bound = residual_bound
        pad = kernel_size - 1
        self.conv1 = nn.Conv1d(in_dim, channels, kernel_size, padding=pad)
        self.conv2 = nn.Conv1d(channels, channels, kernel_size, padding=pad)
        self.drop = nn.Dropout(dropout)
        self.head = nn.Linear(channels, 3)

    def forward(self, x: torch.Tensor, w0: torch.Tensor) -> torch.Tensor:
        # x: (B, T, C) -> (B, C, T)
        t_len = x.shape[1]
        h = F.relu(self.conv1(x.transpose(1, 2))[:, :, :t_len])
        h = self.drop(h)
        h = F.relu(self.conv2(h)[:, :, :t_len])
        delta = torch.tanh(self.head(h[:, :, -1])) * self.residual_bound
        return torch.clamp(w0.unsqueeze(-1) + delta, min=5.0, max=160.0)


def eval_wind_horizons(y_true: np.ndarray, y_pred: np.ndarray, storms: np.ndarray) -> dict[str, Any]:
    out: dict[str, Any] = {}
    rng = np.random.default_rng(42)
    for hi, h in enumerate(HORIZONS):
        mask = ~np.isnan(y_true[:, hi])
        yt = y_true[mask, hi]
        yp = y_pred[mask, hi]
        st = storms[mask]
        err = yp - yt
        abs_err = np.abs(err)
        df = pd.DataFrame({"storm": st, "abs_err": abs_err, "yt": yt, "err": err})
        s_groups = {s: g["abs_err"].to_numpy() for s, g in df.groupby("storm")}
        uniq = np.array(list(s_groups.keys()))
        boots = [float(np.mean(np.concatenate([s_groups[s] for s in rng.choice(uniq, size=len(uniq), replace=True)]))) for _ in range(1000)]

        hi_mask = yt >= 64.0
        out[f"+{h}h"] = {
            "n_samples": int(mask.sum()),
            "n_storms": int(len(uniq)),
            "mae_kt": round(float(np.mean(abs_err)), 3),
            "rmse_kt": round(float(np.sqrt(np.mean(err ** 2))), 3),
            "bias_kt": round(float(np.mean(err)), 3),
            "storm_macro_mae_kt": round(float(df.groupby("storm")["abs_err"].mean().mean()), 3),
            "mae_95ci_cluster_bootstrap": [round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
            "high_intensity_ge64kt": {
                "count": int(hi_mask.sum()),
                "mae_kt": round(float(np.mean(abs_err[hi_mask])), 3) if np.any(hi_mask) else None,
                "bias_kt": round(float(np.mean(err[hi_mask])), 3) if np.any(hi_mask) else None,
            },
        }
    out["mean_3horizon_mae_kt"] = round(float(np.mean([out[f"+{h}h"]["mae_kt"] for h in HORIZONS])), 3)
    return out


def masked_wind_loss(pred: torch.Tensor, target: torch.Tensor, loss_type: str) -> torch.Tensor:
    mask = ~torch.isnan(target)
    p = pred[mask]
    t = target[mask]
    if loss_type == "mae":
        return F.l1_loss(p, t)
    return F.smooth_l1_loss(p, t, beta=4.0)


def train_neural_wind(
    arch: str,
    data: dict[str, Any],
    params: dict[str, Any],
    epochs: int = 40,
    patience: int = 8,
    seed: int = 42,
    ckpt_path: Path | None = None,
    trial: optuna.Trial | None = None,
    run_id: str = "",
    curves_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    set_seed(seed)
    hist_len = int(params["history_len"])
    tr_m = data["splits"] == "train"
    va_m = data["splits"] == "val"

    x_tr = torch.from_numpy(data["seq_x"][tr_m, -hist_len:, :])
    w0_tr = torch.from_numpy(data["w0"][tr_m])
    y_tr = torch.from_numpy(data["y"][tr_m])

    x_va = torch.from_numpy(data["seq_x"][va_m, -hist_len:, :]).to(DEVICE)
    w0_va = torch.from_numpy(data["w0"][va_m]).to(DEVICE)
    y_va_np = data["y"][va_m]

    tr_loader = DataLoader(TensorDataset(x_tr, w0_tr, y_tr), batch_size=128, shuffle=True)

    if arch == "gru":
        model = CompactWindGRU(
            hidden_size=int(params["hidden_size"]),
            num_layers=int(params["num_layers"]),
            dropout=float(params["dropout"]),
            residual_bound=float(params["residual_bound"]),
        ).to(DEVICE)
    else:
        model = CompactWindTCN(
            channels=int(params["channels"]),
            kernel_size=int(params["kernel_size"]),
            dropout=float(params["dropout"]),
            residual_bound=float(params["residual_bound"]),
        ).to(DEVICE)

    opt = torch.optim.AdamW(model.parameters(), lr=float(params["lr"]), weight_decay=float(params["weight_decay"]))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)

    best_val = float("inf")
    best_ep = 0
    best_state = None
    no_imp = 0
    t0 = time.time()

    for ep in range(1, epochs + 1):
        model.train()
        tr_loss = 0.0
        n_b = 0
        for xb, wb, yb in tr_loader:
            xb, wb, yb = xb.to(DEVICE), wb.to(DEVICE), yb.to(DEVICE)
            opt.zero_grad(set_to_none=True)
            loss = masked_wind_loss(model(xb, wb), yb, params["loss_type"])
            loss.backward()
            opt.step()
            tr_loss += float(loss.item())
            n_b += 1
        sched.step()

        model.eval()
        with torch.no_grad():
            vp = model(x_va, w0_va).cpu().numpy()
        v_maes = [float(np.mean(np.abs(vp[~np.isnan(y_va_np[:, hi]), hi] - y_va_np[~np.isnan(y_va_np[:, hi]), hi]))) for hi in range(3)]
        v_mean = float(np.mean(v_maes))
        if curves_rows is not None:
            curves_rows.append({"run_id": run_id, "epoch": ep, "train_loss": round(tr_loss / max(n_b, 1), 4), "val_mae_kt": round(v_mean, 4)})

        if v_mean < best_val:
            best_val = v_mean
            best_ep = ep
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            no_imp = 0
        else:
            no_imp += 1

        if trial is not None:
            trial.report(v_mean, ep)
            if trial.should_prune():
                raise optuna.TrialPruned()
        if no_imp >= patience:
            break

    if best_state is not None:
        model.load_state_dict(best_state)
    if ckpt_path is not None and best_state is not None:
        torch.save(best_state, ckpt_path)
    return {"best_val_mae_kt": round(best_val, 3), "best_epoch": best_ep, "elapsed_sec": round(time.time() - t0, 2), "model": model}


def main() -> None:
    t_start = time.time()
    data = build_tabular_and_sequences(max_hist=8)
    tr_m = data["splits"] == "train"
    va_m = data["splits"] == "val"
    te_m = data["splits"] == "test"

    y_te = data["y"][te_m]
    s_te = data["storms"][te_m]
    w0_te = data["w0"][te_m]

    # 1. Baselines: Persistence & Bounded Tendency
    pred_pers = np.column_stack([w0_te, w0_te, w0_te])
    dw6_rate = data["tab_x"][te_m, 11] / 6.0  # kt/hr
    pred_tend = np.column_stack([np.clip(w0_te + 0.5 * dw6_rate * h, 10.0, 150.0) for h in HORIZONS])

    # Ridge / ElasticNet (per-horizon)
    scaler = StandardScaler()
    x_tr_s = scaler.fit_transform(data["tab_x"][tr_m])
    x_va_s = scaler.transform(data["tab_x"][va_m])
    x_te_s = scaler.transform(data["tab_x"][te_m])

    pred_ridge = np.zeros_like(y_te)
    pred_enet = np.zeros_like(y_te)
    for hi in range(3):
        m_tr = ~np.isnan(data["y"][tr_m, hi])
        m_va = ~np.isnan(data["y"][va_m, hi])
        best_r_a, best_r_mae, best_r = 1.0, 999.0, None
        for alpha in (0.1, 1.0, 10.0, 50.0):
            mod = Ridge(alpha=alpha).fit(x_tr_s[m_tr], data["y"][tr_m, hi][m_tr])
            mae = float(np.mean(np.abs(mod.predict(x_va_s[m_va]) - data["y"][va_m, hi][m_va])))
            if mae < best_r_mae:
                best_r_mae, best_r_a, best_r = mae, alpha, mod
        pred_ridge[:, hi] = best_r.predict(x_te_s)

        enet = ElasticNet(alpha=0.1, l1_ratio=0.5, random_state=42).fit(x_tr_s[m_tr], data["y"][tr_m, hi][m_tr])
        pred_enet[:, hi] = enet.predict(x_te_s)

    trial_rows: list[dict[str, Any]] = []
    curves_rows: list[dict[str, Any]] = []

    # 2. Optuna HPO: LightGBM (10 trials)
    def lgb_obj(trial: optuna.Trial) -> float:
        p = {
            "n_estimators": trial.suggest_int("n_estimators", 100, 500),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.15, log=True),
            "num_leaves": trial.suggest_int("num_leaves", 15, 63),
            "min_child_samples": trial.suggest_int("min_child_samples", 10, 60),
            "reg_alpha": trial.suggest_float("reg_alpha", 1e-4, 5.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 1e-4, 5.0, log=True),
            "random_state": 42,
            "verbose": -1,
        }
        v_maes = []
        for hi in range(3):
            m_tr = ~np.isnan(data["y"][tr_m, hi])
            m_va = ~np.isnan(data["y"][va_m, hi])
            mod = lgb.LGBMRegressor(**p).fit(data["tab_x"][tr_m][m_tr], data["y"][tr_m, hi][m_tr])
            vp = mod.predict(data["tab_x"][va_m][m_va])
            v_maes.append(float(np.mean(np.abs(vp - data["y"][va_m, hi][m_va]))))
        val_m = float(np.mean(v_maes))
        trial_rows.append({"task": "MODEL_B_WIND", "family": "LightGBM", "trial": trial.number, "status": "COMPLETE", "val_mae_kt": round(val_m, 4), **p})
        return val_m

    lgb_study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42))
    lgb_study.optimize(lgb_obj, n_trials=10)

    # 3. Optuna HPO: Compact GRU (10 trials)
    def gru_obj(trial: optuna.Trial) -> float:
        p = {
            "history_len": trial.suggest_categorical("history_len", [4, 6, 8]),
            "hidden_size": trial.suggest_categorical("hidden_size", [32, 64, 96]),
            "num_layers": trial.suggest_categorical("num_layers", [1, 2]),
            "dropout": trial.suggest_float("dropout", 0.05, 0.35),
            "lr": trial.suggest_float("lr", 3e-4, 5e-3, log=True),
            "weight_decay": trial.suggest_float("weight_decay", 1e-5, 1e-2, log=True),
            "loss_type": trial.suggest_categorical("loss_type", ["mae", "smooth_l1"]),
            "residual_bound": trial.suggest_categorical("residual_bound", [45.0, 60.0, 80.0]),
        }
        res = train_neural_wind("gru", data, p, epochs=30, patience=7, seed=42, trial=trial)
        trial_rows.append({"task": "MODEL_B_WIND", "family": "CompactGRU", "trial": trial.number, "status": "COMPLETE", "val_mae_kt": res["best_val_mae_kt"], **p})
        return res["best_val_mae_kt"]

    gru_study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42), pruner=optuna.pruners.MedianPruner(n_startup_trials=3, n_warmup_steps=6))
    gru_study.optimize(gru_obj, n_trials=10)

    # 4. Optuna HPO: TCN (10 trials)
    def tcn_obj(trial: optuna.Trial) -> float:
        p = {
            "history_len": trial.suggest_categorical("history_len", [4, 6, 8]),
            "channels": trial.suggest_categorical("channels", [32, 48, 64]),
            "kernel_size": trial.suggest_categorical("kernel_size", [2, 3]),
            "dropout": trial.suggest_float("dropout", 0.05, 0.35),
            "lr": trial.suggest_float("lr", 3e-4, 5e-3, log=True),
            "weight_decay": trial.suggest_float("weight_decay", 1e-5, 1e-2, log=True),
            "loss_type": trial.suggest_categorical("loss_type", ["mae", "smooth_l1"]),
            "residual_bound": trial.suggest_categorical("residual_bound", [45.0, 60.0, 80.0]),
        }
        res = train_neural_wind("tcn", data, p, epochs=30, patience=7, seed=42, trial=trial)
        trial_rows.append({"task": "MODEL_B_WIND", "family": "CompactTCN", "trial": trial.number, "status": "COMPLETE", "val_mae_kt": res["best_val_mae_kt"], **p})
        return res["best_val_mae_kt"]

    tcn_study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42), pruner=optuna.pruners.MedianPruner(n_startup_trials=3, n_warmup_steps=6))
    tcn_study.optimize(tcn_obj, n_trials=10)

    # 5. Finalist multi-seed evaluation for LightGBM, CompactGRU, and CompactTCN
    lgb_seeds = []
    for seed in (42, 123, 777):
        lp = dict(lgb_study.best_params, random_state=seed, verbose=-1)
        pred_lgb = np.zeros_like(y_te)
        models_lgb = []
        for hi in range(3):
            m_tr = ~np.isnan(data["y"][tr_m, hi])
            mod = lgb.LGBMRegressor(**lp).fit(data["tab_x"][tr_m][m_tr], data["y"][tr_m, hi][m_tr])
            pred_lgb[:, hi] = mod.predict(data["tab_x"][te_m])
            models_lgb.append(mod)
        ckpt = CKPT_DIR / f"model_b_wind_lgbm_seed{seed}.pkl"
        with ckpt.open("wb") as f:
            pickle.dump(models_lgb, f)
        lgb_seeds.append({
            "seed": seed,
            "checkpoint": str(ckpt.relative_to(REPO).as_posix()),
            "sha256": sha256_file(ckpt),
            "test_metrics": eval_wind_horizons(y_te, pred_lgb, s_te),
        })

    neural_finalists: dict[str, Any] = {}
    for fname, arch, best_p in [("CompactGRU", "gru", gru_study.best_params), ("CompactTCN", "tcn", tcn_study.best_params)]:
        s_runs = []
        hlen = int(best_p["history_len"])
        x_te_t = torch.from_numpy(data["seq_x"][te_m, -hlen:, :]).to(DEVICE)
        w0_te_t = torch.from_numpy(w0_te).to(DEVICE)
        for seed in (42, 123, 777):
            ckpt = CKPT_DIR / f"model_b_wind_{fname.lower()}_seed{seed}.pt"
            res = train_neural_wind(arch, data, best_p, epochs=45, patience=10, seed=seed, ckpt_path=ckpt, run_id=f"B_{fname}_seed{seed}", curves_rows=curves_rows)
            res["model"].eval()
            t0_inf = time.perf_counter()
            with torch.no_grad():
                tp = res["model"](x_te_t, w0_te_t).cpu().numpy()
            lat_ms = round((time.perf_counter() - t0_inf) * 1000.0 / len(x_te_t), 4)
            s_runs.append({
                "seed": seed,
                "checkpoint": str(ckpt.relative_to(REPO).as_posix()),
                "sha256": sha256_file(ckpt),
                "best_epoch": res["best_epoch"],
                "val_mae_kt": res["best_val_mae_kt"],
                "latency_ms_per_sample": lat_ms,
                "test_metrics": eval_wind_horizons(y_te, tp, s_te),
            })
        neural_finalists[fname] = {
            "best_params": best_p,
            "mean_test_3h_mae_kt": round(float(np.mean([r["test_metrics"]["mean_3horizon_mae_kt"] for r in s_runs])), 3),
            "seed_runs": s_runs,
        }

    # Append trials & curves to existing Model A CSVs if present
    trials_path = OUT_DIR / "HYPERPARAMETER_TRIALS.csv"
    df_t = pd.DataFrame(trial_rows)
    if trials_path.is_file():
        df_t = pd.concat([pd.read_csv(trials_path), df_t], ignore_index=True)
    df_t.to_csv(trials_path, index=False)

    curves_path = OUT_DIR / "TRAINING_CURVES.csv"
    df_c = pd.DataFrame(curves_rows)
    if curves_path.is_file():
        df_c = pd.concat([pd.read_csv(curves_path), df_c], ignore_index=True)
    df_c.to_csv(curves_path, index=False)

    report = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "wind_convention": "IMD_3min_ONLY (NEWDELHI_WIND)",
        "baselines": {
            "B0_persistence": eval_wind_horizons(y_te, pred_pers, s_te),
            "B1_bounded_tendency": eval_wind_horizons(y_te, pred_tend, s_te),
            "Ridge": eval_wind_horizons(y_te, pred_ridge, s_te),
            "ElasticNet": eval_wind_horizons(y_te, pred_enet, s_te),
        },
        "optuna_best_val_mae_kt": {
            "LightGBM": round(float(lgb_study.best_value), 3),
            "CompactGRU": round(float(gru_study.best_value), 3),
            "CompactTCN": round(float(tcn_study.best_value), 3),
        },
        "LightGBM_finalist": {
            "best_params": lgb_study.best_params,
            "mean_test_3h_mae_kt": round(float(np.mean([r["test_metrics"]["mean_3horizon_mae_kt"] for r in lgb_seeds])), 3),
            "seed_runs": lgb_seeds,
        },
        **neural_finalists,
        "elapsed_sec": round(time.time() - t_start, 2),
    }
    (OUT_DIR / "MODEL_B_WIND_RESULTS.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Model B Wind Campaign complete in {report['elapsed_sec']}s | Optuna best val:", report["optuna_best_val_mae_kt"])


if __name__ == "__main__":
    main()
