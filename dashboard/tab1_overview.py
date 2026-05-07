# =============================================================================
# dashboard/tab1_overview.py
# Tactical Floor Status & Real-Time Quality Risk
# =============================================================================

import streamlit as st
import pandas as pd
from utils.constants import MACHINES, MACHINE_DISPLAY_NAMES, DEFECT_PROBABILITY, MACHINE_QUALITY_RISKS
from utils.helpers import impute_vib_features, zone_badge_html

def render_tab1():
    st.header("Tactical Floor Status")
    st.markdown("Real-time condition monitoring and immediate quality risks.")

    # 1. Live Asset Grid
    st.subheader("Asset Health Overview")
    cols = st.columns(len(MACHINES))
    
    for idx, m in enumerate(MACHINES):
        # We pull the current vibration from Tab 2 inputs (or defaults)
        current_val = st.session_state.get('vib_rms_inputs', {}).get(m, 0.14)
        zone = impute_vib_features(m, current_val)['zone']
        risk_pct = DEFECT_PROBABILITY[m][zone] * 100
        
        with cols[idx]:
            st.metric(MACHINE_DISPLAY_NAMES[m], f"{current_val:.2f} mm/s")
            st.markdown(zone_badge_html(zone), unsafe_allow_html=True)
            st.write(f"**Defect Risk:** {risk_pct:.1f}%")

    st.markdown("---")

    # 2. Quality Implications
    st.subheader("Manufacturing Quality Exposure")
    risk_data = []
    for m in MACHINES:
        current_val = st.session_state.get('vib_rms_inputs', {}).get(m, 0.14)
        zone = impute_vib_features(m, current_val)['zone']
        risk_data.append({
            "Machine": MACHINE_DISPLAY_NAMES[m],
            "Health Zone": zone,
            "Specific Quality Risk": MACHINE_QUALITY_RISKS[m],
            "Rework Risk": "High" if zone in ['C', 'D'] else "Low"
        })
    
    st.table(pd.DataFrame(risk_data))
    
    st.warning("⚠️ **Alert:** Machines in Zone C are currently degrading tolerances on critical bearing seats.")