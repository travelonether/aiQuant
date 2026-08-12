"""Unit tests for the quant analytics core."""

import pytest

from app import quant


def test_price_series_is_deterministic():
    a = quant.generate_price_series("AAPL", days=300)
    b = quant.generate_price_series("AAPL", days=300)
    assert len(a) == 300
    assert a["close"].tolist() == b["close"].tolist()


def test_different_tickers_diverge():
    a = quant.generate_price_series("AAPL", days=300)
    b = quant.generate_price_series("MSFT", days=300)
    assert a["close"].tolist() != b["close"].tolist()


def test_rsi_bounds():
    prices = quant.generate_price_series("TSLA", days=400)
    values = quant.rsi(prices["close"])
    assert values.between(0, 100).all()


def test_backtest_metrics_present():
    prices = quant.generate_price_series("NVDA", days=500)
    enriched = quant.add_indicators(prices, 20, 50)
    result = quant.backtest_sma_crossover(enriched)
    assert len(result.equity_curve) == 500
    assert result.num_trades >= 0
    assert -100.0 <= result.max_drawdown_pct <= 0.0


def test_analyze_shape():
    result = quant.analyze("AAPL", short_window=20, long_window=50, days=500)
    assert result["ticker"] == "AAPL"
    assert len(result["series"]) == 500
    assert result["ai_signal"]["action"] in {"BUY", "SELL", "HOLD"}
    assert 0 <= result["ai_signal"]["confidence_pct"] <= 100


def test_analyze_rejects_bad_windows():
    with pytest.raises(ValueError):
        quant.analyze("AAPL", short_window=50, long_window=20, days=500)
