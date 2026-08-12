import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyze, AnalyzeParams, AnalyzeResponse } from "./api";

const DEFAULTS: AnalyzeParams = { ticker: "AAPL", short: 20, long: 50, days: 500 };

function MetricCard({
  label,
  value,
  hint,
  tone = "neutral",
}: {
  label: string;
  value: string;
  hint?: string;
  tone?: "neutral" | "positive" | "negative";
}) {
  return (
    <div className={`metric metric--${tone}`}>
      <span className="metric__label">{label}</span>
      <span className="metric__value">{value}</span>
      {hint && <span className="metric__hint">{hint}</span>}
    </div>
  );
}

function SignalBadge({ signal }: { signal: AnalyzeResponse["ai_signal"] }) {
  const tone =
    signal.action === "BUY" ? "positive" : signal.action === "SELL" ? "negative" : "neutral";
  return (
    <div className={`signal signal--${tone}`}>
      <div className="signal__action">{signal.action}</div>
      <div className="signal__meta">
        <span>Confidence {signal.confidence_pct}%</span>
        <span>Model accuracy {signal.model_accuracy_pct}%</span>
        <span>Bias: {signal.predicted_direction}</span>
      </div>
    </div>
  );
}

export default function App() {
  const [form, setForm] = useState<AnalyzeParams>(DEFAULTS);
  const [data, setData] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function runAnalysis(params: AnalyzeParams) {
    setLoading(true);
    setError(null);
    try {
      const result = await analyze({ ...params, ticker: params.ticker.toUpperCase() });
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    runAnalysis(DEFAULTS);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    runAnalysis(form);
  }

  const priceData = data?.series ?? [];
  const equityData =
    data?.backtest.equity_curve.map((p) => ({ date: p.date, equity: p.equity })) ?? [];

  return (
    <div className="app">
      <header className="app__header">
        <div className="brand">
          <span className="brand__mark">aiQuant</span>
          <span className="brand__tag">AI-powered quantitative analytics</span>
        </div>
      </header>

      <form className="controls" onSubmit={onSubmit}>
        <label>
          Ticker
          <input
            value={form.ticker}
            maxLength={8}
            onChange={(e) => setForm({ ...form, ticker: e.target.value })}
          />
        </label>
        <label>
          Short SMA
          <input
            type="number"
            min={2}
            max={100}
            value={form.short}
            onChange={(e) => setForm({ ...form, short: Number(e.target.value) })}
          />
        </label>
        <label>
          Long SMA
          <input
            type="number"
            min={5}
            max={250}
            value={form.long}
            onChange={(e) => setForm({ ...form, long: Number(e.target.value) })}
          />
        </label>
        <label>
          History (days)
          <input
            type="number"
            min={60}
            max={2000}
            value={form.days}
            onChange={(e) => setForm({ ...form, days: Number(e.target.value) })}
          />
        </label>
        <button type="submit" disabled={loading}>
          {loading ? "Analyzing…" : "Run analysis"}
        </button>
      </form>

      {error && <div className="banner banner--error">{error}</div>}

      {data && (
        <main className="dashboard">
          <section className="panel panel--signal">
            <h2>
              {data.ticker} · AI signal
            </h2>
            <SignalBadge signal={data.ai_signal} />
          </section>

          <section className="metrics">
            <MetricCard label="Last price" value={`$${data.latest.price.toFixed(2)}`} />
            <MetricCard
              label="Strategy return"
              value={`${data.backtest.total_return_pct}%`}
              tone={data.backtest.total_return_pct >= 0 ? "positive" : "negative"}
              hint="SMA crossover"
            />
            <MetricCard
              label="Sharpe"
              value={data.backtest.sharpe_ratio.toFixed(2)}
              tone={data.backtest.sharpe_ratio >= 0 ? "positive" : "negative"}
            />
            <MetricCard
              label="Max drawdown"
              value={`${data.backtest.max_drawdown_pct}%`}
              tone="negative"
            />
            <MetricCard label="Win rate" value={`${data.backtest.win_rate_pct}%`} />
            <MetricCard label="Trades" value={String(data.backtest.num_trades)} />
            <MetricCard label="RSI (14)" value={data.latest.rsi.toFixed(1)} />
            <MetricCard
              label="Ann. volatility"
              value={`${data.latest.annualized_volatility_pct}%`}
            />
          </section>

          <section className="panel">
            <h2>Price &amp; moving averages</h2>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={priceData} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#233047" />
                <XAxis dataKey="date" minTickGap={48} stroke="#7688a8" fontSize={12} />
                <YAxis domain={["auto", "auto"]} stroke="#7688a8" fontSize={12} width={56} />
                <Tooltip
                  contentStyle={{ background: "#111a2e", border: "1px solid #233047" }}
                  labelStyle={{ color: "#cbd6ea" }}
                />
                <Line type="monotone" dataKey="close" stroke="#4f9dff" dot={false} name="Close" />
                <Line
                  type="monotone"
                  dataKey="sma_short"
                  stroke="#28d7a1"
                  dot={false}
                  name="SMA short"
                />
                <Line
                  type="monotone"
                  dataKey="sma_long"
                  stroke="#f0a94c"
                  dot={false}
                  name="SMA long"
                />
              </LineChart>
            </ResponsiveContainer>
          </section>

          <section className="panel">
            <h2>Backtest equity curve</h2>
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={equityData} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <defs>
                  <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#28d7a1" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="#28d7a1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#233047" />
                <XAxis dataKey="date" minTickGap={48} stroke="#7688a8" fontSize={12} />
                <YAxis domain={["auto", "auto"]} stroke="#7688a8" fontSize={12} width={56} />
                <Tooltip
                  contentStyle={{ background: "#111a2e", border: "1px solid #233047" }}
                  labelStyle={{ color: "#cbd6ea" }}
                />
                <Area
                  type="monotone"
                  dataKey="equity"
                  stroke="#28d7a1"
                  fill="url(#equityFill)"
                  name="Equity (×)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </section>
        </main>
      )}

      <footer className="app__footer">
        Synthetic, deterministic market data · for research &amp; demo purposes only.
      </footer>
    </div>
  );
}
