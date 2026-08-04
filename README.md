# H&M Odds and Leans

Private Streamlit web application for historical head-to-head Over/Under lean analysis across MLB, NFL, and NBA.

## Features
- Fully automatic current slate + odds loading (where public sources allow)
- Exact same home/away historical H2H totals (current season + previous 5 seasons)
- Over % / Under % / Average total / Lean recommendation
- Admin panel to manually correct or add historical data
- Prediction logging + simple learning layer that adjusts future leans based on past accuracy
- Modern dark UI, mobile-friendly
- Password-protected (private for you + friends)

## Quick Start (Local)

```bash
cd hm-odds-and-leans
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Community Cloud
1. Push this repo to GitHub
2. Go to share.streamlit.io → New app
3. Select the repo, main file `app.py`
4. Add secrets (see `.streamlit/secrets.toml.example`)

## Secrets
Create `.streamlit/secrets.toml` (or set in Streamlit Cloud):

```toml
APP_PASSWORD = "your-shared-password"
ADMIN_PASSWORD = "your-stronger-admin-password"
```

## Project Structure
- `app.py` – main entry
- `pages/` – multi-page (Admin, History, etc.)
- `utils/` – scrapers, calculators, ML helpers
- `data/` – cached historical totals + prediction log (SQLite or JSON)

## Disclaimer
This tool provides historical pattern matching only. It is not betting advice. Past results do not guarantee future outcomes.
