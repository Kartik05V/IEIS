# =============================================================================
# utils/scheduler.py
# =============================================================================

import pulp
from utils.constants import *
from utils.helpers import simulate_trajectory, impute_vib_features

def run_milp(N_shafts, X_days, iso_zones, vib_rms_inputs):
    maint_windows = {}
    stop_machines = set()

    for m in MACHINES:
        zone = iso_zones[m]
        if zone == 'D': stop_machines.add(m); continue
        # Proactive maintenance for Zone C during Peak Hours
        if zone == 'C':
            for d in range(1, X_days + 1):
                maint_windows[m] = {'day': d, 'hours': PEAK_HOURS[-2:], 'zone_before': zone}
                break

    prob = pulp.LpProblem("Original_Industrial_Optimizer", pulp.LpMinimize)
    run = pulp.LpVariable.dicts("run", ((m, d, h) for m in MACHINES for d in range(1, X_days + 1) for h in SHIFT_HOURS), cat='Binary')

    # Objective: Real Energy + Real Quality Risk
    obj = 0
    for d in range(1, X_days + 1):
        for h in SHIFT_HOURS:
            # Microscopic tie-breaker (₹0.01 per day) to enforce "Ship Early" without ruining the math
            tie_breaker = d * 0.01 
            for m in MACHINES:
                if m in stop_machines: continue
                z = iso_zones[m]
                power_cost = AVERAGE_POWER_KW[m][z] * TARIFF_BY_HOUR[h]
                defect_cost = DEFECT_PROBABILITY[m][z] * REWORK_COST_INR * SHAFTS_PER_HOUR
                obj += (power_cost + defect_cost + tie_breaker) * run[m, d, h]
    prob += obj

    prob += pulp.lpSum(run['CNC_Turning', d, h] * SHAFTS_PER_HOUR for d in range(1, X_days + 1) for h in SHIFT_HOURS) >= N_shafts

    for d in range(1, X_days + 1):
        prob += pulp.lpSum(run['CNC_Turning', d, h] * SHAFTS_PER_HOUR for h in SHIFT_HOURS) <= MAX_SHAFTS_PER_DAY + 0.1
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

    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if prob.status != pulp.LpStatusOptimal: raise ValueError("Target quota cannot be met. Increase days.")

    # Re-calculate clean financial cost without the tie-breaker
    real_cost = 0
    actual_hours = [0] * X_days
    schedule = {d: {m: {h: 'OUTSIDE_SHIFT' for h in range(24)} for m in MACHINES} for d in range(1, X_days + 1)}

    for d in range(1, X_days + 1):
        for h in SHIFT_HOURS:
            if run['CNC_Turning', d, h].varValue == 1:
                actual_hours[d-1] += 1
                for m in MACHINES:
                    z = iso_zones[m]
                    real_cost += (AVERAGE_POWER_KW[m][z] * TARIFF_BY_HOUR[h]) + (DEFECT_PROBABILITY[m][z] * REWORK_COST_INR * SHAFTS_PER_HOUR)

            for m in MACHINES:
                is_maint = (m in maint_windows and maint_windows[m]['day'] == d and h in maint_windows[m]['hours'])
                if m in stop_machines: schedule[d][m][h] = 'STOP'
                elif is_maint: schedule[d][m][h] = 'MAINT'
                elif run[m, d, h].varValue == 1: schedule[d][m][h] = 'RUN'
                else: schedule[d][m][h] = 'DEFER-Cost'

    traj = {m: simulate_trajectory(m, vib_rms_inputs[m], actual_hours, maintenance_day=maint_windows[m]['day'] if m in maint_windows else None) for m in MACHINES}

    return schedule, maint_windows, traj, real_cost