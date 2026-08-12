"""Core quantitative analytics for aiQuant.

The functions here are fully self-contained: price history is generated
deterministically from the ticker symbol so the app runs end-to-end without
any external market-data provider or network access. Swapping in a real data
source later only requires replacing :func:`generate_price_series`.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

TRADING_DAYS_PER_YEAR = 252


def _seed_from_ticker(ticker: str) -> int:
    """Derive a stable RNG seed from a ticker symbol.

    Uses a content hash (not the salted built-in ``hash``) so the same ticker
    yields the same history across processes and restarts.
    """
    digest = hashlib.md5(ticker.upper().encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def generate_price_series(ticker: str, days: int = 500) -> pd.DataFrame:
    """Generate a deterministic synthetic OHLC price series for a ticker.

    Uses geometric Brownian motion with a mild ticker-specific drift so that
    each symbol produces a distinct-but-reproducible history.
    """
    days = int(np.clip(days, 60, 2000))
    rng = np.random.default_rng(_seed_from_ticker(ticker))

    drift = rng.uniform(-0.0002, 0.0006)
    volatility = rng.uniform(0.01, 0.03)
    start_price = rng.uniform(30.0, 400.0)

    shocks = rng.normal(loc=drift, scale=volatility, size=days)
    log_prices = np.log(start_price) + np.cumsum(shocks)
    close = np.exp(log_prices)

    intraday = np.abs(rng.normal(scale=volatility, size=days)) * close
    high = close + intraday * rng.uniform(0.2, 0.8, size=days)
    low = close - intraday * rng.uniform(0.2, 0.8, size=days)
    open_ = np.concatenate([[start_price], close[:-1]])
    volume = rng.integers(1_000_000, 20_000_000, size=days)

    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)

    return pd.DataFrame(
        {
            "date": dates,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index."""
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50.0)


def add_indicators(df: pd.DataFrame, short_window: int, long_window: int) -> pd.DataFrame:
    """Attach moving averages, RSI, and rolling volatility to a price frame."""
    out = df.copy()
    out["sma_short"] = out["close"].rolling(short_window, min_periods=1).mean()
    out["sma_long"] = out["close"].rolling(long_window, min_periods=1).mean()
    out["rsi"] = rsi(out["close"])
    out["returns"] = out["close"].pct_change().fillna(0.0)
    out["volatility"] = (
        out["returns"].rolling(21, min_periods=1).std() * np.sqrt(TRADING_DAYS_PER_YEAR)
    )
    return out


@dataclass
class BacktestResult:
    equity_curve: list[dict]
    total_return_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    win_rate_pct: float
    num_trades: int


def backtest_sma_crossover(df: pd.DataFrame) -> BacktestResult:
    """Backtest a long-only SMA crossover strategy.

    Goes long when the short SMA is above the long SMA, flat otherwise. Positions
    are applied on the next bar to avoid look-ahead bias.
    """
    data = df.copy()
    signal = (data["sma_short"] > data["sma_long"]).astype(float)
    position = signal.shift(1).fillna(0.0)

    strat_returns = position * data["returns"]
    equity = (1 + strat_returns).cumprod()

    total_return = float(equity.iloc[-1] - 1.0) * 100.0

    std = strat_returns.std()
    sharpe = (
        float(strat_returns.mean() / std * np.sqrt(TRADING_DAYS_PER_YEAR))
        if std > 0
        else 0.0
    )

    running_max = equity.cummax()
    drawdown = equity / running_max - 1.0
    max_drawdown = float(drawdown.min()) * 100.0

    trades = position.diff().fillna(0.0)
    num_trades = int((trades != 0).sum())

    active = strat_returns[position > 0]
    win_rate = float((active > 0).mean()) * 100.0 if len(active) else 0.0

    equity_curve = [
        {"date": d.strftime("%Y-%m-%d"), "equity": round(float(e), 4)}
        for d, e in zip(data["date"], equity)
    ]

    return BacktestResult(
        equity_curve=equity_curve,
        total_return_pct=round(total_return, 2),
        sharpe_ratio=round(sharpe, 2),
        max_drawdown_pct=round(max_drawdown, 2),
        win_rate_pct=round(win_rate, 2),
        num_trades=num_trades,
    )


