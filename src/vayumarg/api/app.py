"""FastAPI Application Factory for Vayumarg.

Authoritative operational backend is defined in `vayumarg.api.server:app`.
This module synchronizes the legacy `app.py` entrypoint with the full operational
application mounting all 4 primary contracts:
- POST /api/replay/step
- GET  /api/replay/timeline
- POST /v1/forecast
- POST /v1/analysis
"""

from fastapi import FastAPI
from vayumarg.api.server import app as operational_app


def create_app() -> FastAPI:
    """Return the canonical, fully-mounted operational application instance."""
    return operational_app


app: FastAPI = operational_app
