# =============================================================================
# dashboard/tab3_health.py
# =============================================================================

import streamlit as st
import pandas as pd
from utils.constants import MACHINES, MACHINE_DISPLAY_NAMES, BOTTLENECK_MINUTES
from utils.helpers import impute_vib_features, zone_badge_html

def render_tab3():
    st.header("Post-Production Health Audit")
    if not st.session_state.get('traj'):
        st.info("👈 Run the Optimization Engine first.")
        return

    st.subheader("Predicted Health After Completion")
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
        log = [{"Machine": MACHINE_DISPLAY_NAMES[m], "Day": info['day'], "Hours": f"{info['hours'][0]:02d}:00 - {info['hours'][-1]+1:02d}:00", "Initial Zone": info['zone_before']} for m, info in maint.items()]
        st.table(pd.DataFrame(log))
    else: st.write("No maintenance events required for this batch.")