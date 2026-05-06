"""
helpers.py — Core scheduling logic. Upgraded with Global Round-Robin Load Balancing.
"""

import math
from utils.constants import (
    MACHINES, PIPELINE_POSITION, BOTTLENECK_STAGE_MINUTES,
    SHIFT_WINDOWS, MAX_SHAFTS_PER_DAY, TARIFF_BY_HOUR, AVERAGE_POWER_KW,
    ZONE_MULTIPLIER, BASE_WEAR_COST, SAFE_HOURS_D_DANGER, SAFE_HOURS_C_ALARM, 
    MAINTENANCE_DAYS, ISO_TO_LETTER, RMS_BUCKET_LOOKUP,
)

def impute_vib_features(machine: str, vib_rms: float):
    for rms_min, rms_max, kurtosis, crest_factor, zone in RMS_BUCKET_LOOKUP[machine]:
        if rms_min <= vib_rms < rms_max:
            return kurtosis, crest_factor, zone
    last = RMS_BUCKET_LOOKUP[machine][-1]
    return last[2], last[3], last[4]

def calculate_slot_score(machine: str, hour: int, iso_zone: str) -> float:
    tariff      = TARIFF_BY_HOUR[hour]
    letter      = ISO_TO_LETTER[iso_zone]
    power_kw    = AVERAGE_POWER_KW[machine][letter]
    score = (power_kw * tariff) + (BASE_WEAR_COST[machine] * ZONE_MULTIPLIER[iso_zone])
    return round(score, 2)

