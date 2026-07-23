# =============================================================================
# utils/helpers.py
# ML Integration & Dynamic Probability Generation
# =============================================================================

import math
import os
import pandas as pd
import joblib
import streamlit as st

from utils.constants import (
    RMS_ZONE_BOUNDARIES, DRIFT_RATE_PER_HOUR, MAINT_RECOVERY_RMS, 
    AVERAGE_POWER_KW, SHAFTS_PER_HOUR, AVG_SHIFT_TARIFF, 
    DEFECT_PROBABILITY, REWORK_COST_INR, MACHINES
)
from utils.dsp import synthesize_waveform, extract_rolling_features

@st.cache_resource
def load_ml_models():
    """Loads XGBoost classifiers from the models/ directory."""
    models = {}
    model_dir = "models"
    for m in MACHINES:
        path = os.path.join(model_dir, f"health_model_{m}.pkl")
        if os.path.exists(path):
            try:
                models[m] = joblib.load(path)
            except Exception as e:
                print(f"Error loading model for {m}: {e}")
                models[m] = None
        else:
            models[m] = None
    return models

ML_MODELS = load_ml_models()

def impute_vib_features(machine, vib_rms):
    """Categorizes Vib_RMS into ISO 10816-3 zones."""
    for zone, (low, high) in RMS_ZONE_BOUNDARIES[machine].items():
        if low <= vib_rms < high:
            return {'zone': zone}
    return {'zone': 'D'}

def get_hourly_failure_probability(machine, severity_gamma, cumulative_hours):
    """
    Returns the exact probability of failure for a specific hour 
    by processing a synthesized DSP waveform through XGBoost.
    """
    model_data = ML_MODELS.get(machine)
    if not model_data or not model_data.get('model'):
        return 0.0
        
    # Generate true waveform and extract features via DSP
    signal = synthesize_waveform(severity_gamma)
    features_dict = extract_rolling_features(signal)
    
    features = pd.DataFrame({
        'Vib_RMS': [features_dict['Vib_RMS']],
        'Vib_Kurtosis': [features_dict['Vib_Kurtosis']],
        'Vib_CrestFactor': [features_dict['Vib_CrestFactor']],
        'cum_hours': [cumulative_hours]
    })
    
    # Predict Probability
    prob = model_data['model'].predict_proba(features)[:, 1][0]
    return prob

def simulate_trajectory(machine, start_rms, daily_hours_list, maintenance_day=None):
    """Generates the final health data for Tab 3 (Audit)."""
    history = [start_rms]
    current_rms = start_rms
    for day_idx, hours in enumerate(daily_hours_list):
        day_num = day_idx + 1
        if maintenance_day == day_num:
            zone = impute_vib_features(machine, current_rms)['zone']
            current_rms = MAINT_RECOVERY_RMS[machine].get(zone, current_rms)
        for _ in range(int(hours)):
            zone = impute_vib_features(machine, current_rms)['zone']
            current_rms += DRIFT_RATE_PER_HOUR[machine][zone]
        history.append(current_rms)
    return {'history': history}

def compute_scenario_a_cost(N_shafts, iso_zones):
    """Calculates Baseline unoptimized cost."""
    total_hours_required = math.ceil(N_shafts / SHAFTS_PER_HOUR)
    total_cost = 0
    for m, zone in iso_zones.items():
        energy = AVERAGE_POWER_KW[m][zone] * AVG_SHIFT_TARIFF * total_hours_required
        risk = DEFECT_PROBABILITY[m][zone] * REWORK_COST_INR * SHAFTS_PER_HOUR * total_hours_required
        total_cost += (energy + risk)
    return round(total_cost, 2)

def format_inr(val):
    return f"₹{val:,.2f}"

def zone_badge_html(zone):
    colors = {'A': '#2ecc71', 'B': '#f1c40f', 'C': '#e67e22', 'D': '#e74c3c'}
    return f'''
        <span style="background-color:{colors.get(zone,"#95a5a6")}; 
        padding:2px 8px; border-radius:4px; color:white; font-weight:bold;">
        Zone {zone}
        </span>
    '''