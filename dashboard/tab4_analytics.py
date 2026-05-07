# =============================================================================
# dashboard/tab4_analytics.py
# Strategic Analytics & ROI
# =============================================================================

import streamlit as st
import plotly.express as px
import pandas as pd
from utils.constants import MONTHLY_ENERGY_COST_2023, MONTH_NAMES, ML_ENGINE_NAME
from utils.helpers import format_inr

def render_tab4(df):
    st.header("Strategic ROI & Facility Analytics")
    
    # ── 1. Annual Savings Projection (Dynamic from Tab 2) ──────────────
    st.subheader("Projected Financial Impact")
    
    # Pull latest savings and batch duration from session state
    latest_savings = st.session_state.get('latest_savings', 0)
    x_days = st.session_state.get('X_days', 1)
    
    if latest_savings > 0:
        # Calculate how many of these batches run in a 300-day working year
        batches_per_year = 300 / x_days
        annual_savings = latest_savings * batches_per_year
        
        st.success(f"""
        **Dynamic ROI Projection:** Based on the {ML_ENGINE_NAME} and MILP schedule generated in Tab 2, 
        you are saving **{format_inr(latest_savings)}** over a **{x_days}-day** batch period. 
        
        By scaling this optimized 16-hour dual-shift strategy across a standard 300-day working year, the facility will realize an 
        **Annual Total Cost of Ownership (TCO) Reduction of approximately {format_inr(annual_savings)}**.
        """)
    elif 'schedule' in st.session_state:
        st.info("The current optimization successfully completed the quota, but no peak-tariff or rework savings were identified for this specific batch. Adjust health inputs or deadlines in Tab 2 to see dynamic savings.")
    else:
        st.warning("👈 Generate a schedule in the Optimization Engine to view your projected annual savings.")

    st.markdown("---")
    
    # ── 2. Historical Baseline View ────────────────────────────────────
    st.subheader("Annual Operational Baseline (2023)")
    st.markdown("This represents the unoptimized facility expenditure before deploying the IEIS system.")
    
    cost_data = pd.DataFrame([{"Month": MONTH_NAMES[m], "Expenditure": cost} for m, cost in MONTHLY_ENERGY_COST_2023.items()])
    
    fig = px.bar(
        cost_data, 
        x="Month", 
        y="Expenditure", 
        title="Total Energy Cost by Month (Facility Level)", 
        color_discrete_sequence=["#1f77b4"]
    )
    fig.update_layout(yaxis_tickprefix="₹")
    st.plotly_chart(fig, use_container_width=True)