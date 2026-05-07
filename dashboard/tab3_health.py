# =============================================================================
# dashboard/tab3_health.py
# Post-Production Health Audit
# =============================================================================

import streamlit as st
import pandas as pd
from utils.constants import MACHINES, MACHINE_DISPLAY_NAMES, ML_ENGINE_NAME
from utils.helpers import impute_vib_features, zone_badge_html

def render_tab3():
    st.header("Post-Production Health Audit")
    
    if not st.session_state.get('traj'):
        st.info("👈 Please run the Optimization Engine first to generate the health audit.")
        return

    st.subheader(f"Predicted Health After Completion ({ML_ENGINE_NAME})")
    st.markdown("These vibration levels represent the predicted mechanical state of each asset at the end of the batch, accounting for degradation and scheduled maintenance.")
    
    cols = st.columns(len(MACHINES))
    for i, m in enumerate(MACHINES):
        final_rms = st.session_state['traj'][m]['history'][-1]
        zone = impute_vib_features(m, final_rms)['zone']
        with cols[i]:
            st.markdown(f"**{MACHINE_DISPLAY_NAMES[m]}**")
            st.markdown(f"### {final_rms:.3f} mm/s")
            st.markdown(zone_badge_html(zone), unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("Scheduled Maintenance Log")
    maint = st.session_state.get('maint', {})
    
    if maint:
        log = []
        for m, info in maint.items():
            log.append({
                "Machine": MACHINE_DISPLAY_NAMES[m], 
                "Day Scheduled": info['day'], 
                "Peak Hours Used": f"{info['hours'][0]:02d}:00 - {info['hours'][-1]+1:02d}:00", 
                "Initial Risk Zone": info['zone_before']
            })
        st.table(pd.DataFrame(log))
        st.success("💡 Maintenance was successfully scheduled within Peak Tariff hours to avoid disrupting cheap production time.")
    else: 
        st.write("✅ No maintenance events were required for this batch.")