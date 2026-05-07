# =============================================================================
# dashboard/tab1_overview.py
# Tactical Floor Status & Real-Time Quality Risk
# =============================================================================

import streamlit as st
from utils.constants import MACHINES, MACHINE_DISPLAY_NAMES, DEFECT_PROBABILITY
from utils.helpers import impute_vib_features, zone_badge_html

def render_tab1():
    st.header("Tactical Floor Status")
    st.markdown("Real-time condition monitoring and immediate quality risks.")

    # ── Live Asset Grid ──────────────────────────────────────────────────────
    st.subheader("Asset Health Overview")
    cols = st.columns(len(MACHINES))
    
    for idx, m in enumerate(MACHINES):
        # Pulls from the global state initialized in app.py (or updated in Tab 2)
        current_val = st.session_state['vib_rms_inputs'][m]
        zone = impute_vib_features(m, current_val)['zone']
        risk_pct = DEFECT_PROBABILITY[m][zone] * 100
        
        with cols[idx]:
            st.metric(MACHINE_DISPLAY_NAMES[m], f"{current_val:.2f} mm/s")
            st.markdown(zone_badge_html(zone), unsafe_allow_html=True)
            st.write(f"**Defect Risk:** {risk_pct:.1f}%")

    st.markdown("---")
    
    # Check for machines in warning/danger states to display an alert
    alert_machines = []
    for m in MACHINES:
        val = st.session_state['vib_rms_inputs'][m]
        z = impute_vib_features(m, val)['zone']
        if z in ['C', 'D']:
            alert_machines.append(MACHINE_DISPLAY_NAMES[m])
            
    if alert_machines:
        st.warning(f"⚠️ **Alert:** High vibration detected on {', '.join(alert_machines)}. Rework risk is elevated.")
    else:
        st.success("✅ All assets are currently operating within acceptable vibration limits.")