def generate_schedule(N_shafts: int, X_days: int, iso_zones: dict, shift_key: str):
    shift_hours = SHIFT_WINDOWS[shift_key]
    shafts_per_slot = 60.0 / BOTTLENECK_STAGE_MINUTES

    # ── 1. Identify Worst Critical Machine ───────────────────────────────────
    severity = {'A_Nominal': 0, 'B_Acceptable': 1, 'C_Alarm': 2, 'D_Danger': 3, 'DROPOUT': 4}
    max_sev = max(severity[iso_zones[m]] for m in MACHINES)

    maint_machine, maint_zone = None, None
    safe_hrs, maint_start, maint_end = 999, 999, 999

    if max_sev >= 2:  # C_Alarm, D_Danger, or DROPOUT
        critical_machines = [m for m in MACHINES if severity[iso_zones[m]] == max_sev]
        maint_machine = min(critical_machines, key=lambda m: PIPELINE_POSITION[m])
        maint_zone = iso_zones[maint_machine]

        if maint_zone == 'DROPOUT':
            safe_hrs = 0
            maint_start = 1
        elif maint_zone == 'D_Danger':
            safe_hrs = SAFE_HOURS_D_DANGER[maint_machine]
            maint_start = 2
        elif maint_zone == 'C_Alarm':
            safe_hrs = SAFE_HOURS_C_ALARM
            maint_start = 3

        maint_end = maint_start + MAINTENANCE_DAYS[maint_zone] - 1

    # ── 2. Maintenance Plan Record ───────────────────────────────────────────
    maintenance_plan = {}
    if maint_machine:
        maintenance_plan[maint_machine] = {
            'zone': maint_zone,
            'safe_units': int(safe_hrs * shafts_per_slot) if maint_zone != 'DROPOUT' else 0,
            'safe_hours': safe_hrs,
            'maint_start': maint_start,
            'maint_end': maint_end,
            'resume_zone': 'B_Acceptable',
        }

    # ── 3. Map Daily States & Gather ALL Global Slots ────────────────────────
    machine_states_by_day = {}
    effective_zones_by_day = {}
    global_slots = []

    for day in range(1, X_days + 1):
        eff_zones = dict(iso_zones)
        if maint_machine and day > maint_end:
            for m in MACHINES:
                if severity[iso_zones[m]] >= 2:
                    eff_zones[m] = 'B_Acceptable'
        effective_zones_by_day[day] = eff_zones

        m_states = {}
        in_maint_window = (maint_machine is not None and maint_start <= day <= maint_end)

        for m in MACHINES:
            if m == maint_machine:
                if maint_zone == 'DROPOUT' and day >= maint_start:
                    m_states[m] = 'MAINTENANCE'
                elif in_maint_window:
                    m_states[m] = 'MAINTENANCE'
                else:
                    m_states[m] = 'ACTIVE'
            elif in_maint_window:
                m_states[m] = 'STARVED'
            else:
                m_states[m] = 'ACTIVE'
        machine_states_by_day[day] = m_states

        # Extract available hours (if not totally in maintenance)
        if not in_maint_window and not (maint_machine and maint_zone == 'DROPOUT' and day >= maint_start):
            active_machines = [m for m in MACHINES if m_states[m] == 'ACTIVE']
            if active_machines:
                for h in shift_hours:
                    score = sum(calculate_slot_score(m, h, eff_zones[m]) for m in active_machines)
                    score = round(score, 2)
                    phase = 1 if day < maint_start else 3
                    global_slots.append({
                        'day': day, 'hour': h, 'score': score, 
                        'phase': phase, 'active_machines': active_machines
                    })

    # ── 4. Global Round-Robin Allocation ─────────────────────────────────────
    # The magic fix: Sort by Score, then Hour, then Day. This perfectly spreads 
    # equal-cost slots (like 06:00am) horizontally across all 5 days!
    global_slots.sort(key=lambda x: (x['score'], x['hour'], x['day'])) 

    shafts_remaining = float(N_shafts)
    daily_shafts = {d: 0.0 for d in range(1, X_days + 1)}
    phase1_hours_used = 0
    assigned_run_slots = []

    for slot in global_slots:
        if shafts_remaining <= 0.001:
            break

        day = slot['day']
        phase = slot['phase']

        # Enforce max daily capacity
        if daily_shafts[day] + 0.01 >= MAX_SHAFTS_PER_DAY[shift_key]:
            continue

        # Enforce safe hours before maintenance
        if phase == 1 and maint_machine:
            if phase1_hours_used >= safe_hrs:
                continue

        # Assign slot
        production_this_slot = min(shafts_per_slot, shafts_remaining, MAX_SHAFTS_PER_DAY[shift_key] - daily_shafts[day])
        shafts_remaining -= production_this_slot
        daily_shafts[day] += production_this_slot

        if phase == 1 and maint_machine:
            phase1_hours_used += 1

        assigned_run_slots.append((day, slot['hour'], slot['active_machines']))

    # ── 5. Construct Final Grid ──────────────────────────────────────────────
    schedule = {}
    for day in range(1, X_days + 1):
        schedule[day] = {}
        m_states = machine_states_by_day[day]
        for m in MACHINES:
            schedule[day][m] = {}
            for h in range(24):
                if h not in shift_hours:           schedule[day][m][h] = 'OUTSIDE_SHIFT'
                elif m_states[m] == 'MAINTENANCE': schedule[day][m][h] = 'MAINTENANCE'
                elif m_states[m] == 'STARVED':     schedule[day][m][h] = 'STARVED'
                else:                              schedule[day][m][h] = 'PENDING'

    # Apply assigned RUN slots
    for day, h, active_machines in assigned_run_slots:
        for m in active_machines:
            schedule[day][m][h] = 'RUN'

    # Convert unused to DEFER
    for day in range(1, X_days + 1):
        eff_zones = effective_zones_by_day[day]
        for m in MACHINES:
            for h in range(24):
                if schedule[day][m][h] == 'PENDING':
                    schedule[day][m][h] = 'DEFER_HEALTH' if eff_zones[m] == 'C_Alarm' else 'DEFER_COST'

    extra_days = 0
    if shafts_remaining > 0.5:
        extra_days = math.ceil(shafts_remaining / MAX_SHAFTS_PER_DAY[shift_key])

    shafts_completed = N_shafts - max(int(round(shafts_remaining)), 0)
    return schedule, max(0, min(N_shafts, shafts_completed)), extra_days, maintenance_plan

def calculate_energy_cost(schedule: dict, iso_zones: dict, shift_key: str):
    shift_hours = SHIFT_WINDOWS[shift_key]
    optimized_cost = 0.0
    baseline_cost = 0.0

    for day in schedule:
        for m in MACHINES:
            letter = ISO_TO_LETTER[iso_zones[m]]
            power_kw = AVERAGE_POWER_KW[m][letter]

            for h in range(24):
                tariff = TARIFF_BY_HOUR[h]
                action = schedule[day][m][h]

                if action == 'RUN':
                    optimized_cost += power_kw * tariff

                if h in shift_hours and action not in ('MAINTENANCE', 'STARVED', 'OUTSIDE_SHIFT'):
                    baseline_cost += power_kw * tariff

    return optimized_cost, baseline_cost, baseline_cost - optimized_cost