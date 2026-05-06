"""
helpers.py — Core scheduling logic for the Drive-Shaft Production Scheduler.

Contains 4 functions:
  1. impute_vib_features()    — derive Kurtosis, CrestFactor, zone from Vib_RMS
  2. calculate_slot_score()   — combined energy + wear cost per machine-hour slot
  3. generate_schedule()      — greedy multi-day scheduler with maintenance windows
  4. calculate_energy_cost()  — optimized vs baseline cost comparison
"""

import math
from utils.constants import (
    MACHINES, PIPELINE_POSITION, BOTTLENECK_STAGE_MINUTES,
    SHIFT_WINDOWS, MAX_SHAFTS_PER_DAY,
    TARIFF_BY_HOUR, AVERAGE_POWER_KW,
    ZONE_MULTIPLIER, BASE_WEAR_COST,
    SAFE_HOURS_D_DANGER, MAINTENANCE_DAYS,
    ISO_TO_LETTER, RMS_BUCKET_LOOKUP,
)

# ─────────────────────────────────────────────────────────────────────────────
# Function 1 — impute_vib_features
# ─────────────────────────────────────────────────────────────────────────────
def impute_vib_features(machine: str, vib_rms: float):
    for rms_min, rms_max, kurtosis, crest_factor, zone in RMS_BUCKET_LOOKUP[machine]:
        if rms_min <= vib_rms < rms_max:
            return kurtosis, crest_factor, zone
    last = RMS_BUCKET_LOOKUP[machine][-1]
    return last[2], last[3], last[4]

# ─────────────────────────────────────────────────────────────────────────────
# Function 2 — calculate_slot_score
# ─────────────────────────────────────────────────────────────────────────────
def calculate_slot_score(machine: str, hour: int, iso_zone: str) -> float:
    tariff      = TARIFF_BY_HOUR[hour]
    letter      = ISO_TO_LETTER[iso_zone]
    power_kw    = AVERAGE_POWER_KW[machine][letter]
    energy_cost = power_kw * tariff
    wear_cost   = BASE_WEAR_COST[machine] * ZONE_MULTIPLIER[iso_zone]
    return energy_cost + wear_cost

