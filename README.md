# H&M Odds and Leans

Private Streamlit web application for historical head-to-head Over/Under lean analysis (MLB first, NFL/NBA ready).

## What's New in v0.2
- **Tonight's Slate** page with real Aug 3 2026 games + lines (fallback)
- **Batch View** – run leans on the entire slate in one click
- **Mark Actual Result** on Prediction History (starts the learning data loop)
- Improved data store with prediction IDs
- Pre-loaded verified historical totals for:
  - Rays @ Rockies
  - Nationals @ Phillies
  - Pirates @ Brewers

## Features
- Fully automatic current slate (with reliable fallback)
- Exact same home/away historical H2H totals (current + previous 5 seasons)
- Over % / Under % / Average total / Lean recommendation
- Admin panel to manually correct or add historical data
- Prediction logging + ability to mark actual results (foundation for ML learning)
- Modern dark UI, mobile-friendly
- Password-protected (private for you + friends)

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
4. Add secrets (see `.streamlit/secrets.toml.example`)

## Secrets
```toml
APP_PASSWORD = "your-shared-password"
ADMIN_PASSWORD = "your-stronger-admin-password"
```

## Project Structure
- `app.py` – main entry + all pages
- `utils/` – calculator, data store, scrapers
- `data/` – historical overrides + prediction log (JSON)

## Disclaimer
This tool provides historical pattern matching only. It is not betting advice. Past results do not guarantee future outcomes.
