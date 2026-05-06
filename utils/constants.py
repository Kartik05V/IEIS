"""
constants.py — All fixed values for the Drive-Shaft Production Scheduler.
All values derived from the IEIS_Master_Dataset_Final_v2.csv dataset unless
stated otherwise.
"""

import math

# ── Machines ──────────────────────────────────────────────────────────────────
MACHINES = [
    'CNC_Turning',
    'CNC_Milling',
    'Induction_Hardener',
    'Cylindrical_Grinder',
    'Hydraulic_Press',
]

# Pipeline position — 1 = most upstream (first stage), 5 = most downstream
PIPELINE_POSITION = {
    'CNC_Turning':         1,
    'CNC_Milling':         2,
    'Induction_Hardener':  3,
    'Cylindrical_Grinder': 4,
    'Hydraulic_Press':     5,
}

# ── Cycle times ───────────────────────────────────────────────────────────────
CYCLE_TIME_PER_SHAFT_MINUTES = 58   # total pipeline time per shaft (fixed constant)
BOTTLENECK_STAGE_MINUTES     = 18   # CNC_Turning is the throughput bottleneck

STAGE_TIMES = {
    'CNC_Turning':         18,
    'CNC_Milling':         12,
    'Induction_Hardener':  8,
    'Cylindrical_Grinder': 14,
    'Hydraulic_Press':     6,
}

# ── Shift windows ─────────────────────────────────────────────────────────────
# Double Shift matches dataset's confirmed 06:00–22:00 production pattern.
SHIFT_WINDOWS = {
    'Double Shift (06:00–22:00)': list(range(6, 22)),
    'Triple Shift / 24-Hour':     list(range(0, 24)),
}

MAX_SHAFTS_PER_DAY = {
    'Double Shift (06:00–22:00)': 35,
    'Triple Shift / 24-Hour':     50,
}

MAX_DAYS = 10

# ── Electricity tariff — fixed daily pattern ──────────────────────────────────
TARIFF_BY_HOUR = {}
for _h in list(range(0, 6)) + [22, 23]:
    TARIFF_BY_HOUR[_h] = 6.0     # Off-Peak
for _h in range(6, 18):
    TARIFF_BY_HOUR[_h] = 8.0     # Mid-Peak
for _h in range(18, 22):
    TARIFF_BY_HOUR[_h] = 11.0    # Peak

TARIFF_LABEL = {6.0: '₹6 Off-Peak', 8.0: '₹8 Mid-Peak', 11.0: '₹11 Peak'}

def get_hour_priority(shift_window_hours):
    """Return shift hours sorted cheapest-tariff-first."""
    available  = set(shift_window_hours)
    off_peak   = [h for h in (list(range(0, 6)) + [22, 23]) if h in available]
    mid_peak   = [h for h in range(6, 18)  if h in available]
    peak       = [h for h in range(18, 22) if h in available]
    return off_peak + mid_peak + peak

# ── Combined cost scoring ─────────────────────────────────────────────────────
# Wear multiplier per ISO zone — derived from vibration mechanics:
# higher zone = more friction, heat, and material fatigue per operating hour.
ZONE_MULTIPLIER = {
    'A_Nominal':    1.0,
    'B_Acceptable': 1.5,
    'C_Alarm':      3.0,
    'D_Danger':     8.0,
    'DROPOUT':      999.0,   # effectively infinite — hard stop
}

# Base wear cost per machine per hour at Zone A (₹/hr).
# Represents overhaul/replacement cost distributed over expected service life.
BASE_WEAR_COST = {
    'CNC_Turning':         8.0,
    'CNC_Milling':         7.0,
    'Induction_Hardener':  10.0,  # higher — thermal stress machine
    'Cylindrical_Grinder': 9.0,
    'Hydraulic_Press':     11.0,  # highest — hydraulic pressure system
}

# ── Power constants (producing-only averages from dataset) ────────────────────
AVERAGE_POWER_KW = {
    'CNC_Turning':        {'A': 10.21, 'B': 9.41,  'C': 9.70,  'D': 10.07},
    'CNC_Milling':        {'A': 5.62,  'B': 7.82,  'C': 5.18,  'D': 8.00},
    'Induction_Hardener': {'A': 11.63, 'B': 15.71, 'C': 11.81, 'D': 15.67},
    'Hydraulic_Press':    {'A': 16.60, 'B': 17.38, 'C': 17.12, 'D': 16.99},
    'Cylindrical_Grinder':{'A': 4.52,  'B': 5.49,  'C': 3.91,  'D': 5.82},
}

