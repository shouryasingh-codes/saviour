from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

from saviour.engine import SaviourEngine

from .schemas import (
    AssessmentResultResponse,
    AssessmentSubmitRequest,
    ReplyRequest,
    ReplyResponse,
    SessionCreateResponse,
    StartSimulationResponse,
    SummaryResponse,
)


try:
    from fastapi import FastAPI, Request, status
    from fastapi.responses import JSONResponse
    from fastapi.staticfiles import StaticFiles
except ImportError:  # Local test runtime can run the stdlib server without FastAPI.
    FastAPI = None  # type: ignore[assignment]
    Request = object  # type: ignore[assignment]
    status = None  # type: ignore[assignment]
    JSONResponse = None  # type: ignore[assignment]
    StaticFiles = None  # type: ignore[assignment]


PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = PROJECT_ROOT / "web"
DEFAULT_DB = PROJECT_ROOT / "data" / "saviour.db"


def build_engine() -> SaviourEngine:
    db_path = os.getenv("SAVIOUR_DB", str(DEFAULT_DB))
    return SaviourEngine(db_path)


def build_api() -> Any:
    if FastAPI is None:
        raise RuntimeError("FastAPI is not installed. Install requirements.txt or run the local stdlib server.")

    api_app = FastAPI(
        title="SAVIOUR Adaptive Communication Trainer",
        version="5.0.0",
        description="Hybrid ML plus GenAI-ready corporate communication simulator.",
    )
    engine = build_engine()

    @api_app.exception_handler(ValueError)
    async def value_error_handler(_: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"error": str(exc)})

    @api_app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "saviour"}

    @api_app.post(
        "/api/sessions",
        response_model=SessionCreateResponse,
        status_code=status.HTTP_201_CREATED,
    )
    async def create_session() -> dict[str, Any]:
        return await asyncio.to_thread(engine.create_session)

    @api_app.post(
        "/api/sessions/{session_id}/assessment",
        response_model=AssessmentResultResponse,
    )
    async def submit_assessment(session_id: str, request: AssessmentSubmitRequest) -> dict[str, Any]:
        return await asyncio.to_thread(engine.submit_assessment, session_id, request.answers)

    @api_app.post(
        "/api/sessions/{session_id}/start",
        response_model=StartSimulationResponse,
    )
    async def start_simulation(session_id: str) -> dict[str, Any]:
        return await asyncio.to_thread(engine.start_simulation, session_id)

    @api_app.post(
        "/api/sessions/{session_id}/reply",
        response_model=ReplyResponse,
    )
    async def reply_to_simulation(session_id: str, request: ReplyRequest) -> dict[str, Any]:
        return await asyncio.to_thread(engine.reply_to_simulation, session_id, request.answer)

    @api_app.get(
        "/api/sessions/{session_id}/summary",
        response_model=SummaryResponse,
    )
    async def summary(session_id: str) -> dict[str, Any]:
        return await asyncio.to_thread(engine.summary, session_id)

    if WEB_ROOT.exists():
        api_app.mount("/", StaticFiles(directory=str(WEB_ROOT), html=True), name="web")

    return api_app


try:
    api = build_api()
except RuntimeError:
    api = None
