"""
tab4_analytics.py — Historical dataset analysis for energy cost justification.
"""
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from utils.constants import MACHINES, AVERAGE_POWER_KW, TARIFF_BY_HOUR

def render(df):
    st.header("Historical Energy & Cost Analytics")
    st.markdown("Analysis of the 2023 dataset justifying dynamic scheduling.")

    # ── 1. Monthly Cost Analysis ──────────────────────────────────────────────
    st.subheader("Monthly Energy Spend")
    
    # Calculate approximate cost per row (assume 15 min interval = 0.25 hours)
    df['Energy_Cost_INR'] = df['Total_Facility_kW'] * 0.25 * df['Tariff_INR_per_kWh']
    monthly_cost = df.groupby('month')['Energy_Cost_INR'].sum().reset_index()
    
    # Map month numbers to names for readability
    month_names = {1:'Jan', 2:'Feb', 3:'Mar', 4:'Apr', 5:'May', 6:'Jun', 
                   7:'Jul', 8:'Aug', 9:'Sep', 10:'Oct', 11:'Nov', 12:'Dec'}
    monthly_cost['Month_Name'] = monthly_cost['month'].map(month_names)

    fig_bar = px.bar(
        monthly_cost, 
        x='Month_Name', 
        y='Energy_Cost_INR',
        title="Total Facility Energy Cost by Month (2023)",
        labels={'Energy_Cost_INR': 'Cost (₹)', 'Month_Name': 'Month'},
        color_discrete_sequence=['#3498db']
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    # ── 2. Hour vs Day-of-Week Heatmap ────────────────────────────────────────
    st.subheader("Consumption Heatmap: Identifying Peak Windows")
    
    heatmap_data = df.pivot_table(
        values='Total_Facility_kW', 
        index='hour', 
        columns='day_of_week', 
        aggfunc='mean'
    )
    
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
    fig_heat = go.Figure(data=go.Heatmap(
        z=heatmap_data.values,
        x=days,
        y=[f"{h:02d}:00" for h in range(24)],
        colorscale='Viridis',
        colorbar=dict(title="Avg kW")
    ))
    
    fig_heat.update_layout(
        title="Average Facility Power Draw (Hour vs Day of Week)",
        yaxis_nticks=24,
        yaxis_title="Hour of Day",
        height=500
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    # ── 3. Per-Machine Cost Distribution ──────────────────────────────────────
    st.subheader("Energy Footprint by Machine (Nominal Load)")
    
    # Simple pie chart showing relative power consumption of machines when healthy
    machine_power = []
    for m in MACHINES:
        machine_power.append({'Machine': m.replace('_', ' '), 'Nominal_kW': AVERAGE_POWER_KW[m]['A']})
        
    df_power = pd.DataFrame(machine_power)
    
    fig_pie = px.pie(
        df_power, 
        values='Nominal_kW', 
        names='Machine',
        title="Share of Total Load (Zone A - Nominal)",
        hole=0.4
    )
    st.plotly_chart(fig_pie, use_container_width=True)