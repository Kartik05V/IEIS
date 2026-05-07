# =============================================================================
# app.py
# Industrial Energy Intelligence System (IEIS) — Main Entry Point
# =============================================================================

import streamlit as st
import pandas as pd

# ── Import Dashboard Tabs ──────────────────────────────────────────────────
from dashboard.tab1_overview import render_tab1
from dashboard.tab2_schedule import render_tab2
from dashboard.tab3_health import render_tab3
from dashboard.tab4_analytics import render_tab4

# ── App Configuration ───────────────────────────────────────────────────────
st.set_page_config(page_title="IEIS Drive-Shaft Optimizer", layout="wide")

st.title("⚙ Industrial Energy Intelligence System (IEIS)")
st.markdown("### AISI 4140 Steel Drive-Shaft Production Optimizer")

# ── Sidebar & Initialization ───────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/factory.png", width=80)
    st.header("Navigation")
    st.info("Status: Optimization Engine Ready (MILP)")

# Initializing Session State for the dataset
if 'df_historical' not in st.session_state:
    # Creating a dummy placeholder for the historical dataset required by Tab 4
    st.session_state['df_historical'] = pd.DataFrame()

# ── Tabs Navigation ────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "Tactical Floor Status", 
    "Optimization Engine", 
    "Post-Production Health Audit", 
    "Strategic Analytics"
])

with tab1:
    render_tab1()

with tab2:
    render_tab2()

with tab3:
    render_tab3()

with tab4:
    render_tab4(st.session_state['df_historical'])