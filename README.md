# Home Appliance Consumption Decision Dashboard

A Dash-based prototype for a decision-centric dashboard to help consumers choose mid-range small appliances.

## Features
- Global filters: platform, category, date range.
- Price time-series chart with promotion markers.
- Promotion calendar (basic visualization).
- KPI cards (lowest price, average price, volatility, return rate).
- Comment-topic bar chart (topic frequency).
- Radar risk chart (multi-dimensional risk).
- Product cards with cross-platform price buttons and "regret" warnings.
- Product comparison (choose up to 3).

## Setup

1. Clone the repo.
2. Place your CSV at `data/home_appliance_dashboard_data.csv`. Expected CSV columns:

## 4. Run locally:
python app.py

markdown
Copy code
Visit `http://127.0.0.1:8050`.

## Deploy to Render
- Create a Web Service on Render pointing to this repo.
- Build command: (default)
- Start command: `gunicorn app:server`
- Render will use the `Procfile` above.

## Notes
- For large datasets, consider pre-processing and using a DB or caching layer.
- The appraisal/regret model is a simple, explainable heuristic; replace with your model if needed.