# ── Maintenance windows ───────────────────────────────────────────────────────
# Safe operating hours before mandatory maintenance.
SAFE_HOURS_D_DANGER = {
    'CNC_Turning':         6,
    'CNC_Milling':         6,
    'Induction_Hardener':  4,   # lower — thermal failure risk
    'Cylindrical_Grinder': 6,
    'Hydraulic_Press':     4,   # lower — hydraulic failure risk
}

# Days of maintenance required per zone
MAINTENANCE_DAYS = {
    'D_Danger': 2,
    'DROPOUT':  3,
}

# ── ISO encoding ──────────────────────────────────────────────────────────────
ISO_ENCODING = {
    'A_Nominal': 0, 'B_Acceptable': 1,
    'C_Alarm': 2,   'D_Danger': 3,   'DROPOUT': 4,
}

ISO_TO_LETTER = {
    'A_Nominal': 'A', 'B_Acceptable': 'B',
    'C_Alarm':   'C', 'D_Danger':    'D', 'DROPOUT': 'D',
}

ZONE_BADGE = {
    'A_Nominal':    '🟢',
    'B_Acceptable': '🟡',
    'C_Alarm':      '🟠',
    'D_Danger':     '🔴',
    'DROPOUT':      '🔴',
}

# ── Quality risk notes per machine ────────────────────────────────────────────
MACHINE_QUALITY_RISKS = {
    'CNC_Turning':         'Tool chatter risk — check shaft journal surface finish',
    'CNC_Milling':         'Keyway dimensional accuracy at risk',
    'Induction_Hardener':  'Hardening uniformity risk — inspect case depth',
    'Cylindrical_Grinder': 'Grinding burn risk — check bearing seat tolerance',
    'Hydraulic_Press':     'Press-fit force risk — risk of incorrect bearing assembly',
}

# ── Vib_RMS input ranges (dataset max + 10% buffer) ──────────────────────────
VIB_RMS_INPUT_MIN = 0.0000
VIB_RMS_INPUT_MAX = {
    'CNC_Turning':         0.79,
    'CNC_Milling':         0.75,
    'Induction_Hardener':  0.74,
    'Hydraulic_Press':     1.49,   
    'Cylindrical_Grinder': 0.71,
}

# ── RMS bucket lookup (computed from producing-only rows in training data) ────
RMS_BUCKET_LOOKUP = {
    'CNC_Turning': [
        (0.0000, 0.1627, 2.9586, 1.4878, 'A_Nominal'),
        (0.1627, 0.3206, 2.9608, 1.4896, 'B_Acceptable'),
        (0.3206, 0.4472, 5.6918, 1.5093, 'C_Alarm'),
        (0.4472, 99.000, 5.9626, 1.4718, 'D_Danger'),
    ],
    'CNC_Milling': [
        (0.0000, 0.1626, 2.9575, 1.4871, 'A_Nominal'),
        (0.1626, 0.2605, 2.9615, 1.4894, 'B_Acceptable'),
        (0.2605, 0.4441, 5.9814, 1.4830, 'C_Alarm'),
        (0.4441, 99.000, 5.8545, 1.5278, 'D_Danger'),
    ],
    'Induction_Hardener': [
        (0.0000, 0.1677, 2.9578, 1.4908, 'A_Nominal'),
        (0.1677, 0.2721, 2.9657, 1.4936, 'B_Acceptable'),
        (0.2721, 0.4507, 5.8736, 1.4542, 'C_Alarm'),
        (0.4507, 99.000, 5.6725, 1.5192, 'D_Danger'),
    ],
    'Hydraulic_Press': [
        (0.0000, 0.1698, 2.9844, 1.5041, 'A_Nominal'),
        (0.1698, 0.2482, 3.7583, 1.7133, 'B_Acceptable'),
        (0.2482, 0.4215, 9.5285, 3.3187, 'C_Alarm'),
        (0.4215, 99.000, 7.2936, 1.9115, 'D_Danger'),
    ],
    'Cylindrical_Grinder': [
        (0.0000, 0.1666, 2.9614, 1.4878, 'A_Nominal'),
        (0.1666, 0.2637, 2.9598, 1.4892, 'B_Acceptable'),
        (0.2637, 0.4583, 5.9457, 1.4693, 'C_Alarm'),
        (0.4583, 99.000, 6.0024, 1.4751, 'D_Danger'),
    ],
}