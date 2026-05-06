"""
app.py — The main entry point for the Streamlit dashboard.
Sets up session state, loads data/models, and orchestrates the tabs.
"""

import streamlit as st
import joblib
import pandas as pd
import os
from utils.constants import MACHINES, TARIFF_BY_HOUR

# ── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(layout="wide", page_title="Drive-Shaft Production Scheduler")

# ── Resource Loading ──────────────────────────────────────────────────────────
@st.cache_resource
def load_models():
    """Load the trained XGBoost models and their custom 0.30 thresholds."""
    result = {}
    for m in MACHINES:
        model_path = f'models/health_model_{m}.pkl'
        if os.path.exists(model_path):
            result[m] = joblib.load(model_path) # Dictionary with 'model' and 'threshold'
        else:
            st.error(f"Model file missing: {model_path}")
            st.stop()
    return result

@st.cache_data
def load_dataset():
    """Load the raw dataset for baseline comparisons and visualizations."""
    df = pd.read_csv('data/IEIS_Master_Dataset_Final_v2.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Extract all necessary time features for the analytics tab (Tab 4)
    df['hour'] = df['timestamp'].dt.hour
    df['month'] = df['timestamp'].dt.month
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    
    return df

models = load_models()
df = load_dataset()

# ── Tariff Validation Guard ───────────────────────────────────────────────────
for hour, expected in TARIFF_BY_HOUR.items():
    actual = df[df['hour'] == hour]['Tariff_INR_per_kWh'].iloc[0]
    assert actual == expected, f"Tariff mismatch at hour {hour}. Expected {expected}, got {actual}."

# ── Session State Initialization ──────────────────────────────────────────────
if 'schedule' not in st.session_state:
    st.session_state.update({
        'schedule':          None,
        'health_labels':     None,
        'iso_zones':         None,
        'vib_rms_inputs':    None,
        'cost_optimized':    None,
        'cost_baseline':     None,
        'cost_savings':      None,
        'N_shafts':          None,
        'X_days':            None,
        'shift_key':         None,
        'shafts_completed':  None,
        'extra_days':        None,
        'maintenance_plan':  None,
        'current_day':       1,
    })

# ── Import Tabs ───────────────────────────────────────────────────────────────
from dashboard.tab1_overview import render as render_tab1
from dashboard.tab2_schedule import render as render_tab2
from dashboard.tab3_health import render as render_tab3
from dashboard.tab4_analytics import render as render_tab4

# ── UI Tabs ───────────────────────────────────────────────────────────────────
st.title("⚙️ Drive-Shaft Production Scheduler & Optimizer")

tab1, tab2, tab3, tab4 = st.tabs([
    "Production Overview", 
    "Schedule Configuration", 
    "Machine Health", 
    "Cost Analytics"
])

# Execute each tab's render function, passing the necessary data
with tab1:
    render_tab1()

with tab2:
    render_tab2(models, df)

with tab3:
    render_tab3()

with tab4:
    render_tab4(df)