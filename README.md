# aiQuant

AI-powered quantitative trading analytics. aiQuant generates a market history
for any ticker, computes classic technical indicators, backtests a moving-average
crossover strategy, and produces a machine-learning trade signal — all rendered
in a modern dashboard.

The market data is **synthetic and deterministic** (seeded by the ticker symbol),
so the whole app runs end-to-end with no external market-data provider, API keys,
or network access. Swap in a real data source later by replacing
`generate_price_series` in `backend/app/quant.py`.

## Architecture

| Layer | Stack | Location |
| --- | --- | --- |
| Backend API | FastAPI · NumPy · pandas · scikit-learn | `backend/` |
| Frontend | React · TypeScript · Vite · Recharts | `frontend/` |

The FastAPI service exposes:

- `GET /api/health` — service health check.
- `GET /api/analyze?ticker=AAPL&short=20&long=50&days=500` — full analysis:
  price series with SMAs and RSI, an SMA-crossover backtest (return, Sharpe, max
  drawdown, win rate, trade count) and an ML next-day direction signal.

The Vite dev server proxies `/api` to the backend, so the browser talks to a
single origin during development.

## Getting started

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173.

### Tests

```bash
cd backend && source .venv/bin/activate && pytest
```

## Cloud Agent environment

`.cursor/environment.json` configures the Cursor Cloud Agent environment:

- `install` runs `.cursor/install.sh` to build the backend virtualenv and install
  frontend dependencies (idempotent).
- `terminals` launches the backend (`uvicorn`, port 8000) and frontend
  (`vite`, port 5173) dev servers.
