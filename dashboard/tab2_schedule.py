# =============================================================================
# dashboard/tab2_schedule.py
# =============================================================================

import streamlit as st
import pandas as pd
import math
from utils.constants import *
from utils.helpers import impute_vib_features, compute_scenario_a_cost, format_inr, zone_badge_html
from utils.scheduler import run_milp

def render_tab2():
    st.header("Optimization Engine")
    
    col1, col2 = st.columns(2)
    with col1: 
        X_days = st.number_input("Days Deadline", 1, 10, 5)
        
    with col2: 
        # Calculate the true mathematical limit based on integer hourly blocks
        max_hrs_per_day = math.floor((MAX_SHAFTS_PER_DAY + 0.1) / SHAFTS_PER_HOUR)
        true_max_cap = int(max_hrs_per_day * SHAFTS_PER_HOUR * X_days)
        
        N_shafts = st.number_input(
            f"Batch Size (Max: {true_max_cap} shafts)", 
            min_value=1, 
            max_value=true_max_cap, 
            value=min(100, true_max_cap),
            help=f"Calculated dynamically: {X_days} days × {max_hrs_per_day} max allowable hours/day."
        )
        
    st.subheader("Machine Health Input")
    cols = st.columns(5)
    vib_inputs = {}
    for i, m in enumerate(MACHINES):
        with cols[i]:
            val = st.number_input(MACHINE_DISPLAY_NAMES[m], 0.0, float(VIB_RMS_MAX[m]), 0.14, 0.01)
            vib_inputs[m] = val
            st.markdown(zone_badge_html(impute_vib_features(m, val)['zone']), unsafe_allow_html=True)
            
    if st.button("Generate Schedule", type="primary", use_container_width=True):
        iso = {m: impute_vib_features(m, vib_inputs[m])['zone'] for m in MACHINES}
        try:
            res = run_milp(N_shafts, X_days, iso, vib_inputs)
            st.session_state.update({
                'schedule': res[0], 'maint': res[1], 'traj': res[2], 
                'cost_optimized': res[3], 'cost_baseline': compute_scenario_a_cost(N_shafts, iso), 
                'N_shafts': N_shafts, 'X_days': X_days
            })
        except Exception as e: 
            st.error(f"Solver Error: {str(e)}")

    if st.session_state.get('schedule'):
        st.markdown("---")
        st.subheader("Comparative Savings Analysis")
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Normal Schedule (Baseline)", format_inr(st.session_state['cost_baseline']))
        c2.metric("IEIS Suggested Schedule", format_inr(st.session_state['cost_optimized']))
        
        savings = st.session_state['cost_baseline'] - st.session_state['cost_optimized']
        
        # Prevent division by zero if cost_baseline is somehow 0
        savings_pct = 0
        if st.session_state['cost_baseline'] > 0:
            savings_pct = (savings / st.session_state['cost_baseline']) * 100
            
        c3.metric("Projected Savings", format_inr(savings), delta=f"{savings_pct:.1f}%")

        day = st.selectbox("View Daily Schedule", range(1, st.session_state['X_days'] + 1))
        grid = [{"Machine": MACHINE_DISPLAY_NAMES[m], **{f"{h:02d}:00": CELL_LABELS.get(st.session_state['schedule'][day][m][h], "—") for h in range(24)}} for m in MACHINES]
        st.dataframe(pd.DataFrame(grid), use_container_width=True, hide_index=True)