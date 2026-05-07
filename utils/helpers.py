# =============================================================================
# utils/helpers.py
# Financial Baseline Simulator & Path A Digital Twin (XGBoost Sim)
# =============================================================================

import math
from utils.constants import (
    RMS_ZONE_BOUNDARIES, DRIFT_RATE_PER_HOUR, MAINT_RECOVERY_RMS, 
    AVERAGE_POWER_KW, SHAFTS_PER_HOUR, AVG_SHIFT_TARIFF, 
    DEFECT_PROBABILITY, REWORK_COST_INR
)

def impute_vib_features(machine, vib_rms):
    """Categorizes Vib_RMS into ISO 10816-3 zones."""
    for zone, (low, high) in RMS_ZONE_BOUNDARIES[machine].items():
        if low <= vib_rms < high:
            return {'zone': zone}
    return {'zone': 'D'}

def simulate_trajectory(machine, start_rms, daily_hours_list, maintenance_day=None):
    """
    Path A Digital Twin: Simulates hour-by-hour mechanical wear.
    This replaces the live XGBoost prediction until the real model is connected.
    """
    history = [start_rms]
    current_rms = start_rms
    
    for day_idx, hours in enumerate(daily_hours_list):
        day_num = day_idx + 1
        
        # Apply Maintenance Recovery (Reset health if maintained today)
        if maintenance_day == day_num:
            zone = impute_vib_features(machine, current_rms)['zone']
            current_rms = MAINT_RECOVERY_RMS[machine].get(zone, current_rms)
            
        # Apply Hourly Wear (Degradation based on intensity of schedule)
        for _ in range(int(hours)):
            zone = impute_vib_features(machine, current_rms)['zone']
            current_rms += DRIFT_RATE_PER_HOUR[machine][zone]
            
        history.append(current_rms)
        
    return {'history': history}

def compute_scenario_a_cost(N_shafts, iso_zones):
    """
    Calculates the Baseline (Normal Schedule) Cost.
    Assumes a standard 16-hour shift (06:00-22:00) using average tariffs, 
    with no Peak-avoidance or smart scheduling.
    """
    # Rounding to match the 1-hour integer blocks used by the MILP solver
    total_hours_required = math.ceil(N_shafts / SHAFTS_PER_HOUR)
    total_cost = 0
    
    for m, zone in iso_zones.items():
        # Baseline Energy Cost
        energy = AVERAGE_POWER_KW[m][zone] * AVG_SHIFT_TARIFF * total_hours_required
        
        # Baseline Risk Cost (Defects mapped over the required hours)
        risk = DEFECT_PROBABILITY[m][zone] * REWORK_COST_INR * SHAFTS_PER_HOUR * total_hours_required
        
        total_cost += (energy + risk)
        
    return round(total_cost, 2)

def format_inr(val):
    """Formats financial numbers into Indian Rupees."""
    return f"₹{val:,.2f}"

def zone_badge_html(zone):
    """Generates the colored health badges for the Streamlit UI."""
    colors = {'A': '#2ecc71', 'B': '#f1c40f', 'C': '#e67e22', 'D': '#e74c3c'}
    return f'''
        <span style="background-color:{colors.get(zone,"#95a5a6")}; 
        padding:2px 8px; border-radius:4px; color:white; font-weight:bold;">
        Zone {zone}
        </span>
    '''