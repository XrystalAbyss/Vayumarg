"""Phase M3 — Part E: Advanced Model B (IMD 3-Minute Future Wind +6h/+12h/+24h).

Trains and evaluates:
- WIND_CORPUS_QC.json (IFLAG observed vs interpolated audit, RI/high-intensity counts)
- M3_LightGBM_v2 (causal motion + tendency + multi-lag features, Optuna val-only, 3 seeds)
- M3_CompactGRU_v2 (9-ch causal motion+tendency sequence + static context, Optuna val-only, 3 seeds)
- M3_Blend_v2 (val-optimized horizon-wise blend of M3_LightGBM_v2 + M3_CompactGRU_v2)

Evaluates on identical frozen test cohorts against Persistence, Ridge, M2 LightGBM, M2 CompactGRU.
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
from scipy.stats import pearsonr
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

optuna.logging.set_verbosity(optuna.logging.WARNING)

REPO = Path(__file__).resolve().parents[2]
SEQ_CSV = REPO / "data/processed/datasets_d0/dataset_b_imd_sequences.csv"
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
M2_CKPT_DIR = REPO / "models/vayumarg/candidates/evaluation"
M3_CKPT_DIR = REPO / "models/vayumarg/candidates/m3"
M3_CKPT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = REPO / "reports/evaluation_sprint/M3"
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


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def build_m3_features_and_qc(max_hist: int = 10) -> dict[str, Any]:
    seq_df = pd.read_csv(SEQ_CSV)
    ib = pd.read_csv(IBTRACS_CSV, low_memory=False)
    if "units" in str(ib.iloc[0]["SID"]).lower() or ib.iloc[0]["ISO_TIME"] == "YYYY-MM-DD HH:MM:SS":
        ib = ib.iloc[1:].copy()
    ib["ISO_TIME"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    for col in ("NEWDELHI_WIND", "LAT", "LON"):
        ib[col] = pd.to_numeric(ib[col], errors="coerce")
    ib["IFLAG_STR"] = ib["IFLAG"].fillna("").astype(str).str.strip()
    valid_ib = ib[ib["NEWDELHI_WIND"].notna() & (ib["NEWDELHI_WIND"] > 0) & ib["ISO_TIME"].notna()].copy()
    valid_ib = valid_ib.sort_values(["SID", "ISO_TIME"])

    storm_histories: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[str]]] = {}
    iflag_lookup: dict[tuple[str, int], str] = {}
    for sid, grp in valid_ib.groupby("SID"):
        t_sec = np.array([int(t.timestamp()) for t in grp["ISO_TIME"]], dtype=np.int64)
        w = grp["NEWDELHI_WIND"].values.astype(np.float32)
        lat = grp["LAT"].values.astype(np.float32)
        lon = grp["LON"].values.astype(np.float32)
        iflags = grp["IFLAG_STR"].tolist()
        s_str = str(sid).strip()
        storm_histories[s_str] = (t_sec, w, lat, lon, iflags)
        for ts, fl in zip(t_sec, iflags):
            iflag_lookup[(s_str, int(ts))] = fl

    seq_df["t_sec"] = [int(pd.to_datetime(t, utc=True).timestamp()) for t in seq_df["issuance_utc"]]
    n = len(seq_df)
    seq_x = np.zeros((n, max_hist, 9), dtype=np.float32)
    tab_rows = []
    is_observed_t0 = np.zeros(n, dtype=bool)

    for i, r in enumerate(seq_df.itertuples(index=False)):
        sid = str(r.storm_id).strip()
        t0 = int(r.t_sec)
        fl0 = iflag_lookup.get((sid, t0), "")
        is_observed_t0[i] = not fl0.startswith("I")

        t_arr, w_arr, lat_arr, lon_arr, _ = storm_histories[sid]
        mask = t_arr <= t0
        idxs = np.where(mask)[0][-max_hist:]
        pad_start = max_hist - len(idxs)
        prev_w = float(w_arr[idxs[0]])
        prev_lat = float(lat_arr[idxs[0]])
        prev_lon = float(lon_arr[idxs[0]])
        prev_t = int(t_arr[idxs[0]])
        for j, k in enumerate(idxs):
            pos = pad_start + j
            tk = int(t_arr[k])
            wk = float(w_arr[k])
            latk = float(lat_arr[k])
            lonk = float(lon_arr[k])
            dt_h = (t0 - tk) / 3600.0
            step_h = max(1.0, (tk - prev_t) / 3600.0) if j > 0 else 6.0
            dw = wk - prev_w if j > 0 else 0.0
            dlat_dt = (latk - prev_lat) / step_h if j > 0 else 0.0
            dlon_dt = (lonk - prev_lon) / step_h if j > 0 else 0.0
            spd_kmh = haversine_km(prev_lat, prev_lon, latk, lonk) / step_h if j > 0 else 0.0
            seq_x[i, pos, 0] = wk / 100.0
            seq_x[i, pos, 1] = latk / 30.0
            seq_x[i, pos, 2] = lonk / 100.0
            seq_x[i, pos, 3] = dt_h / 24.0
            seq_x[i, pos, 4] = dw / 30.0
            seq_x[i, pos, 5] = dlat_dt / 2.0
            seq_x[i, pos, 6] = dlon_dt / 2.0
            seq_x[i, pos, 7] = spd_kmh / 40.0
            seq_x[i, pos, 8] = 1.0
            prev_w, prev_lat, prev_lon, prev_t = wk, latk, lonk, tk

        def _lag(hours: int) -> tuple[float | None, float]:
            target_t = t0 - hours * 3600
            for k in idxs[::-1]:
                if abs(int(t_arr[k]) - target_t) <= 60:
                    return float(w_arr[k]), 1.0
            return None, 0.0

        w0 = float(r.wind_t0_imd_3min_kt)
        lat0, lon0 = float(r.lat), float(r.lon)
        wm6, has_m6 = _lag(6)
        wm12, has_m12 = _lag(12)
        wm18, has_m18 = _lag(18)
        wm24, has_m24 = _lag(24)

        dw6 = (w0 - wm6) if (has_m6 and wm6 is not None) else 0.0
        dw12 = (w0 - wm12) if (has_m12 and wm12 is not None) else 0.0
        dw24 = (w0 - wm24) if (has_m24 and wm24 is not None) else 0.0
        d2w6 = ((w0 - wm6) - (wm6 - wm12)) if (has_m6 and has_m12 and wm6 is not None and wm12 is not None) else 0.0

        if len(idxs) >= 2:
            k_prev = idxs[-2]
            dt_prev = max(1.0, (t0 - int(t_arr[k_prev])) / 3600.0)
            dw_rate = (w0 - float(w_arr[k_prev])) / dt_prev
            trans_spd = haversine_km(float(lat_arr[k_prev]), float(lon_arr[k_prev]), lat0, lon0) / dt_prev
            u_mot = (lon0 - float(lon_arr[k_prev])) * 111.0 * math.cos(math.radians(lat0)) / dt_prev
            v_mot = (lat0 - float(lat_arr[k_prev])) * 111.0 / dt_prev
        else:
            dt_prev, dw_rate, trans_spd, u_mot, v_mot = 6.0, 0.0, 0.0, 0.0, 0.0

        hist_w = w_arr[idxs]
        dt_obj = pd.to_datetime(r.issuance_utc, utc=True)
        month = dt_obj.month
        doy = dt_obj.dayofyear

        tab_rows.append([
            w0, lat0, lon0,
            1.0 if str(r.subbasin) == "BB" else 0.0,
            1.0 if str(r.subbasin) == "AS" else 0.0,
            math.sin(2 * math.pi * month / 12.0),
            math.cos(2 * math.pi * month / 12.0),
            math.sin(2 * math.pi * doy / 365.25),
            math.cos(2 * math.pi * doy / 365.25),
            wm6 if wm6 is not None else w0, has_m6,
            wm12 if wm12 is not None else w0, has_m12,
            wm18 if wm18 is not None else w0, has_m18,
            wm24 if wm24 is not None else w0, has_m24,
            dw6, dw12, dw24, d2w6, dw_rate,
            float(np.max(hist_w)), float(np.mean(hist_w)), float(len(idxs)),
            trans_spd, u_mot, v_mot, dt_prev,
        ])

    tab_x = np.array(tab_rows, dtype=np.float32)
    y = seq_df[TARGET_COLS].values.astype(np.float32)
    w0_arr = seq_df["wind_t0_imd_3min_kt"].values.astype(np.float32)
    splits = seq_df["split"].values
    storms = seq_df["storm_id"].astype(str).values

    # Static context for GRU_v2
    stat_x = tab_x[:, :9].copy()
    stat_x[:, 0] /= 100.0
    stat_x[:, 1] /= 30.0
    stat_x[:, 2] /= 100.0

    # QC summary
    qc = {"total_sequences": int(n), "splits": {}}
    for sp in ("train", "val", "test"):
        m = splits == sp
        y24 = y[m, 2]
        w0_sp = w0_arr[m]
        valid24 = ~np.isnan(y24)
        ri24 = valid24 & ((y24 - w0_sp) >= 30.0)
        qc["splits"][sp] = {
            "total": int(m.sum()),
            "storms": int(len(set(storms[m]))),
            "observed_t0_non_interpolated": int((m & is_observed_t0).sum()),
            "interpolated_t0": int((m & ~is_observed_t0).sum()),
            "high_intensity_t0_ge_64kt": int((m & (w0_arr >= 64.0)).sum()),
            "valid_p24h": int(valid24.sum()),
            "ri_p24h_ge_30kt": int(ri24.sum()),
        }
    (OUT_DIR / "WIND_CORPUS_QC.json").write_text(json.dumps(qc, indent=2), encoding="utf-8")
    return {
        "seq_x": seq_x,
        "tab_x": tab_x,
        "stat_x": stat_x,
        "y": y,
        "w0": w0_arr,
        "splits": splits,
        "storms": storms,
        "is_observed_t0": is_observed_t0,
        "qc": qc,
    }


class M3CompactWindGRU(nn.Module):
    def __init__(self, seq_dim: int = 9, stat_dim: int = 9, hidden_size: int = 64, num_layers: int = 2, dropout: float = 0.15, residual_bound: float = 65.0):
        super().__init__()
        self.residual_bound = residual_bound
        self.gru = nn.GRU(seq_dim, hidden_size, num_layers=num_layers, batch_first=True, dropout=dropout if num_layers > 1 else 0.0)
        self.head = nn.Sequential(
            nn.Linear(hidden_size + stat_dim, 48),
            nn.SiLU(),
            nn.Dropout(dropout),
            nn.Linear(48, 3),
        )

    def forward(self, seq: torch.Tensor, stat: torch.Tensor, w0: torch.Tensor) -> torch.Tensor:
        out, _ = self.gru(seq)
        feat = torch.cat([out[:, -1, :], stat], dim=-1)
        delta = torch.tanh(self.head(feat)) * self.residual_bound
        return torch.clamp(w0.unsqueeze(-1) + delta, min=5.0, max=160.0)


def eval_horizons_detailed(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    w0: np.ndarray,
    storms: np.ndarray,
    is_obs: np.ndarray,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    rng = np.random.default_rng(42)
    for hi, h in enumerate(HORIZONS):
        mask = ~np.isnan(y_true[:, hi])
        yt = y_true[mask, hi]
        yp = y_pred[mask, hi]
        w0_m = w0[mask]
        st = storms[mask]
        obs_m = is_obs[mask]
        err = yp - yt
        abs_err = np.abs(err)

        df = pd.DataFrame({"storm": st, "abs_err": abs_err})
        storm_means = df.groupby("storm")["abs_err"].mean()
        s_groups = {s: g["abs_err"].to_numpy() for s, g in df.groupby("storm")}
        uniq = np.array(list(s_groups.keys()))
        boots = [float(np.mean(np.concatenate([s_groups[s] for s in rng.choice(uniq, size=len(uniq), replace=True)]))) for _ in range(1000)]

        hi_mask = yt >= 64.0
        ri_mask = (yt - w0_m) >= (20.0 if h == 12 else (30.0 if h == 24 else 10.0))
        r_val = float(pearsonr(yt, yp)[0]) if len(yt) >= 3 and np.std(yp) > 1e-6 else 0.0

        out[f"+{h}h"] = {
            "n_samples": int(mask.sum()),
            "n_storms": int(len(uniq)),
            "mae": round(float(np.mean(abs_err)), 3),
            "rmse": round(float(np.sqrt(np.mean(err ** 2))), 3),
            "bias": round(float(np.mean(err)), 3),
            "pearson_r": round(r_val, 4),
            "storm_equal_mae": round(float(storm_means.mean()), 3),
            "bootstrap_ci95_mae": [round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
            "high_intensity_ge_64kt_n": int(hi_mask.sum()),
            "high_intensity_ge_64kt_mae": round(float(np.mean(abs_err[hi_mask])), 3) if hi_mask.any() else None,
            "ri_n": int(ri_mask.sum()),
            "ri_mae": round(float(np.mean(abs_err[ri_mask])), 3) if ri_mask.any() else None,
            "observed_only_n": int(obs_m.sum()),
            "observed_only_mae": round(float(np.mean(abs_err[obs_m])), 3) if obs_m.any() else None,
        }
    return out


def masked_huber_loss(pred: torch.Tensor, target: torch.Tensor, delta: float = 8.0) -> torch.Tensor:
    mask = ~torch.isnan(target)
    if not mask.any():
        return torch.tensor(0.0, device=pred.device)
    return nn.functional.huber_loss(pred[mask], target[mask], delta=delta)


def train_m3_gru_once(
    data: dict[str, Any],
    params: dict[str, Any],
    seed: int,
    epochs: int = 60,
    patience: int = 10,
) -> tuple[M3CompactWindGRU, np.ndarray, np.ndarray, list[dict[str, Any]]]:
    set_seed(seed)
    tr = data["splits"] == "train"
    va = data["splits"] == "val"
    te = data["splits"] == "test"

    tr_ds = TensorDataset(
        torch.from_numpy(data["seq_x"][tr]),
        torch.from_numpy(data["stat_x"][tr]),
        torch.from_numpy(data["w0"][tr]),
        torch.from_numpy(data["y"][tr]),
    )
    tr_loader = DataLoader(tr_ds, batch_size=int(params["batch_size"]), shuffle=True)

    model = M3CompactWindGRU(
        hidden_size=int(params["hidden_size"]),
        num_layers=int(params["num_layers"]),
        dropout=float(params["dropout"]),
        residual_bound=65.0,
    ).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=float(params["lr"]), weight_decay=float(params["weight_decay"]))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)

    va_seq = torch.from_numpy(data["seq_x"][va]).to(DEVICE)
    va_stat = torch.from_numpy(data["stat_x"][va]).to(DEVICE)
    va_w0 = torch.from_numpy(data["w0"][va]).to(DEVICE)
    va_y = data["y"][va]

    best_val = float("inf")
    best_state = None
    no_imp = 0
    curve = []
    for ep in range(1, epochs + 1):
        model.train()
        tr_loss = 0.0
        for bx, bs, bw0, by in tr_loader:
            bx, bs, bw0, by = bx.to(DEVICE), bs.to(DEVICE), bw0.to(DEVICE), by.to(DEVICE)
            opt.zero_grad()
            loss = masked_huber_loss(model(bx, bs, bw0), by, delta=float(params["huber_delta"]))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tr_loss += float(loss.item()) * len(bx)
        sched.step()

        model.eval()
        with torch.no_grad():
            vp = model(va_seq, va_stat, va_w0).cpu().numpy()
        vmask = ~np.isnan(va_y)
        val_mae = float(np.mean(np.abs(vp[vmask] - va_y[vmask])))
        curve.append({"epoch": ep, "train_loss": round(tr_loss / tr.sum(), 4), "val_mae": round(val_mae, 4)})
        if val_mae < best_val:
            best_val = val_mae
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            no_imp = 0
        else:
            no_imp += 1
            if no_imp >= patience:
                break

    assert best_state is not None
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        val_pred = model(va_seq, va_stat, va_w0).cpu().numpy()
        test_pred = model(
            torch.from_numpy(data["seq_x"][te]).to(DEVICE),
            torch.from_numpy(data["stat_x"][te]).to(DEVICE),
            torch.from_numpy(data["w0"][te]).to(DEVICE),
        ).cpu().numpy()
    return model, val_pred, test_pred, curve


def run_m3_model_b() -> dict[str, Any]:
    t_start = time.time()
    data = build_m3_features_and_qc(max_hist=10)
    tr = data["splits"] == "train"
    va = data["splits"] == "val"
    te = data["splits"] == "test"

    optuna_rows = []
    curve_rows = []
    results: dict[str, Any] = {}

    # 1. Optuna for M3_LightGBM_v2 (18 trials per horizon, val-only)
    best_lgbm_params: list[dict[str, Any]] = []
    for hi, h in enumerate(HORIZONS):
        mtr = tr & ~np.isnan(data["y"][:, hi])
        mva = va & ~np.isnan(data["y"][:, hi])

        def obj(trial: optuna.Trial) -> float:
            p = {
                "objective": trial.suggest_categorical("objective", ["regression_l1", "huber"]),
                "n_estimators": trial.suggest_int("n_estimators", 80, 450),
                "learning_rate": trial.suggest_float("learning_rate", 0.015, 0.12, log=True),
                "num_leaves": trial.suggest_int("num_leaves", 7, 31),
                "min_child_samples": trial.suggest_int("min_child_samples", 10, 50),
                "subsample": trial.suggest_float("subsample", 0.65, 1.0),
                "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
                "reg_alpha": trial.suggest_float("reg_alpha", 1e-3, 5.0, log=True),
                "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 5.0, log=True),
            }
            m = lgb.LGBMRegressor(**p, random_state=42, verbosity=-1, n_jobs=4)
            m.fit(data["tab_x"][mtr], data["y"][mtr, hi])
            pv = m.predict(data["tab_x"][mva])
            val_mae = float(np.mean(np.abs(pv - data["y"][mva, hi])))
            optuna_rows.append({"experiment": f"M3_LightGBM_p{h}h", "trial": trial.number, "val_mae": round(val_mae, 4), "params": json.dumps(p)})
            return val_mae

        study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42 + h))
        study.optimize(obj, n_trials=18)
        best_lgbm_params.append(study.best_params)

    lgbm_val_preds = []
    lgbm_test_preds = []
    lgbm_ckpts = {}
    for seed in (42, 123, 777):
        mods = []
        vp = np.zeros((va.sum(), 3), dtype=np.float32)
        tp = np.zeros((te.sum(), 3), dtype=np.float32)
        for hi in range(3):
            mtr = tr & ~np.isnan(data["y"][:, hi])
            m = lgb.LGBMRegressor(**best_lgbm_params[hi], random_state=seed, verbosity=-1, n_jobs=4)
            m.fit(data["tab_x"][mtr], data["y"][mtr, hi])
            vp[:, hi] = m.predict(data["tab_x"][va])
            tp[:, hi] = m.predict(data["tab_x"][te])
            mods.append(m)
        p_out = M3_CKPT_DIR / f"m3_wind_lgbm_v2_seed{seed}.pkl"
        with p_out.open("wb") as f:
            pickle.dump(mods, f)
        lgbm_ckpts[f"seed{seed}"] = {"path": str(p_out.relative_to(REPO)), "sha256": sha256_file(p_out), "size_bytes": p_out.stat().st_size}
        lgbm_val_preds.append(vp)
        lgbm_test_preds.append(tp)

    lgbm_ens_val = np.mean(lgbm_val_preds, axis=0)
    lgbm_ens_test = np.mean(lgbm_test_preds, axis=0)
    results["M3_LightGBM_v2_seed42"] = {
        "best_params_per_horizon": best_lgbm_params,
        "checkpoints": lgbm_ckpts,
        "metrics": eval_horizons_detailed(data["y"][te], lgbm_test_preds[0], data["w0"][te], data["storms"][te], data["is_observed_t0"][te]),
    }
    results["M3_LightGBM_v2_3seed_ens"] = {
        "metrics": eval_horizons_detailed(data["y"][te], lgbm_ens_test, data["w0"][te], data["storms"][te], data["is_observed_t0"][te]),
    }

    # 2. Optuna for M3_CompactGRU_v2 (12 trials, val-only)
    def gru_obj(trial: optuna.Trial) -> float:
        p = {
            "hidden_size": trial.suggest_categorical("hidden_size", [48, 64, 96]),
            "num_layers": trial.suggest_int("num_layers", 1, 2),
            "dropout": trial.suggest_float("dropout", 0.05, 0.3),
            "lr": trial.suggest_float("lr", 3e-4, 3e-3, log=True),
            "weight_decay": trial.suggest_float("weight_decay", 1e-5, 1e-2, log=True),
            "batch_size": trial.suggest_categorical("batch_size", [64, 128]),
            "huber_delta": trial.suggest_float("huber_delta", 4.0, 14.0),
        }
        _, vp, _, _ = train_m3_gru_once(data, p, seed=42, epochs=40, patience=8)
        vmask = ~np.isnan(data["y"][va])
        val_mae = float(np.mean(np.abs(vp[vmask] - data["y"][va][vmask])))
        optuna_rows.append({"experiment": "M3_CompactGRU_v2", "trial": trial.number, "val_mae": round(val_mae, 4), "params": json.dumps(p)})
        return val_mae

    gru_study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42))
    gru_study.optimize(gru_obj, n_trials=12)
    best_gru_params = gru_study.best_params

    gru_val_preds = []
    gru_test_preds = []
    gru_ckpts = {}
    for seed in (42, 123, 777):
        t_inf0 = time.perf_counter()
        mod, vp, tp, curve = train_m3_gru_once(data, best_gru_params, seed=seed, epochs=60, patience=10)
        p_out = M3_CKPT_DIR / f"m3_wind_compactgru_v2_seed{seed}.pt"
        torch.save(mod.state_dict(), p_out)
        gru_ckpts[f"seed{seed}"] = {"path": str(p_out.relative_to(REPO)), "sha256": sha256_file(p_out), "size_bytes": p_out.stat().st_size}
        gru_val_preds.append(vp)
        gru_test_preds.append(tp)
        for row in curve:
            curve_rows.append({"experiment": "M3_CompactGRU_v2", "seed": seed, **row})

    gru_ens_val = np.mean(gru_val_preds, axis=0)
    gru_ens_test = np.mean(gru_test_preds, axis=0)
    results["M3_CompactGRU_v2_seed42"] = {
        "best_params": best_gru_params,
        "checkpoints": gru_ckpts,
        "metrics": eval_horizons_detailed(data["y"][te], gru_test_preds[0], data["w0"][te], data["storms"][te], data["is_observed_t0"][te]),
    }
    results["M3_CompactGRU_v2_3seed_ens"] = {
        "metrics": eval_horizons_detailed(data["y"][te], gru_ens_test, data["w0"][te], data["storms"][te], data["is_observed_t0"][te]),
    }

    # 3. Validation-only horizon blend (M3_LightGBM_v2_3seed_ens + M3_CompactGRU_v2_3seed_ens)
    blend_weights = []
    blend_test = np.zeros_like(lgbm_ens_test)
    for hi in range(3):
        mva = ~np.isnan(data["y"][va, hi])
        yt_v = data["y"][va, hi][mva]
        best_w, best_vmae = 0.5, float("inf")
        for w_lgbm in np.linspace(0.0, 1.0, 21):
            pv = w_lgbm * lgbm_ens_val[mva, hi] + (1.0 - w_lgbm) * gru_ens_val[mva, hi]
            mae_v = float(np.mean(np.abs(pv - yt_v)))
            if mae_v < best_vmae:
                best_vmae = mae_v
                best_w = float(w_lgbm)
        blend_weights.append({"horizon_h": HORIZONS[hi], "w_lgbm": round(best_w, 2), "w_gru": round(1.0 - best_w, 2), "val_mae": round(best_vmae, 3)})
        blend_test[:, hi] = best_w * lgbm_ens_test[:, hi] + (1.0 - best_w) * gru_ens_test[:, hi]

    results["M3_Blend_v2"] = {
        "val_weights": blend_weights,
        "metrics": eval_horizons_detailed(data["y"][te], blend_test, data["w0"][te], data["storms"][te], data["is_observed_t0"][te]),
    }

    # Save per-sample test predictions for paired comparisons
    pred_df = pd.DataFrame({
        "storm_id": data["storms"][te],
        "w0_kt": data["w0"][te],
        "is_observed_t0": data["is_observed_t0"][te],
        "y_p6h": data["y"][te, 0],
        "y_p12h": data["y"][te, 1],
        "y_p24h": data["y"][te, 2],
        "m3_lgbm_s42_p6h": lgbm_test_preds[0][:, 0],
        "m3_lgbm_s42_p12h": lgbm_test_preds[0][:, 1],
        "m3_lgbm_s42_p24h": lgbm_test_preds[0][:, 2],
        "m3_gru_s42_p6h": gru_test_preds[0][:, 0],
        "m3_gru_s42_p12h": gru_test_preds[0][:, 1],
        "m3_gru_s42_p24h": gru_test_preds[0][:, 2],
        "m3_blend_p6h": blend_test[:, 0],
        "m3_blend_p12h": blend_test[:, 1],
        "m3_blend_p24h": blend_test[:, 2],
    })
    pred_df.to_csv(OUT_DIR / "M3_MODEL_B_TEST_PREDICTIONS.csv", index=False)
    pd.DataFrame(optuna_rows).to_csv(OUT_DIR / "M3_B_OPTUNA_TRIALS.csv", index=False)
    pd.DataFrame(curve_rows).to_csv(OUT_DIR / "M3_B_TRAINING_CURVES.csv", index=False)

    summary = {
        "generated_utc": "2026-11-29",
        "elapsed_seconds": round(time.time() - t_start, 2),
        "device": str(DEVICE),
        "dataset_hash_sha256": sha256_file(SEQ_CSV),
        "qc": data["qc"],
        "models": results,
    }
    (OUT_DIR / "MODEL_B_RESULTS.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_m3_model_b()
    for name, val in res["models"].items():
        m = val["metrics"]
        print(f"{name}: +6h={m['+6h']['mae']} | +12h={m['+12h']['mae']} | +24h={m['+24h']['mae']}")
