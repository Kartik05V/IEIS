"""
tab1_overview.py — High-level factory overview and critical alerts.
"""
import pandas as pd
import streamlit as st
import datetime
from utils.constants import MACHINES, PIPELINE_POSITION

def render():
    st.header("Factory Production Overview")

    s_state = st.session_state

    # ── Guard: require schedule generation first ──────────────────────────────
    if s_state.schedule is None:
        st.info("👈 Please configure and generate a schedule in the **Schedule Configuration** tab first.")
        return  # FIX: Used return instead of st.stop() to prevent breaking the app

    # ── Display Current Run Context ───────────────────────────────────────────
    st.markdown(f"**Target Quota:** {s_state.N_shafts} shafts | **Shift Type:** {s_state.shift_key}")
    
    # ── Critical Pipeline Alerts ──────────────────────────────────────────────
    plan = s_state.maintenance_plan
    if plan:
        st.subheader("🚨 Pipeline Status: Critical Maintenance Alert")
        for m, details in plan.items():
            if details['zone'] in ('C_Alarm', 'D_Danger', 'DROPOUT'):
                msg = (
                    f"**{m.replace('_', ' ')}** ({details['zone']}) — "
                    f"Planned maintenance window **Day {details['maint_start']} to Day {details['maint_end']}**.\n\n"
                )
                if PIPELINE_POSITION[m] <= 3:
                    msg += "⚠️ **Upstream Bottleneck:** All downstream stages will be STARVED during this window."
                else:
                    msg += "✅ **Downstream Service:** Upstream stages will build a buffer queue during this window."
                st.error(msg)
    else:
        st.success("✅ Pipeline Healthy: No critical maintenance windows required for this production run.")

    st.markdown("---")

    # ── Current Machine Status Cards (Simulating Day 1, Hour 08:00) ───────────
    st.subheader("Current Machine Status (Simulated Hour: 08:00, Day 1)")
    
    sim_hour = 8 # Simulating an active morning shift hour
    day1_schedule = s_state.schedule[1]
    
    cols = st.columns(5)
    
    for i, m in enumerate(MACHINES):
        action = day1_schedule[m][sim_hour]
        zone = s_state.iso_zones[m]
        
        # Color logic based on action and zone
        if action == 'RUN':
            border_color = "#2ecc71" # Green
            icon = "🟢"
        elif action == 'MAINTENANCE':
            border_color = "#3498db" # Blue
            icon = "🔧"
        elif action == 'STARVED':
            border_color = "#7f8c8d" # Grey
            icon = "⏳"
        elif zone in ('C_Alarm', 'D_Danger', 'DROPOUT'):
             border_color = "#e67e22" # Orange/Red
             icon = "⚠️"
        else:
            border_color = "#f1c40f" # Yellow
            icon = "⏸️"
            
        with cols[i]:
            st.markdown(
                f"""
                <div style="border: 2px solid {border_color}; border-radius: 8px; padding: 15px; text-align: center; height: 160px; background-color: #f8f9fa; color: #333;">
                    <h4 style="margin-bottom: 5px; color: #333;">{m.replace('_', ' ')}</h4>
                    <div style="font-size: 24px; margin-bottom: 5px;">{icon}</div>
                    <div style="font-weight: bold; font-size: 18px; color: {border_color};">{action}</div>
                    <div style="font-size: 14px; margin-top: 5px; color: #666;">Zone: {zone}</div>
                </div>
                """,
                unsafe_allow_html=True
            )