@dataclass
class AISignal:
    action: str
    confidence_pct: float
    predicted_direction: str
    model_accuracy_pct: float


def ai_signal(df: pd.DataFrame) -> AISignal:
    """Predict next-day direction with logistic regression on lagged features.

    Features are recent returns and RSI. The most recent row is held out for the
    live prediction; the rest form a simple train/validation split.
    """
    data = df.copy()
    for lag in (1, 2, 3, 5):
        data[f"ret_lag_{lag}"] = data["returns"].shift(lag)
    data["rsi_norm"] = (data["rsi"] - 50.0) / 50.0

    feature_cols = ["ret_lag_1", "ret_lag_2", "ret_lag_3", "ret_lag_5", "rsi_norm"]
    data["target"] = (data["returns"].shift(-1) > 0).astype(int)

    model_rows = data.dropna(subset=feature_cols + ["target"]).iloc[:-1]
    if len(model_rows) < 50:
        return AISignal("HOLD", 50.0, "flat", 50.0)

    split = int(len(model_rows) * 0.8)
    train, valid = model_rows.iloc[:split], model_rows.iloc[split:]

    scaler = StandardScaler()
    x_train = scaler.fit_transform(train[feature_cols])
    model = LogisticRegression(max_iter=1000)
    model.fit(x_train, train["target"])

    if len(valid):
        x_valid = scaler.transform(valid[feature_cols])
        accuracy = float((model.predict(x_valid) == valid["target"]).mean()) * 100.0
    else:
        accuracy = 50.0

    latest = data.dropna(subset=feature_cols).iloc[[-1]]
    x_latest = scaler.transform(latest[feature_cols])
    prob_up = float(model.predict_proba(x_latest)[0, 1])

    if prob_up >= 0.55:
        action, direction = "BUY", "up"
    elif prob_up <= 0.45:
        action, direction = "SELL", "down"
    else:
        action, direction = "HOLD", "flat"

    confidence = abs(prob_up - 0.5) * 2 * 100.0

    return AISignal(
        action=action,
        confidence_pct=round(confidence, 1),
        predicted_direction=direction,
        model_accuracy_pct=round(accuracy, 1),
    )


def analyze(ticker: str, short_window: int, long_window: int, days: int) -> dict:
    """Run the full aiQuant pipeline for a ticker and return a JSON-ready dict."""
    if short_window >= long_window:
        raise ValueError("short_window must be smaller than long_window")

    prices = generate_price_series(ticker, days)
    enriched = add_indicators(prices, short_window, long_window)
    backtest = backtest_sma_crossover(enriched)
    signal = ai_signal(enriched)

    series = [
        {
            "date": row.date.strftime("%Y-%m-%d"),
            "close": round(float(row.close), 2),
            "sma_short": round(float(row.sma_short), 2),
            "sma_long": round(float(row.sma_long), 2),
            "rsi": round(float(row.rsi), 1),
        }
        for row in enriched.itertuples()
    ]

    latest = enriched.iloc[-1]
    return {
        "ticker": ticker.upper(),
        "params": {
            "short_window": short_window,
            "long_window": long_window,
            "days": len(enriched),
        },
        "latest": {
            "price": round(float(latest.close), 2),
            "rsi": round(float(latest.rsi), 1),
            "annualized_volatility_pct": round(float(latest.volatility) * 100.0, 2),
        },
        "series": series,
        "backtest": {
            "equity_curve": backtest.equity_curve,
            "total_return_pct": backtest.total_return_pct,
            "sharpe_ratio": backtest.sharpe_ratio,
            "max_drawdown_pct": backtest.max_drawdown_pct,
            "win_rate_pct": backtest.win_rate_pct,
            "num_trades": backtest.num_trades,
        },
        "ai_signal": {
            "action": signal.action,
            "confidence_pct": signal.confidence_pct,
            "predicted_direction": signal.predicted_direction,
            "model_accuracy_pct": signal.model_accuracy_pct,
        },
    }
