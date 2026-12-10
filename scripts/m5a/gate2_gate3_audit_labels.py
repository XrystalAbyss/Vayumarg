"""Gate 2 & Gate 3: Audit IBTrACS Wind Labels and Identify High-Value Unseen Storms."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import requests

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/M5A"
OUT_DIR.mkdir(parents=True, exist_ok=True)
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
D0_CSV = REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv"
M4A_CSV = REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv"
MOD_B_CSV = REPO / "data/processed/datasets_d0/dataset_b_imd_sequences.csv"
SEARCH_URL = "https://mosdac.gov.in/apios/datasets.json"

QA_STORMS = {"2020136N10088", "2023156N10067", "2024145N14087", "2019116N02090"}  # AMPHAN, BIPARJOY, REMAL, FANI


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    ib_sha = sha256_file(IBTRACS_CSV)
    d0_sids = set(pd.read_csv(D0_CSV)["storm_id"].astype(str).unique())
    m4a_sids = set(pd.read_csv(M4A_CSV)["storm_id"].astype(str).unique())
    modb_sids = set(pd.read_csv(MOD_B_CSV)["storm_id"].astype(str).unique())
    exposed_mod_a = d0_sids | m4a_sids | QA_STORMS

    ib = pd.read_csv(IBTRACS_CSV, low_memory=False).iloc[1:].copy()
    ib["SEASON"] = pd.to_numeric(ib["SEASON"], errors="coerce")
    ib["USA_RAW"] = ib["USA_WIND"].fillna("").astype(str).str.strip()
    ib["IMD_RAW"] = ib["NEWDELHI_WIND"].fillna("").astype(str).str.strip()
    ib["USA_NUM"] = pd.to_numeric(ib["USA_RAW"].replace("", pd.NA), errors="coerce")
    ib["IMD_NUM"] = pd.to_numeric(ib["IMD_RAW"].replace("", pd.NA), errors="coerce")
    ib["IFLAG_CLEAN"] = ib["IFLAG"].fillna("").astype(str).str.strip()
    ib["TRACK_TYPE_CLEAN"] = ib["TRACK_TYPE"].fillna("").astype(str).str.strip()

    # Filter 2016-2025 named storms with >= 6 valid USA_WIND fixes
    recent = ib[(ib["SEASON"] >= 2016) & (ib["NAME"].astype(str).str.upper() != "UNNAMED")].copy()

    ledger_rows = []
    matrix_rows = []
    for sid, grp in recent.groupby("SID"):
        sid_s = str(sid).strip()
        nm = str(grp["NAME"].iloc[0]).strip()
        yr = int(grp["SEASON"].iloc[0])
        subb = str(grp["SUBBASIN"].iloc[0]).strip()
        usa_valid = grp[grp["USA_NUM"].notna() & (grp["USA_NUM"] > 0)]
        imd_valid = grp[grp["IMD_NUM"].notna() & (grp["IMD_NUM"] > 0)]
        if len(usa_valid) < 6:
            continue

        hi_usa = int((usa_valid["USA_NUM"] >= 64.0).sum())
        max_usa = float(usa_valid["USA_NUM"].max())
        max_imd = float(imd_valid["IMD_NUM"].max()) if len(imd_valid) else None
        obs_usa = int((~usa_valid["IFLAG_CLEAN"].str.startswith("I")).sum())
        in_mod_a = sid_s in exposed_mod_a
        in_mod_b = sid_s in modb_sids

        # Only query MOSDAC for unseen Module A storms with strong JTWC coverage
        mosdac_avail = None
        if not in_mod_a:
            s_d = str(grp["ISO_TIME"].min())[:10]
            e_d = (pd.to_datetime(str(grp["ISO_TIME"].max())[:10]) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            try:
                r = requests.get(SEARCH_URL, params={"datasetId": "3RIMG_L1C_SGP", "startTime": s_d, "endTime": e_d, "count": 1}, timeout=20)
                mosdac_avail = int(r.json().get("totalResults", 0)) if r.status_code == 200 else -1
            except Exception:
                mosdac_avail = -1

        matrix_rows.append({
            "storm_sid": sid_s,
            "storm_name": nm,
            "year": yr,
            "subbasin": subb,
            "prior_module_a_exposed": in_mod_a,
            "prior_module_b_exposed": in_mod_b,
            "total_ibtracs_rows": int(len(grp)),
            "valid_usa_wind_count": int(len(usa_valid)),
            "observed_usa_wind_count": obs_usa,
            "valid_imd_wind_count": int(len(imd_valid)),
            "usa_ge_64kt_count": hi_usa,
            "max_usa_wind_kt": max_usa,
            "max_imd_wind_kt": max_imd,
            "mosdac_l1c_avail": mosdac_avail,
        })

        if not in_mod_a:
            for idx_row, r in grp.iterrows():
                has_u = pd.notna(r["USA_NUM"]) and float(r["USA_NUM"]) > 0
                has_i = pd.notna(r["IMD_NUM"]) and float(r["IMD_NUM"]) > 0
                iflag = r["IFLAG_CLEAN"]
                lqual = "MISSING" if not has_u else ("INTERPOLATED" if iflag.startswith("I") else "OBSERVED")
                ledger_rows.append({
                    "storm_sid": sid_s,
                    "storm_name": nm,
                    "year": yr,
                    "subbasin": str(r["SUBBASIN"]).strip(),
                    "iso_time": str(r["ISO_TIME"]).strip(),
                    "usa_wind_kt": float(r["USA_NUM"]) if has_u else None,
                    "newdelhi_wind_kt": float(r["IMD_NUM"]) if has_i else None,
                    "source_agency": "JTWC+IMD" if (has_u and has_i) else ("JTWC" if has_u else ("IMD" if has_i else "NONE")),
                    "averaging_period": "1-min(USA_WIND)|3-min(NEWDELHI_WIND)",
                    "track_type": r["TRACK_TYPE_CLEAN"],
                    "iflag": iflag,
                    "label_quality": lqual,
                    "source_row_id": int(idx_row),
                    "source_sha256": ib_sha,
                })

    pd.DataFrame(ledger_rows).to_csv(OUT_DIR / "WIND_LABEL_AVAILABILITY.csv", index=False)
    mdf = pd.DataFrame(matrix_rows).sort_values(["prior_module_a_exposed", "usa_ge_64kt_count", "max_usa_wind_kt"], ascending=[True, False, False])
    mdf.to_csv(OUT_DIR / "STORM_SELECTION_MATRIX.csv", index=False)

    unseen = mdf[~mdf["prior_module_a_exposed"] & (mdf["mosdac_l1c_avail"].fillna(0) > 0)]
    print("Unseen Module A storms with MOSDAC L1C availability:")
    for r in unseen.itertuples(index=False):
        print(f"  {r.storm_sid} | {r.storm_name:14s} | {r.year} | {r.subbasin} | usa_n={r.valid_usa_wind_count:2d} (obs={r.observed_usa_wind_count:2d}) | >=64kt={r.usa_ge_64kt_count:2d} | max={r.max_usa_wind_kt:5.1f} | modB={r.prior_module_b_exposed} | mosdac={r.mosdac_l1c_avail}")


if __name__ == "__main__":
    main()
