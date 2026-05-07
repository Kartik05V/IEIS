# =============================================================================
# dashboard/tab2_schedule.py
# Optimization Engine: Bridging Throughput with Financial ROI
# =============================================================================

import streamlit as st
import pandas as pd
import math
from utils.constants import (
    MACHINES, MACHINE_DISPLAY_NAMES, VIB_RMS_MAX, MAX_SHAFTS_PER_DAY, 
    CELL_LABELS, SHAFTS_PER_HOUR, ML_ENGINE_NAME
)
from utils.helpers import (
    impute_vib_features, compute_scenario_a_cost, format_inr, zone_badge_html
)
from utils.scheduler import run_milp

def render_tab2():
    st.header("Optimization Engine")
    st.markdown("Set your production targets and current machine conditions to generate a cost-optimal schedule.")
    
    # ── 1. Production Parameters ───────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1: 
        X_days = st.number_input("Production Deadline (Days)", 1, 10, 5)
        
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
        
    # ── 2. Real-Time Health Sliders (XGBoost Simulation) ───────────────────
    st.subheader(f"Machine Health Input ({ML_ENGINE_NAME})")
    st.info("Input current vibration levels to assess quality risk and maintenance needs.")
    
    cols = st.columns(5)
    vib_inputs = {}
    for i, m in enumerate(MACHINES):
        with cols[i]:
            max_val = float(VIB_RMS_MAX[m])
            # Pull default from session state (initialized in app.py)
            default_val = st.session_state.get('vib_rms_inputs', {}).get(m, 0.14)
            
            val = st.number_input(
                MACHINE_DISPLAY_NAMES[m], 
                0.0, 
                max_val, 
                float(default_val), 
                0.01,
                help=f"Max safe vibration for this asset: {max_val} mm/s",
                key=f"slider_{m}"
            )
            vib_inputs[m] = val
            # Update global state so Tab 1 stays perfectly synced
            st.session_state['vib_rms_inputs'][m] = val
            
            zone = impute_vib_features(m, val)['zone']
            st.markdown(zone_badge_html(zone), unsafe_allow_html=True)
            
    # ── 3. Execution & Comparison ──────────────────────────────────────────
    if st.button("Generate Schedule", type="primary", use_container_width=True):
        iso = {m: impute_vib_features(m, vib_inputs[m])['zone'] for m in MACHINES}
        
        try:
            with st.spinner("Calculating cost-optimal completion..."):
                res = run_milp(N_shafts, X_days, iso, vib_inputs)
                cost_baseline = compute_scenario_a_cost(N_shafts, iso)
                
                st.session_state.update({
                    'schedule': res[0], 
                    'maint': res[1], 
                    'traj': res[2], 
                    'cost_optimized': res[3], 
                    'cost_baseline': cost_baseline, 
                    'N_shafts': N_shafts, 
                    'X_days': X_days, 
                    'iso_zones': iso,
                    # Save the savings metric for Tab 4 to use!
                    'latest_savings': cost_baseline - res[3]
                })
                st.success("Optimization Successful! Scroll down for savings analysis.")
        except Exception as e: 
            st.error(f"Solver Error: {e}")

    # ── 4. Results & Savings Analysis ──────────────────────────────────────
    if st.session_state.get('schedule'):
        st.markdown("---")
        st.subheader("Comparative Savings Analysis")
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Normal Schedule (Baseline)", format_inr(st.session_state['cost_baseline']))
        c2.metric("IEIS Suggested Schedule", format_inr(st.session_state['cost_optimized']))
        
        savings = st.session_state.get('latest_savings', 0)
        savings_pct = 0
        if st.session_state['cost_baseline'] > 0:
            savings_pct = (savings / st.session_state['cost_baseline']) * 100
            
        c3.metric("Projected Savings", format_inr(savings), delta=f"{savings_pct:.1f}%")

        # ── 5. Operational Schedule Grid ───────────────────────────────────
        st.subheader("Recommended Shift-by-Shift Schedule")
        day = st.selectbox("Select Day to View", range(1, st.session_state['X_days'] + 1))
        
        grid_data = []
        for m in MACHINES:
            row = {"Machine": MACHINE_DISPLAY_NAMES[m]}
            for h in range(24):
                state = st.session_state['schedule'][day][m][h]
                row[f"{h:02d}:00"] = CELL_LABELS.get(state, "—")
            grid_data.append(row)
            
        st.dataframe(pd.DataFrame(grid_data), use_container_width=True, hide_index=True)