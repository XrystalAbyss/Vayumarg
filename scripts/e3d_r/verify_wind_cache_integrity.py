"""Gate 3: Verify _EXP_WIND_RUNNER Singleton Cache Statelessness & Concurrency Safety."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
OUT_DIR = REPO / "reports/evaluation_sprint/E3D_R"
OUT_DIR.mkdir(parents=True, exist_ok=True)

from vayumarg.services.replay_service import ReplayService  # noqa: E402


def run_step(storm: str, t0: str, wind_model: str) -> dict[str, Any]:
    res = ReplayService.get_replay_step(
        storm_name=storm,
        issue_time_utc=t0,
        model_id="track_hybrid_residual",
        wind_model_id=wind_model,
    )
    mb = res["module_b"]
    return {
        "storm": res["storm_name"],
        "t0": t0,
        "requested_wind": mb["requested_wind_model_id"],
        "executed_wind": mb["executed_wind_model_id"],
        "wind_ckpt_sha": mb["wind_checkpoint_sha256"],
        "wind_kt": [h["prediction_kt"] for h in mb["wind_forecast"]],
        "executed_track": mb["executed_model_id"],
    }


def main() -> None:
    # 1. Sequence: BIPARJOY -> REMAL -> TAUKTAE -> BIPARJOY
    bip1 = run_step("BIPARJOY", "2023-06-13T00:00:00Z", "imd_lgbm")
    rem1 = run_step("REMAL", "2024-05-26T18:10:00Z", "imd_lgbm")
    tau1 = run_step("TAUKTAE", "2021-05-17T06:00:00Z", "imd_lgbm")
    bip2 = run_step("BIPARJOY", "2023-06-13T00:00:00Z", "imd_lgbm")
    assert bip1 == bip2, f"Cross-storm contamination: {bip1} != {bip2}"
    assert bip1["wind_kt"] != rem1["wind_kt"] != tau1["wind_kt"]

    # 2. Sequence: W0 -> LightGBM -> CompactGRU -> W0 on BIPARJOY
    w0_1 = run_step("BIPARJOY", "2023-06-13T00:00:00Z", "w0_persistence")
    lgbm = run_step("BIPARJOY", "2023-06-13T00:00:00Z", "imd_lgbm")
    gru = run_step("BIPARJOY", "2023-06-13T00:00:00Z", "imd_compact_gru")
    w0_2 = run_step("BIPARJOY", "2023-06-13T00:00:00Z", "w0_persistence")
    assert w0_1 == w0_2
    assert w0_1["wind_kt"] == [85.0, 85.0, 85.0]
    assert lgbm["wind_kt"] == [83.5, 78.5, 77.4]
    assert gru["wind_kt"] == [82.8, 79.0, 67.3]

    # 3. Simultaneous concurrent requests with different storms and wind models
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_a = pool.submit(run_step, "BIPARJOY", "2023-06-13T00:00:00Z", "imd_lgbm")
        f_b = pool.submit(run_step, "TAUKTAE", "2021-05-17T06:00:00Z", "imd_compact_gru")
        c_a = f_a.result()
        c_b = f_b.result()
    assert c_a == bip1
    assert c_b["wind_kt"] == [100.1, 97.6, 88.6]
    assert c_b["executed_wind"] == "imd_compact_gru"

    (OUT_DIR / "WIND_CACHE_INTEGRITY.json").write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "stateless_verified": True,
        "storm_sequence_biparjoy_remal_tauktae_biparjoy_identical": True,
        "model_sequence_w0_lgbm_gru_w0_identical": True,
        "concurrent_biparjoy_lgbm_vs_tauktae_gru_clean": True,
        "samples": {"bip_lgbm": bip1, "bip_gru": gru, "bip_w0": w0_1, "tau_gru": c_b},
    }, indent=2), encoding="utf-8")
    print("Gate 3 WIND_CACHE_INTEGRITY PASSED.")


if __name__ == "__main__":
    main()
