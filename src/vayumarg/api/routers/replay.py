"""Historical Cyclone Replay API Endpoints."""

from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from vayumarg.services.replay_service import ReplayService

router = APIRouter(prefix="/api/replay", tags=["Historical Replay Engine"])


class ReplayStepRequest(BaseModel):
    storm_name: str = Field(..., description="Target cyclone canonical name (e.g. BIPARJOY, AMPHAN)")
    issue_time_utc: str = Field(..., description="ISO 8601 UTC cutoff timestamp for forecast issuance")
    model_id: str = Field("constant_velocity_geodesic", description="Forecasting model or baseline")
    wind_model_id: Literal["w0_persistence", "b0_persistence", "imd_lgbm", "imd_compact_gru"] = Field(
        "w0_persistence", description="Wind forecast model: w0_persistence (default), imd_lgbm, imd_compact_gru"
    )
    include_verification: bool = Field(True, description="Whether to include retrospective ground-truth evaluation")
    agency: str = Field("IMD", description="Wind reference agency")


@router.get("/scenarios", summary="Retrieve Curated Replay Demonstration Scenarios")
def list_replay_scenarios() -> list[dict[str, Any]]:
    """Retrieve curated demonstration scenarios with verified satellite overpass timestamps."""
    return ReplayService.get_scenarios()


@router.get("/timeline", summary="Retrieve Replay Timeline for Storm")
def get_replay_timeline(
    storm_name: str = Query(..., description="Canonical storm name (e.g. BIPARJOY)")
) -> dict[str, Any]:
    """Retrieve full chronological timeline with satellite overpass alignment."""
    try:
        return ReplayService.get_timeline(storm_name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Storm '{storm_name}' not found.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Timeline generation error: {exc}") from exc


@router.post("/step", summary="Compute Synchronized Replay State at Issue Time T0")
def get_replay_step(req: ReplayStepRequest) -> dict[str, Any]:
    """Execute complete deterministic replay synchronization at issue timestamp T0."""
    try:
        return ReplayService.get_replay_step(
            storm_name=req.storm_name,
            issue_time_utc=req.issue_time_utc,
            model_id=req.model_id,
            include_verification=req.include_verification,
            agency=req.agency,
            wind_model_id=req.wind_model_id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Storm '{req.storm_name}' not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Replay step error: {exc}") from exc
