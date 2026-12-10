"""Gate 2: Profile Cold-Start Breakdown of ReplayService.get_replay_step (BIPARJOY B3 + w0_persistence)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
OUT_DIR = REPO / "reports/evaluation_sprint/E3D"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    timings = {}

    t0 = time.perf_counter()
    import torch  # noqa: F401
    timings["torch_import_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)

    t0 = time.perf_counter()
    if torch.cuda.is_available():
        _ = torch.zeros(1, device="cuda")
    timings["cuda_context_init_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)

    t0 = time.perf_counter()
    from vayumarg.services.cyclone_service import CycloneService
    _ = CycloneService.get_storm("BIPARJOY")
    timings["db_and_storm_history_load_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)

    t0 = time.perf_counter()
    from vayumarg.services.replay_service import ReplayService
    timings["replay_service_import_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)

    t0 = time.perf_counter()
    res = ReplayService.get_replay_step(
        storm_name="BIPARJOY",
        issue_time_utc="2023-06-13T00:00:00Z",
        model_id="track_hybrid_residual",
        wind_model_id="w0_persistence",
    )
    timings["first_get_replay_step_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)

    t0 = time.perf_counter()
    _ = ReplayService.get_replay_step(
        storm_name="BIPARJOY",
        issue_time_utc="2023-06-13T00:00:00Z",
        model_id="track_hybrid_residual",
        wind_model_id="w0_persistence",
    )
    timings["second_warm_get_replay_step_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)

    # Measure ExperimentalWindRunner cold load
    t0 = time.perf_counter()
    from vayumarg.ml.experimental_e2 import ExperimentalWindRunner
    wr = ExperimentalWindRunner()
    wr._load_lgbm()
    timings["lgbm_cold_load_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    t0 = time.perf_counter()
    wr._load_gru()
    timings["compact_gru_cold_load_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)

    timings["total_cold_script_ms"] = round(
        timings["torch_import_ms"]
        + timings["cuda_context_init_ms"]
        + timings["db_and_storm_history_load_ms"]
        + timings["first_get_replay_step_ms"],
        2,
    )
    timings["executed_model_id"] = res["module_b"]["executed_model_id"]
    timings["executed_wind_model_id"] = res["module_b"]["executed_wind_model_id"]
    (OUT_DIR / "COLD_START_PROFILING.json").write_text(json.dumps(timings, indent=2), encoding="utf-8")
    print(json.dumps(timings, indent=2))


if __name__ == "__main__":
    main()
