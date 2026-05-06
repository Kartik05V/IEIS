"""
tab2_schedule.py — Input collection, ML prediction execution, and schedule generation.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from utils.constants import (
    SHIFT_WINDOWS, MAX_SHAFTS_PER_DAY, MACHINES,
    VIB_RMS_INPUT_MIN, VIB_RMS_INPUT_MAX, CYCLE_TIME_PER_SHAFT_MINUTES
)
from utils.helpers import impute_vib_features, generate_schedule, calculate_energy_cost

def render(models, df):
    st.header("Schedule Configuration")

    # ── 1. Shift Type ─────────────────────────────────────────────────────────
    shift_key = st.selectbox(
        "Factory Shift Configuration",
        list(SHIFT_WINDOWS.keys()),
        index=0
    )

    # ── 2. Days Available ─────────────────────────────────────────────────────
    X_days = st.number_input("Days Available for Production", min_value=1, max_value=10, value=5, step=1)

    # ── 3. Quantity limits ────────────────────────────────────────────────────
    max_shafts = MAX_SHAFTS_PER_DAY[shift_key] * X_days

    # ── 4. Quantity Input ─────────────────────────────────────────────────────
    N_shafts = st.number_input(
        "Number of Drive-Shafts to Produce",
        min_value=1,
        max_value=max_shafts,
        value=min(10, max_shafts),
        step=1
    )

    st.success(f"Capacity: {MAX_SHAFTS_PER_DAY[shift_key]} shafts/day × {X_days} days = **{max_shafts} shafts maximum**.")

    # ── 5. Vib_RMS Inputs ─────────────────────────────────────────────────────
    st.subheader("Current Vib_RMS Readings (from sensor panel)")
    vib_rms_inputs = {}
    iso_zones = {}
    
    badge = {
        'A_Nominal': '🟢', 'B_Acceptable': '🟡',
        'C_Alarm': '🟠', 'D_Danger': '🔴', 'DROPOUT': '🔴'
    }

    cols = st.columns(len(MACHINES))
    for i, m in enumerate(MACHINES):
        with cols[i]:
            rms = st.number_input(
                f"{m.replace('_', ' ')} (mm/s)",
                min_value=VIB_RMS_INPUT_MIN,
                max_value=VIB_RMS_INPUT_MAX[m],
                value=0.09,
                step=0.0001,
                format="%.4f"
            )
            vib_rms_inputs[m] = rms
            _, _, zone = impute_vib_features(m, rms)
            iso_zones[m] = zone
            st.markdown(f"**Zone:** {badge[zone]} {zone.replace('_', ' ')}")

    st.markdown("---")

    # ── 6. Generate Schedule Execution ────────────────────────────────────────
    if st.button("Generate Schedule", type="primary", use_container_width=True):
        
        health_labels = {}
        # Calculate cumulative hours for the production run
        cum_hours = (N_shafts * CYCLE_TIME_PER_SHAFT_MINUTES) / 60.0

        for m in MACHINES:
            rms = vib_rms_inputs[m]
            kurtosis, crestfactor, zone = impute_vib_features(m, rms)
            
            # Run ML model to predict future degradation
            X_pred = pd.DataFrame(
                [[rms, kurtosis, crestfactor, cum_hours]],
                columns=['Vib_RMS', 'Vib_Kurtosis', 'Vib_CrestFactor', 'cum_hours']
            )

            saved = models[m]
            model_obj = saved['model']
            threshold = saved['threshold']

            proba = model_obj.predict_proba(X_pred)[0][1]
            health_labels[m] = 1 if proba >= threshold else 0

        # Execute Scheduler
        schedule, shafts_completed, extra_days, maintenance_plan = generate_schedule(
            N_shafts, X_days, iso_zones, shift_key
        )

        # Calculate Costs
        opt_cost, base_cost, savings = calculate_energy_cost(schedule, iso_zones, shift_key)

        # Update Session State
        st.session_state.update({
            'schedule': schedule,
            'health_labels': health_labels,
            'iso_zones': iso_zones,
            'vib_rms_inputs': vib_rms_inputs,
            'cost_optimized': opt_cost,
            'cost_baseline': base_cost,
            'cost_savings': savings,
            'N_shafts': N_shafts,
            'X_days': X_days,
            'shift_key': shift_key,
            'shafts_completed': shafts_completed,
            'extra_days': extra_days,
            'maintenance_plan': maintenance_plan,
            'current_day': 1 # Used for day navigation in grid
        })

    # ── 7. Render Outputs ─────────────────────────────────────────────────────
    if st.session_state.schedule is not None:
        render_outputs()

def render_outputs():
    s_state = st.session_state
    
    st.markdown("---")
    st.subheader("📊 Production Schedule Results")

    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Target Output", f"{s_state.N_shafts} shafts")
    col2.metric("Scheduled Output", f"{s_state.shafts_completed} shafts")
    col3.metric("Optimized Energy Cost", f"₹{s_state.cost_optimized:,.0f}")
    col4.metric("Energy Savings", f"₹{s_state.cost_savings:,.0f}", f"{(s_state.cost_savings/max(1, s_state.cost_baseline))*100:.1f}%")

    if s_state.extra_days > 0:
        st.error(f"⚠️ Production will fall short due to scheduled maintenance. **{s_state.extra_days} extra day(s)** needed to complete order.")

    # Day Navigation
    st.markdown("### Daily Schedule Grid")
    day_cols = st.columns([1, 4, 1])
    
    with day_cols[0]:
        if st.button("⬅️ Previous Day", disabled=s_state.current_day == 1, use_container_width=True):
            st.session_state.current_day -= 1
            st.rerun()
            
    with day_cols[1]:
        st.markdown(f"<h4 style='text-align: center;'>Viewing: Day {s_state.current_day} of {s_state.X_days}</h4>", unsafe_allow_html=True)
        
    with day_cols[2]:
        if st.button("Next Day ➡️", disabled=s_state.current_day == s_state.X_days, use_container_width=True):
            st.session_state.current_day += 1
            st.rerun()

    # Heatmap Grid Render
    render_schedule_heatmap(s_state.schedule[s_state.current_day])
    
    # Gantt Chart Render
    render_gantt_chart(s_state.schedule[s_state.current_day])

def render_schedule_heatmap(day_schedule):
    """Renders the 24-hour grid for a specific day."""
    val_to_num = {
        'RUN': 1, 'DEFER_COST': 2, 'DEFER_HEALTH': 3, 
        'MAINTENANCE': 4, 'STARVED': 5, 'OUTSIDE_SHIFT': 6
    }
    
    colorscale = [
        [0.0, '#2ecc71'], [0.16, '#2ecc71'], # Green (RUN)
        [0.16, '#f1c40f'], [0.33, '#f1c40f'], # Yellow (DEFER_COST)
        [0.33, '#e67e22'], [0.50, '#e67e22'], # Orange (DEFER_HEALTH)
        [0.50, '#3498db'], [0.66, '#3498db'], # Blue (MAINTENANCE)
        [0.66, '#7f8c8d'], [0.83, '#7f8c8d'], # Dark Grey (STARVED)
        [0.83, '#ecf0f1'], [1.00, '#ecf0f1']  # Light Grey (OUTSIDE_SHIFT)
    ]
    
    z_data = []
    text_data = []
    y_labels = [m.replace('_', ' ') for m in MACHINES]
    
    for m in MACHINES:
        z_row = []
        text_row = []
        for h in range(24):
            val = day_schedule[m][h]
            z_row.append(val_to_num.get(val, 6))
            
            if val == 'DEFER_COST': txt = 'DEFER-C'
            elif val == 'DEFER_HEALTH': txt = 'DEFER-H'
            elif val == 'OUTSIDE_SHIFT': txt = 'OFF'
            elif val == 'MAINTENANCE': txt = 'MAINT'
            else: txt = val
            text_row.append(txt)
            
        z_data.append(z_row)
        text_data.append(text_row)

    fig = go.Figure(data=go.Heatmap(
        z=z_data,
        x=[f"{h:02d}:00" for h in range(24)],
        y=y_labels,
        text=text_data,
        texttemplate="%{text}",
        colorscale=colorscale,
        zmin=1, zmax=6,
        showscale=False,
        xgap=2, ygap=2
    ))
    
    fig.update_layout(
        height=300, 
        margin=dict(l=0, r=0, t=30, b=0),
        xaxis=dict(tickangle=-45)
    )
    st.plotly_chart(fig, use_container_width=True)

def render_gantt_chart(day_schedule):
    """Renders the timeline showing ONLY the RUN slots."""
    st.markdown("### Actionable Production Plan (RUN slots only)")
    
    task_data = []
    for m in MACHINES:
        run_blocks = []
        current_start = None
        
        for h in range(24):
            if day_schedule[m][h] == 'RUN':
                if current_start is None:
                    current_start = h
            else:
                if current_start is not None:
                    run_blocks.append((current_start, h))
                    current_start = None
        if current_start is not None:
             run_blocks.append((current_start, 24))
             
        for start_h, end_h in run_blocks:
            task_data.append(dict(
                Machine=m.replace('_', ' '),
                Start=f"2023-01-01 {start_h:02d}:00",
                Finish=f"2023-01-01 {end_h:02d}:00" if end_h < 24 else "2023-01-01 23:59"
            ))
            
    if not task_data:
        st.info("No production (RUN slots) assigned for this day.")
        return
        
    df_gantt = pd.DataFrame(task_data)
    fig = px.timeline(df_gantt, x_start="Start", x_end="Finish", y="Machine", color_discrete_sequence=['#2ecc71'])
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=250, xaxis_title="Hour of Day", yaxis_title="")
    st.plotly_chart(fig, use_container_width=True)