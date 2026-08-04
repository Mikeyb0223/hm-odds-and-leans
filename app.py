"""
H&M Odds and Leans
Private Streamlit app for historical H2H Over/Under leans.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from utils.calculator import calculate_lean, LeanResult
from utils.data_store import (
    get_override, set_override, log_prediction,
    get_prediction_log, update_prediction_result
)
from utils.scrapers import get_todays_mlb_slate

# ------------------------------------------------------------------
# Page config & modern styling
# ------------------------------------------------------------------
st.set_page_config(
    page_title="H&M Odds and Leans",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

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
        if st.session_state["password"] == st.secrets.get("APP_PASSWORD", "demo"):
            st.session_state["authenticated"] = True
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
    st.caption("v0.2 • Private")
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

    st.markdown(f"""
    <div class="lean-card">
        <div style="font-size:1.15rem;font-weight:600;margin-bottom:0.4rem;">
            {result.away_team} @ {result.home_team}
        </div>
        <div class="{lean_class}">{result.lean}</div>
        <div style="margin-top:0.8rem;display:flex;gap:2rem;flex-wrap:wrap;">
            <div><div class="metric-label">Current Line</div><div style="font-size:1.2rem;">{result.current_line}</div></div>
            <div><div class="metric-label">N</div><div style="font-size:1.2rem;">{result.n}</div></div>
            <div><div class="metric-label">Avg Total</div><div style="font-size:1.2rem;">{result.avg_total}</div></div>
            <div><div class="metric-label">Over %</div><div style="font-size:1.2rem;color:#00e676;">{result.over_pct}%</div></div>
            <div><div class="metric-label">Under %</div><div style="font-size:1.2rem;color:#ff5252;">{result.under_pct}%</div></div>
        </div>
        <div style="margin-top:0.6rem;color:#888;font-size:0.9rem;">{result.sample_note}</div>
    </div>
    """, unsafe_allow_html=True)


def run_matchup(away: str, home: str, line: float) -> LeanResult:
    matchup_key = f"{away.strip()}@{home.strip()}".lower()
    override = get_override(matchup_key)
    totals = override if override else []
    result = calculate_lean(
        matchup=f"{away} @ {home}",
        home_team=home,
        away_team=away,
        current_line=line,
        historical_totals=totals,
    )
    log_prediction(
        matchup=result.matchup,
        line=result.current_line,
        over_pct=result.over_pct,
        under_pct=result.under_pct,
        lean=result.lean,
        n=result.n,
        avg_total=result.avg_total,
    )
    return result


# ------------------------------------------------------------------
# Pages
# ------------------------------------------------------------------
if page == "Tonight's Slate":
    st.markdown('<div class="main-header">Tonight\'s Slate</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Automatic H2H leans for today’s games</div>', unsafe_allow_html=True)

    slate = get_todays_mlb_slate()
    if not slate:
        st.info("No games loaded.")
    else:
        for game in slate:
            with st.expander(f"{game['away']} @ {game['home']}  •  O/U {game['line']}  •  {game['time']}", expanded=False):
                result = run_matchup(game["away"], game["home"], game["line"])
                render_lean(result)
                if result.n == 0:
                    st.caption("No historical same-home/away data yet. Add it in Admin Panel.")

elif page == "Batch View":
    st.markdown('<div class="main-header">Batch View</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Run leans on multiple games at once</div>', unsafe_allow_html=True)

    slate = get_todays_mlb_slate()
    if slate:
        st.write("Click the button below to calculate leans for the entire current slate.")
        if st.button("Run Full Slate", type="primary"):
            rows = []
            for game in slate:
                result = run_matchup(game["away"], game["home"], game["line"])
                rows.append({
                    "Matchup": result.matchup,
                    "Line": result.current_line,
                    "N": result.n,
                    "Avg": result.avg_total,
                    "Over %": result.over_pct,
                    "Under %": result.under_pct,
                    "Lean": result.lean,
                    "Note": result.sample_note,
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Color lean column conceptually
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
    if st.button("Calculate Lean", type="primary", use_container_width=True):
        if not away or not home:
            st.warning("Enter both teams")
        else:
            result = run_matchup(away, home, line)
            render_lean(result)
            if result.n == 0:
                st.info("No historical data found. Go to Admin Panel to add totals for this matchup.")

elif page == "Admin Panel":
    st.markdown('<div class="main-header">Admin Panel</div>', unsafe_allow_html=True)

    admin_pw = st.text_input("Admin Password", type="password", key="admin_pw")
    if admin_pw != st.secrets.get("ADMIN_PASSWORD", "admin"):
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
                set_override(m_key.strip().lower(), totals, note)
                st.success(f"Saved {len(totals)} totals for {m_key}")
            except ValueError:
                st.error("Could not parse totals – use numbers separated by commas")

    st.divider()
    st.subheader("Quick load known matchups")
    st.caption("These were pre-loaded from verified Baseball-Reference data.")

elif page == "Prediction History":
    st.markdown('<div class="main-header">Prediction History</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Logged leans – foundation for the learning layer</div>', unsafe_allow_html=True)

    log = get_prediction_log()
    if not log:
        st.info("No predictions logged yet. Run some matchups first.")
    else:
        df = pd.DataFrame(log)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Mark Actual Result (for learning)")
        st.caption("After a game finishes, enter the final total so the system can track accuracy.")

        with st.form("mark_result"):
            pred_id = st.number_input("Prediction ID", min_value=1, step=1)
            actual = st.number_input("Actual Total Runs/Points", min_value=0.0, step=0.5)
            if st.form_submit_button("Save Actual Result"):
                ok = update_prediction_result(int(pred_id), float(actual))
                if ok:
                    st.success(f"Updated prediction #{pred_id} with actual total {actual}")
                    st.rerun()
                else:
                    st.error("Prediction ID not found")


# Footer disclaimer
st.divider()
st.caption("H&M Odds and Leans • Historical pattern matching only • Not betting advice • Past results do not guarantee future outcomes")
