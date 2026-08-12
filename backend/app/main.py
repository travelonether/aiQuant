"""FastAPI application entry point for aiQuant."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from . import __version__, quant
from .models import AnalyzeResponse, HealthResponse

app = FastAPI(
    title="aiQuant API",
    description="AI-powered quantitative trading analytics.",
    version=__version__,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="aiQuant", version=__version__)


@app.get("/api/analyze", response_model=AnalyzeResponse)
def analyze(
    ticker: str = Query("AAPL", min_length=1, max_length=8),
    short: int = Query(20, ge=2, le=100),
    long: int = Query(50, ge=5, le=250),
    days: int = Query(500, ge=60, le=2000),
) -> AnalyzeResponse:
    try:
        result = quant.analyze(ticker=ticker, short_window=short, long_window=long, days=days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return AnalyzeResponse(**result)
