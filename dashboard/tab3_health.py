"""
tab3_health.py — Machine health monitoring and ML-driven early warnings.
"""

import streamlit as st
import pandas as pd
from utils.constants import MACHINES, MACHINE_QUALITY_RISKS

def render():
    st.header("Machine Health & Maintenance Directives")

    s_state = st.session_state

    # ── Guard: require schedule generation first ──────────────────────────────
    if s_state.schedule is None:
        st.info("👈 Please configure and generate a schedule in the **Schedule Configuration** tab first.")
        return  # FIX: Used return instead of st.stop() to prevent breaking the app

    iso_zones        = s_state.iso_zones
    vib_rms_inputs   = s_state.vib_rms_inputs
    health_labels    = s_state.health_labels
    maintenance_plan = s_state.maintenance_plan
    X_days           = s_state.X_days

    # ── 1. Current Machine Health Table ───────────────────────────────────────
    st.subheader("Current Asset Status")
    
    table_data = []
    
    for m in MACHINES:
        zone = iso_zones[m]
        rms = vib_rms_inputs[m]
        
        # Determine Status and Action based on zone
        if zone in ('A_Nominal', 'B_Acceptable'):
            status = "✅ Healthy"
            action = "No action required" if zone == 'A_Nominal' else "Monitor at next scheduled service"
        
        elif zone == 'C_Alarm':
            if m in maintenance_plan:
                safe_units = maintenance_plan[m]['safe_units']
                m_start = maintenance_plan[m]['maint_start']
                status = f"🔧 Preventive Maintenance (Day {m_start})"
                action = f"Service after Phase 1 ({safe_units} shafts max)"
            else:
                status = "⚠️ Degraded"
                action = f"Monitor — {MACHINE_QUALITY_RISKS[m]}"
            
        elif zone == 'D_Danger':
            if m in maintenance_plan:
                safe_units = maintenance_plan[m]['safe_units']
                m_start = maintenance_plan[m]['maint_start']
                m_end = maintenance_plan[m]['maint_end']
                status = f"🔧 Corrective Maintenance (Day {m_start}–{m_end})"
                action = f"Send for service after {safe_units} shafts (Phase 1)"
            else:
                status = "🔴 Critical"
                action = "Schedule immediate service"
                
        elif zone == 'DROPOUT':
            status = "🚫 Machine Offline"
            action = "Remove from service immediately for overhaul"

        # Badge prefix for zone column
        badge = {
            'A_Nominal':'🟢 ', 'B_Acceptable':'🟡 ',
            'C_Alarm':'🟠 ', 'D_Danger':'🔴 ', 'DROPOUT':'🔴 '
        }

        table_data.append({
            "Machine": m.replace('_', ' '),
            "Vib_RMS (mm/s)": f"{rms:.4f}",
            "Current Zone": f"{badge[zone]}{zone.replace('_', ' ')}",
            "Status": status,
            "Required Action": action
        })

    # Render as an interactive dataframe
    st.dataframe(
        pd.DataFrame(table_data), 
        use_container_width=True,
        hide_index=True
    )

    st.markdown("---")

    # ── 2. ML Health Deterioration Alerts ─────────────────────────────────────
    st.subheader("🤖 Predictive Health Alerts (XGBoost)")
    
    alerts_triggered = False
    
    # We only show ML alerts for machines that CURRENTLY look healthy (Zone A or B)
    # but the model predicts will degrade during the requested production run.
    for m in MACHINES:
        zone = iso_zones[m]
        if zone in ('A_Nominal', 'B_Acceptable') and health_labels.get(m) == 1:
            alerts_triggered = True
            st.warning(
                f"**⚠️ {m.replace('_',' ')} — Health deterioration predicted during this {X_days}-day run.**\n\n"
                f"**Current state:** {zone} at {vib_rms_inputs[m]:.4f} mm/s\n\n"
                f"**Risk:** {MACHINE_QUALITY_RISKS[m]}\n\n"
                f"**Recommendation:** Physically inspect this machine before committing to the full production quota. The current vibration signature matches historical pre-failure patterns."
            )

    if not alerts_triggered:
        st.success("✅ ML Model confirms all Zone A & B machines are stable and expected to survive the current production run without crossing into Alarm/Danger states.")