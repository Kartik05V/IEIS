# =============================================================================
# utils/helpers.py
# =============================================================================

import math
from utils.constants import (
    RMS_ZONE_BOUNDARIES, DRIFT_RATE_PER_HOUR, MAINT_RECOVERY_RMS, 
    AVERAGE_POWER_KW, SHAFTS_PER_HOUR, AVG_SHIFT_TARIFF, 
    DEFECT_PROBABILITY, REWORK_COST_INR
)

def impute_vib_features(machine, vib_rms):
    for zone, (low, high) in RMS_ZONE_BOUNDARIES[machine].items():
        if low <= vib_rms < high: return {'zone': zone}
    return {'zone': 'D'}

def simulate_trajectory(machine, start_rms, daily_hours_list, maintenance_day=None):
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
    # FIXED: Use math.ceil to match the solver's integer hourly blocks
    total_hours_required = math.ceil(N_shafts / SHAFTS_PER_HOUR)
    total_cost = 0
    
    for m, zone in iso_zones.items():
        energy = AVERAGE_POWER_KW[m][zone] * AVG_SHIFT_TARIFF * total_hours_required
        # Defect cost scales by hour block to match solver calculation
        risk = DEFECT_PROBABILITY[m][zone] * REWORK_COST_INR * SHAFTS_PER_HOUR * total_hours_required
        total_cost += energy + risk
        
    return round(total_cost, 2)

def format_inr(val):
    return f"₹{val:,.2f}"

def zone_badge_html(zone):
    colors = {'A': '#2ecc71', 'B': '#f1c40f', 'C': '#e67e22', 'D': '#e74c3c'}
    return f'<span style="background-color:{colors.get(zone,"#95a5a6")}; padding:2px 8px; border-radius:4px; color:white; font-weight:bold;">Zone {zone}</span>'