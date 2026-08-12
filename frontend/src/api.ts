export interface PricePoint {
  date: string;
  close: number;
  sma_short: number;
  sma_long: number;
  rsi: number;
}

export interface EquityPoint {
  date: string;
  equity: number;
}

export interface AnalyzeResponse {
  ticker: string;
  params: { short_window: number; long_window: number; days: number };
  latest: { price: number; rsi: number; annualized_volatility_pct: number };
  series: PricePoint[];
  backtest: {
    equity_curve: EquityPoint[];
    total_return_pct: number;
    sharpe_ratio: number;
    max_drawdown_pct: number;
    win_rate_pct: number;
    num_trades: number;
  };
  ai_signal: {
    action: "BUY" | "SELL" | "HOLD";
    confidence_pct: number;
    predicted_direction: string;
    model_accuracy_pct: number;
  };
}

export interface AnalyzeParams {
  ticker: string;
  short: number;
  long: number;
  days: number;
}

export async function analyze(params: AnalyzeParams): Promise<AnalyzeResponse> {
  const query = new URLSearchParams({
    ticker: params.ticker,
    short: String(params.short),
    long: String(params.long),
    days: String(params.days),
  });
  const resp = await fetch(`/api/analyze?${query.toString()}`);
  if (!resp.ok) {
    const detail = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(detail.detail ?? "Request failed");
  }
  return resp.json();
}
