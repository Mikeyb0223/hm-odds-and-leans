"""
H&M Odds and Leans
Private Streamlit app for historical H2H Over/Under leans.
v0.3.2 – Fixed ImportError on Streamlit Cloud
"""

import sys
from pathlib import Path

# Force the project root onto sys.path (fixes ImportError on Streamlit Cloud)
ROOT = Path(__file__).parent.resolve()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta

# ------------------------------------------------------------------
# Page config MUST be the first Streamlit command
# ------------------------------------------------------------------
st.set_page_config(
    page_title="H&M Odds and Leans",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Local imports (now safe)
from utils.calculator import calculate_lean, LeanResult
from utils.data_store import (
    get_override, set_override, log_prediction,
    get_prediction_log, update_prediction_result,
    get_meta,
)
from utils.refresh import deserialize_lean_result, refresh_daily_slate

# ------------------------------------------------------------------
# Modern styling
# ------------------------------------------------------------------
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #0f0f13 0%, #1a1a24 100%);
    }
    .main-header {
        font-size: 2.4rem;
        font-weight: 700;
        background: linear-gradient(90deg, #00d2ff, #3a7bd5);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        color: #a0a0b0;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }
    .lean-card {
        background: #1e1e2a;
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        border: 1px solid #2a2a3a;
        margin-bottom: 1rem;
    }
    .lean-over { color: #00e676; font-weight: 700; font-size: 1.4rem; }
    .lean-under { color: #ff5252; font-weight: 700; font-size: 1.4rem; }
    .lean-none { color: #ffd740; font-weight: 700; font-size: 1.4rem; }
    .metric-label { color: #8888a0; font-size: 0.85rem; }
    .stButton>button { border-radius: 8px; font-weight: 600; }
    div[data-testid="stMetricValue"] { font-size: 1.3rem; }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------
# Auth
# ------------------------------------------------------------------
def check_password() -> bool:
    def password_entered():
        try:
            correct = st.secrets.get("APP_PASSWORD", "demo")
        except Exception:
            correct = "demo"
        if st.session_state.get("password") == correct:
            st.session_state["authenticated"] = True
            if "password" in st.session_state:
                del st.session_state["password"]
        else:
            st.session_state["authenticated"] = False

    if st.session_state.get("authenticated"):
        return True

    st.markdown('<div class="main-header">H&M Odds and Leans</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Private access for friends & family</div>', unsafe_allow_html=True)
    st.text_input("Password", type="password", on_change=password_entered, key="password")
    if "authenticated" in st.session_state and not st.session_state["authenticated"]:
        st.error("Incorrect password")
    return False


if not check_password():
    st.stop()


# ------------------------------------------------------------------
# Daily update helper
# ------------------------------------------------------------------
def show_update_status():
    try:
        meta = get_meta()
        last = meta.get("last_slate_update")
        if last:
            dt = datetime.fromisoformat(last)
            st.caption(f"Last slate refresh: {dt.strftime('%Y-%m-%d %H:%M')} UTC")
        else:
            st.caption("Slate has not been refreshed yet today")
    except Exception:
        st.caption("Update status unavailable")


# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📊 H&M Odds and Leans")
    st.caption("Historical H2H Over/Under engine")
    page = st.radio(
        "Navigation",
        ["Tonight's Slate", "Batch View", "Single Matchup", "Admin Panel", "Prediction History"],
        label_visibility="collapsed",
    )
    st.divider()
    show_update_status()
    if st.button("🔄 Refresh Slate Now", width='stretch'):
        try:
            daily_slate = refresh_daily_slate(force=True)
            st.success(f"Slate refreshed for {len(daily_slate)} game(s)")
        except Exception:
            st.warning("Could not refresh today’s slate")
        st.rerun()
    st.divider()
    st.caption("v0.3.2 • Private")
    st.caption("Same home/away only • Current + last 5 seasons")


# ------------------------------------------------------------------
# Helper: display lean result nicely
# ------------------------------------------------------------------
def render_lean(result: LeanResult):
    lean_class = "lean-none"
    if result.lean == "Over":
        lean_class = "lean-over"
    elif result.lean == "Under":
        lean_class = "lean-under"

    conf_color = {"High": "#00e676", "Medium": "#ffd740", "Low": "#ff8a65", "None": "#888"}.get(result.confidence, "#888")

    st.markdown(f"""
    <div class="lean-card">
        <div style="font-size:1.15rem;font-weight:600;margin-bottom:0.4rem;">
            {result.away_team} @ {result.home_team}
        </div>
        <div class="{lean_class}">{result.lean}</div>
        <div style="margin-top:0.3rem;font-size:0.9rem;color:{conf_color};">
            Confidence: {result.confidence}
        </div>
        <div style="margin-top:0.9rem;display:flex;gap:1.8rem;flex-wrap:wrap;">
            <div><div class="metric-label">Current Line</div><div style="font-size:1.2rem;">{result.current_line}</div></div>
            <div><div class="metric-label">N</div><div style="font-size:1.2rem;">{result.n}</div></div>
            <div><div class="metric-label">Avg Total</div><div style="font-size:1.2rem;">{result.avg_total}</div></div>
        </div>
        <div style="margin-top:0.9rem;display:flex;gap:2rem;flex-wrap:wrap;">
            <div>
                <div class="metric-label">Raw Over / Under</div>
                <div style="font-size:1.05rem;">
                    <span style="color:#00e676;">{result.raw_over_pct}%</span> /
                    <span style="color:#ff5252;">{result.raw_under_pct}%</span>
                </div>
            </div>
            <div>
                <div class="metric-label">Risk-Adjusted Over / Under</div>
                <div style="font-size:1.15rem;font-weight:600;">
                    <span style="color:#00e676;">{result.adjusted_over_pct}%</span> /
                    <span style="color:#ff5252;">{result.adjusted_under_pct}%</span>
                </div>
            </div>
        </div>
        <div style="margin-top:0.6rem;color:#888;font-size:0.9rem;">{result.sample_note}</div>
    </div>
    """, unsafe_allow_html=True)


def run_matchup(away: str, home: str, line: float, should_log: bool = True) -> LeanResult:
    matchup_key = f"{away.strip()}@{home.strip()}".lower()
    try:
        override = get_override(matchup_key)
    except Exception:
        override = None
    totals = override if override else []
    result = calculate_lean(
        matchup=f"{away} @ {home}",
        home_team=home,
        away_team=away,
        current_line=line,
        historical_totals=totals,
    )
    if should_log:
        try:
            log_prediction(
                matchup=result.matchup,
                line=result.current_line,
                over_pct=result.raw_over_pct,
                under_pct=result.raw_under_pct,
                lean=result.lean,
                n=result.n,
                avg_total=result.avg_total,
            )
        except Exception:
            pass
    return result


try:
    daily_slate = refresh_daily_slate()
except Exception:
    daily_slate = []


# ------------------------------------------------------------------
# Pages
# ------------------------------------------------------------------
if page == "Tonight's Slate":
    st.markdown('<div class="main-header">Tonight\'s Slate</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Automatic H2H leans for today’s games</div>', unsafe_allow_html=True)

    col_a, col_b = st.columns([3, 1])
    with col_a:
        show_update_status()
    with col_b:
        if st.button("Refresh Now"):
            try:
                daily_slate = refresh_daily_slate(force=True)
                st.success(f"Slate refreshed for {len(daily_slate)} game(s)")
            except Exception:
                st.warning("Could not refresh today’s slate")
            st.rerun()

    if not daily_slate:
        st.info("No games loaded.")
    else:
        for game in daily_slate:
            result = deserialize_lean_result(game["result"])
            with st.expander(f"{game['away']} @ {game['home']}  •  O/U {game['line']}  •  {game['time']}", expanded=False):
                render_lean(result)
                if result.n == 0:
                    st.caption("No historical same-home/away data yet. Add it in Admin Panel.")

elif page == "Batch View":
    st.markdown('<div class="main-header">Batch View</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Run leans on multiple games at once</div>', unsafe_allow_html=True)

    show_update_status()
    if daily_slate:
        st.write("Click the button below to calculate leans for the entire current slate.")
        if st.button("Run Full Slate", type="primary"):
            rows = []
            for game in daily_slate:
                result = deserialize_lean_result(game["result"])
                rows.append({
                    "Matchup": result.matchup,
                    "Line": result.current_line,
                    "N": result.n,
                    "Avg": result.avg_total,
                    "Raw Over": result.raw_over_pct,
                    "Raw Under": result.raw_under_pct,
                    "Adj Over": result.adjusted_over_pct,
                    "Adj Under": result.adjusted_under_pct,
                    "Lean": result.lean,
                    "Confidence": result.confidence,
                    "Note": result.sample_note,
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, width='stretch', hide_index=True)
            st.success(f"Processed {len(rows)} games. Results also logged for learning.")
    else:
        st.info("No slate available.")

elif page == "Single Matchup":
    st.markdown('<div class="main-header">Single Matchup</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Run the exact H2H model on any game</div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        away = st.text_input("Away Team", placeholder="e.g. Rays")
    with col2:
        home = st.text_input("Home Team", placeholder="e.g. Rockies")
    with col3:
        line = st.number_input("Current O/U Line", min_value=0.0, value=8.5, step=0.5)

    st.write("")
    if st.button("Calculate Lean", type="primary", width='stretch'):
        if not away or not home:
            st.warning("Enter both teams")
        else:
            result = run_matchup(away, home, line)
            render_lean(result)
            if result.n == 0:
                st.info("No historical data found. Go to Admin Panel to add totals for this matchup.")

elif page == "Admin Panel":
    st.markdown('<div class="main-header">Admin Panel</div>', unsafe_allow_html=True)

    try:
        admin_correct = st.secrets.get("ADMIN_PASSWORD", "admin")
    except Exception:
        admin_correct = "admin"

    admin_pw = st.text_input("Admin Password", type="password", key="admin_pw")
    if admin_pw != admin_correct:
        st.warning("Enter admin password to continue")
        st.stop()

    st.success("Admin access granted")

    st.subheader("Add / Override Historical Totals")
    with st.form("override_form"):
        m_key = st.text_input("Matchup key (e.g. rays@rockies)", help="Lowercase away@home")
        totals_str = st.text_area("Historical totals (comma separated)", placeholder="17, 14, 5, 12.5, 9")
        note = st.text_input("Note (optional)")
        submitted = st.form_submit_button("Save Override")

        if submitted and m_key and totals_str:
            try:
                totals = [float(x.strip()) for x in totals_str.split(",") if x.strip()]
                ok = set_override(m_key.strip().lower(), totals, note)
                if ok:
                    st.success(f"Saved {len(totals)} totals for {m_key}")
                else:
                    st.warning("Could not write to disk (Streamlit Cloud is mostly read-only). Data will not persist after restart.")
            except ValueError:
                st.error("Could not parse totals – use numbers separated by commas")

    st.divider()
    st.subheader("Daily / Full Refresh")
    if st.button("Mark Full Daily Refresh Complete"):
        try:
            daily_slate = refresh_daily_slate(force=True)
            st.success(f"Daily refresh completed for {len(daily_slate)} game(s)")
        except Exception:
            st.warning("Could not complete daily refresh")

elif page == "Prediction History":
    st.markdown('<div class="main-header">Prediction History</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Logged leans – filter by date range</div>', unsafe_allow_html=True)

    today = date.today()
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        start_date = st.date_input("From", value=today - timedelta(days=14), max_value=today)
    with col2:
        end_date = st.date_input("To", value=today, max_value=today)
    with col3:
        st.write("")
        st.write("")
        apply_filter = st.button("Apply Filter", type="primary")

    if start_date > end_date:
        st.error("Start date must be before or equal to end date")
        st.stop()

    try:
        log = get_prediction_log(start_date=start_date, end_date=end_date)
    except Exception:
        log = []

    if not log:
        st.info(f"No predictions found between {start_date} and {end_date}.")
    else:
        df = pd.DataFrame(log)
        preferred = ["id", "date", "timestamp", "matchup", "line", "n", "avg_total",
                     "over_pct", "under_pct", "lean", "actual_total", "correct"]
        cols = [c for c in preferred if c in df.columns] + [c for c in df.columns if c not in preferred]
        df = df[cols]
        st.dataframe(df, width='stretch', hide_index=True)
        st.caption(f"Showing {len(df)} prediction(s) from {start_date} to {end_date}")

        st.divider()
        st.subheader("Mark Actual Result (for learning)")
        st.caption("After a game finishes, enter the final total so the system can track accuracy.")

        with st.form("mark_result"):
            pred_id = st.number_input("Prediction ID", min_value=1, step=1)
            actual = st.number_input("Actual Total Runs/Points", min_value=0.0, step=0.5)
            if st.form_submit_button("Save Actual Result"):
                try:
                    ok = update_prediction_result(int(pred_id), float(actual))
                    if ok:
                        st.success(f"Updated prediction #{pred_id} with actual total {actual}")
                        st.rerun()
                    else:
                        st.error("Prediction ID not found or could not write")
                except Exception as e:
                    st.error(f"Error: {e}")


# Footer disclaimer
st.divider()
st.caption("H&M Odds and Leans • Historical pattern matching only • Not betting advice • Past results do not guarantee future outcomes")
