"""Pydantic response models for the aiQuant API."""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class PricePoint(BaseModel):
    date: str
    close: float
    sma_short: float
    sma_long: float
    rsi: float


class EquityPoint(BaseModel):
    date: str
    equity: float


class AnalyzeParams(BaseModel):
    short_window: int
    long_window: int
    days: int


class LatestSnapshot(BaseModel):
    price: float
    rsi: float
    annualized_volatility_pct: float


class Backtest(BaseModel):
    equity_curve: list[EquityPoint]
    total_return_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    win_rate_pct: float
    num_trades: int


class AISignalModel(BaseModel):
    action: str
    confidence_pct: float
    predicted_direction: str
    model_accuracy_pct: float


class AnalyzeResponse(BaseModel):
    ticker: str
    params: AnalyzeParams
    latest: LatestSnapshot
    series: list[PricePoint]
    backtest: Backtest
    ai_signal: AISignalModel
