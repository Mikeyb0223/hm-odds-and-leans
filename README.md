# H&M Odds and Leans

Private Streamlit web application for historical head-to-head Over/Under lean analysis (MLB first, NFL/NBA ready).

## What's New in v0.3
- **Daily update support**: Sidebar shows last slate refresh time + one-click “Refresh Slate Now”
- **Selectable date ranges** on Prediction History page (From / To date pickers)
- Filtered prediction log by date
- Improved meta tracking for last slate update and full daily refresh

## Features
- Automatic current slate (with reliable fallback)
- Exact same home/away historical H2H totals (current + previous 5 seasons)
- Over % / Under % / Average total / Lean recommendation
- Admin panel to manually correct or add historical data
- Prediction logging + mark actual results (foundation for ML learning)
- Modern dark UI, mobile-friendly
- Password-protected (private for you + friends)
- Date-range filtering on all prediction data views

## Quick Start (Local)

```bash
cd hm-odds-and-leans
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Community Cloud
1. Push this repo to GitHub
2. Go to https://share.streamlit.io → New app
3. Select the repo, main file `app.py`
4. Add secrets:

```toml
APP_PASSWORD = "your-shared-password"
ADMIN_PASSWORD = "your-stronger-admin-password"
```

## Project Structure
- `app.py` – main entry + all pages
- `utils/` – calculator, data store, scrapers
- `data/` – historical overrides + prediction log + meta (JSON)

## Disclaimer
This tool provides historical pattern matching only. It is not betting advice. Past results do not guarantee future outcomes.
