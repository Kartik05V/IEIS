# =============================================================================
# utils/scheduler.py
# Stochastic MILP Optimization - Dynamic Survival & Proactive Maintenance
# =============================================================================

import pulp
import math
from utils.constants import *
from utils.helpers import simulate_trajectory, impute_vib_features, get_hourly_failure_probability

def run_milp(N_shafts, X_days, iso_zones, vib_rms_inputs):
    CATASTROPHIC_PENALTY_INR = 150000 
    
    prob = pulp.LpProblem("IEIS_Cost_Minimization", pulp.LpMinimize)
    run = pulp.LpVariable.dicts("run", 
        ((m, d, h) for m in MACHINES for d in range(1, X_days + 1) for h in SHIFT_HOURS), 
        cat='Binary')
    
    maint_windows = {}
    stop_machines = set()
    est_hours_per_day = math.ceil((N_shafts / SHAFTS_PER_HOUR) / X_days)

    # ── 1. AI Foresight: Proactive Maintenance Trigger ──────────────────────
    for m in MACHINES:
        severity_gamma = min(vib_rms_inputs[m] / 0.5, 1.0)
        z_current = impute_vib_features(m, vib_rms_inputs[m])['zone']
        
        if z_current == 'D':
            stop_machines.add(m)
            continue
            
        # Fast-forward simulation to predict when it crosses the safety threshold
        for d in range(1, X_days + 1):
            cum_hours = d * est_hours_per_day
            p_xgb = get_hourly_failure_probability(m, severity_gamma, cum_hours)
            
            if p_xgb > 0.35 or z_current == 'C': 
                maint_dur = 2
                maint_target_day = max(1, d - 1) # Schedule day BEFORE predicted failure
                available_peaks = [h for h in PEAK_HOURS if h in SHIFT_HOURS]
                
                if len(available_peaks) >= maint_dur:
                    maint_windows[m] = {
                        'day': maint_target_day, 
                        'hours': available_peaks[:maint_dur], 
                        'zone_before': 'AI Predicted High Risk'
                    }
                break # Maintenance scheduled, stop checking future days

    # ── 2. Stochastic Objective Function ────────────────────────────────────
    obj = 0
    for d in range(1, X_days + 1):
        cum_hours_d = d * est_hours_per_day
        for h in SHIFT_HOURS:
            tie_breaker = d * 0.001 
            for m in MACHINES:
                if m in stop_machines: continue
                
                severity_gamma = min(vib_rms_inputs[m] / 0.5, 1.0)
                p_xgb = get_hourly_failure_probability(m, severity_gamma, cum_hours_d)
                z = impute_vib_features(m, vib_rms_inputs[m])['zone']
                
                power_cost = AVERAGE_POWER_KW[m][z] * TARIFF_BY_HOUR[h]
                defect_cost = DEFECT_PROBABILITY[m][z] * REWORK_COST_INR * SHAFTS_PER_HOUR
                expected_failure_cost = CATASTROPHIC_PENALTY_INR * p_xgb
                
                obj += (power_cost + defect_cost + expected_failure_cost + tie_breaker) * run[m, d, h]
                    
    prob += obj

    # ── 3. Constraints ──────────────────────────────────────────────────────
    prob += pulp.lpSum(run['CNC_Turning', d, h] * SHAFTS_PER_HOUR 
                       for d in range(1, X_days + 1) for h in SHIFT_HOURS) >= N_shafts

    for d in range(1, X_days + 1):
        prob += pulp.lpSum(run['CNC_Turning', d, h] * SHAFTS_PER_HOUR 
                           for h in SHIFT_HOURS) <= MAX_SHAFTS_PER_DAY + 0.1
                           
        for h in SHIFT_HOURS:
            line_can_run = True
            for m in MACHINES:
                if m in maint_windows and maint_windows[m]['day'] == d and h in maint_windows[m]['hours']:
                    line_can_run = False
                    
            if not line_can_run:
                for m in MACHINES: prob += run[m, d, h] == 0
            else:
                for m in MACHINES:
                    if m in stop_machines: prob += run[m, d, h] == 0
                    elif m != 'CNC_Turning': prob += run[m, d, h] == run['CNC_Turning', d, h]

    # ── 4. Execution & Results ──────────────────────────────────────────────
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if prob.status != pulp.LpStatusOptimal: 
        raise ValueError("Target quota cannot be met within the provided days and shift limits.")

    real_cost = 0
    actual_hours = [0] * X_days
    schedule = {d: {m: {h: 'OUTSIDE_SHIFT' for h in range(24)} for m in MACHINES} for d in range(1, X_days + 1)}

    for d in range(1, X_days + 1):
        for h in SHIFT_HOURS:
            if run['CNC_Turning', d, h].varValue == 1:
                actual_hours[d-1] += 1
                for m in MACHINES:
                    z = impute_vib_features(m, vib_rms_inputs[m])['zone']
                    real_cost += (AVERAGE_POWER_KW[m][z] * TARIFF_BY_HOUR[h]) + (DEFECT_PROBABILITY[m][z] * REWORK_COST_INR * SHAFTS_PER_HOUR)

            for m in MACHINES:
                is_maint = (m in maint_windows and maint_windows[m]['day'] == d and h in maint_windows[m]['hours'])
                
                if m in stop_machines: schedule[d][m][h] = 'STOP'
                elif is_maint: schedule[d][m][h] = 'MAINT'
                elif run[m, d, h].varValue == 1: schedule[d][m][h] = 'RUN'
                else: schedule[d][m][h] = 'DEFER-Cost'

    traj = {m: simulate_trajectory(m, vib_rms_inputs[m], actual_hours, 
            maintenance_day=maint_windows[m]['day'] if m in maint_windows else None) 
            for m in MACHINES}
            
    return schedule, maint_windows, traj, real_cost