# ─────────────────────────────────────────────────────────────────────────────
# Function 3 — generate_schedule
# ─────────────────────────────────────────────────────────────────────────────
def generate_schedule(N_shafts: int, X_days: int,
                      iso_zones: dict, shift_key: str):
    shift_hours = SHIFT_WINDOWS[shift_key]

    critical = {
        m: iso_zones[m]
        for m in MACHINES
        if iso_zones[m] in ('D_Danger', 'DROPOUT')
    }

    if critical:
        maint_machine = min(critical, key=lambda m: PIPELINE_POSITION[m])
        maint_zone    = critical[maint_machine]

        d_danger_set = {m for m, z in critical.items() if z == 'D_Danger'}
        if d_danger_set:
            effective_safe_hrs = min(SAFE_HOURS_D_DANGER[m] for m in d_danger_set)
        else:
            effective_safe_hrs = 0   

        safe_units     = int(effective_safe_hrs * (60.0 / BOTTLENECK_STAGE_MINUTES))
        maint_days_cnt = MAINTENANCE_DAYS[maint_zone]
        maint_start    = 2
        maint_end      = 1 + maint_days_cnt
    else:
        maint_machine      = None
        maint_zone         = None
        effective_safe_hrs = len(shift_hours)
        safe_units         = N_shafts
        maint_start        = None
        maint_end          = None
        maint_days_cnt     = 0
        d_danger_set       = set()

    phase1_quota      = min(safe_units, N_shafts)
    shafts_remaining  = float(N_shafts)

    schedule         = {}
    maintenance_plan = {}

    for m in critical:
        maintenance_plan[m] = {
            'zone':        critical[m],
            'safe_units':  safe_units,
            'safe_hours':  effective_safe_hrs,
            'maint_start': maint_start,
            'maint_end':   maint_end,
            'resume_zone': 'B_Acceptable',
        }

    for day in range(1, X_days + 1):
        schedule[day] = {}

        effective_zones = dict(iso_zones)
        if maint_end and day > maint_end:
            for m in critical:
                effective_zones[m] = 'B_Acceptable'

        in_maint_window = (maint_machine is not None and
                           maint_start <= day <= maint_end)

        machine_states = {}
        for m in MACHINES:
            if m in critical:
                if critical[m] == 'DROPOUT':
                    machine_states[m] = 'MAINTENANCE'
                elif in_maint_window:
                    machine_states[m] = 'MAINTENANCE'
                else:
                    machine_states[m] = 'ACTIVE'
            elif in_maint_window:
                machine_states[m] = 'STARVED'
            else:
                machine_states[m] = 'ACTIVE'

        if in_maint_window:
            today_quota = 0.0
        elif day == 1 and critical:
            today_quota = float(phase1_quota)
        else:
            today_quota = float(min(MAX_SHAFTS_PER_DAY[shift_key],
                                    shafts_remaining))

        for m in MACHINES:
            schedule[day][m] = {}
            for h in range(24):
                if h not in shift_hours:
                    schedule[day][m][h] = 'OUTSIDE_SHIFT'
                elif machine_states[m] == 'MAINTENANCE':
                    schedule[day][m][h] = 'MAINTENANCE'
                elif machine_states[m] == 'STARVED':
                    schedule[day][m][h] = 'STARVED'
                else:
                    schedule[day][m][h] = 'PENDING'

        if today_quota > 0:
            active_machines = [m for m in MACHINES if machine_states[m] == 'ACTIVE']

            hour_scores = []
            for h in shift_hours:
                if all(schedule[day][m][h] == 'PENDING' for m in active_machines):
                    total_score = sum(
                        calculate_slot_score(m, h, effective_zones[m])
                        for m in active_machines
                    )
                    hour_scores.append((total_score, h))

            hour_scores.sort(key=lambda x: x[0])

            shafts_today        = 0.0
            d_danger_hours_used = 0

            for _, h in hour_scores:
                if shafts_today     >= today_quota: break
                if shafts_remaining <= 0: break

                if (day == 1 and d_danger_set and
                        d_danger_hours_used >= effective_safe_hrs):
                    continue

                shafts_this = min(
                    60.0 / BOTTLENECK_STAGE_MINUTES,   
                    today_quota     - shafts_today,
                    shafts_remaining
                )

                shafts_today     += shafts_this
                shafts_remaining -= shafts_this

                if day == 1 and d_danger_set:
                    d_danger_hours_used += 1

                for m in active_machines:
                    schedule[day][m][h] = 'RUN'

        for m in MACHINES:
            for h in range(24):
                if schedule[day][m][h] == 'PENDING':
                    z = effective_zones[m]
                    schedule[day][m][h] = (
                        'DEFER_HEALTH' if z == 'C_Alarm' else 'DEFER_COST'
                    )

    extra_days = 0
    if shafts_remaining > 0.5:   
        extra_days = math.ceil(float(shafts_remaining) / MAX_SHAFTS_PER_DAY[shift_key])

    shafts_completed = N_shafts - max(int(round(shafts_remaining)), 0)
    shafts_completed = max(0, min(N_shafts, shafts_completed))

    return schedule, shafts_completed, extra_days, maintenance_plan

# ─────────────────────────────────────────────────────────────────────────────
# Function 4 — calculate_energy_cost
# ─────────────────────────────────────────────────────────────────────────────
def calculate_energy_cost(schedule: dict, iso_zones: dict, shift_key: str):
    shift_hours      = SHIFT_WINDOWS[shift_key]
    optimized_cost   = 0.0
    baseline_cost    = 0.0

    for day in schedule:
        for m in MACHINES:
            letter   = ISO_TO_LETTER[iso_zones[m]]
            power_kw = AVERAGE_POWER_KW[m][letter]

            for h in range(24):
                tariff = TARIFF_BY_HOUR[h]
                action = schedule[day][m][h]

                if action == 'RUN':
                    optimized_cost += power_kw * tariff

                if (h in shift_hours and
                        action not in ('MAINTENANCE', 'STARVED', 'OUTSIDE_SHIFT')):
                    baseline_cost += power_kw * tariff

    savings = baseline_cost - optimized_cost
    return optimized_cost, baseline_cost, savings