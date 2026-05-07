# =============================================================================
# utils/constants.py
# =============================================================================

MACHINES = ['CNC_Turning', 'CNC_Milling', 'Induction_Hardener', 'Hydraulic_Press', 'Cylindrical_Grinder']

MACHINE_DISPLAY_NAMES = {
    'CNC_Turning': 'CNC Turning', 'CNC_Milling': 'CNC Milling',
    'Induction_Hardener': 'Induction Hardener', 'Hydraulic_Press': 'Hydraulic Press',
    'Cylindrical_Grinder': 'Cylindrical Grinder',
}

SHIFT_HOURS = list(range(7, 22)) 
MAX_SHAFTS_PER_DAY = 35
BOTTLENECK_MINUTES = 18
SHAFTS_PER_HOUR = 3.333

# ── Tariff Setup ────────────────────────────────────────────────────────────
TARIFF_BY_HOUR = {}
for h in list(range(0, 6)) + [22, 23]: TARIFF_BY_HOUR[h] = 6.0    # Off-peak
for h in range(6, 18):                 TARIFF_BY_HOUR[h] = 8.0    # Mid-peak
for h in range(18, 22):                TARIFF_BY_HOUR[h] = 11.0   # Peak

PEAK_HOURS = list(range(18, 22))
AVG_SHIFT_TARIFF = 8.2  

# ── ISO Zones & Boundaries ──────────────────────────────────────────────────
RMS_ZONE_BOUNDARIES = {
    'CNC_Turning':         {'A': (0.00, 0.16), 'B': (0.16, 0.32), 'C': (0.32, 0.45), 'D': (0.45, 9.9)},
    'CNC_Milling':         {'A': (0.00, 0.16), 'B': (0.16, 0.26), 'C': (0.26, 0.44), 'D': (0.44, 9.9)},
    'Induction_Hardener':  {'A': (0.00, 0.16), 'B': (0.16, 0.27), 'C': (0.27, 0.45), 'D': (0.45, 9.9)},
    'Hydraulic_Press':     {'A': (0.00, 0.17), 'B': (0.17, 0.24), 'C': (0.24, 0.40), 'D': (0.40, 9.9)},
    'Cylindrical_Grinder': {'A': (0.00, 0.16), 'B': (0.16, 0.26), 'C': (0.26, 0.42), 'D': (0.42, 9.9)},
}

C_ALARM_THRESHOLD = {m: RMS_ZONE_BOUNDARIES[m]['C'][0] for m in MACHINES}
VIB_RMS_MAX = {'CNC_Turning': 0.70, 'CNC_Milling': 0.70, 'Induction_Hardener': 0.70, 'Hydraulic_Press': 1.40, 'Cylindrical_Grinder': 0.70}

# ── Financial Parameters ───────────────────────────────────────────────────
AVERAGE_POWER_KW = {
    'CNC_Turning': {'A': 10.2, 'B': 9.4, 'C': 9.7, 'D': 10.0},
    'CNC_Milling': {'A': 5.6, 'B': 7.8, 'C': 5.2, 'D': 8.0},
    'Induction_Hardener': {'A': 11.6, 'B': 15.7, 'C': 11.8, 'D': 15.6},
    'Hydraulic_Press': {'A': 16.6, 'B': 17.4, 'C': 17.1, 'D': 17.0},
    'Cylindrical_Grinder': {'A': 4.5, 'B': 5.5, 'C': 3.9, 'D': 5.8},
}

DEFECT_PROBABILITY = {
    'CNC_Turning': {'A': 0.00, 'B': 0.005, 'C': 0.04, 'D': 0.12},
    'CNC_Milling': {'A': 0.00, 'B': 0.005, 'C': 0.03, 'D': 0.10},
    'Induction_Hardener': {'A': 0.00, 'B': 0.003, 'C': 0.05, 'D': 0.15},
    'Hydraulic_Press': {'A': 0.00, 'B': 0.006, 'C': 0.04, 'D': 0.13},
    'Cylindrical_Grinder': {'A': 0.00, 'B': 0.004, 'C': 0.06, 'D': 0.18},
}
REWORK_COST_INR = 2000

# ── Health Drift Rates ─────────────────────────────────────────────────────
DRIFT_RATE_PER_HOUR = {
    'CNC_Turning': {'A': 0.0003, 'B': 0.001, 'C': 0.005, 'D': 0.015},
    'CNC_Milling': {'A': 0.0002, 'B': 0.0009, 'C': 0.004, 'D': 0.014},
    'Induction_Hardener': {'A': 0.0002, 'B': 0.0008, 'C': 0.004, 'D': 0.014},
    'Hydraulic_Press': {'A': 0.0001, 'B': 0.0007, 'C': 0.003, 'D': 0.010},
    'Cylindrical_Grinder': {'A': 0.0003, 'B': 0.001, 'C': 0.005, 'D': 0.016},
}

MAINT_RECOVERY_RMS = {
    'CNC_Turning': {'C': 0.20, 'D': 0.35}, 'CNC_Milling': {'C': 0.18, 'D': 0.35},
    'Induction_Hardener': {'C': 0.18, 'D': 0.38}, 'Hydraulic_Press': {'C': 0.12, 'D': 0.40},
    'Cylindrical_Grinder': {'C': 0.20, 'D': 0.32},
}
MAINT_DURATION_HOURS = {'C': 2, 'D': 4}

MACHINE_QUALITY_RISKS = {
    'CNC_Turning': 'Diameter and length tolerances on shaft body (±0.05 mm)',
    'CNC_Milling': 'Keyway and spline geometry (±0.02 mm)',
    'Induction_Hardener': 'Case depth and surface hardness variation',
    'Hydraulic_Press': 'Press-fit force consistency and shaft straightness',
    'Cylindrical_Grinder': 'Bearing seat finish h6/g6 tolerance (±0.008 mm)',
}

CELL_LABELS = {'RUN': '▶ RUN', 'MAINT': '🔧 MAINT', 'DEFER-Cost': '💰 DEFER', 'STOP': '🛑 STOP', 'OUTSIDE_SHIFT': '—'}
MONTH_NAMES = {1:'Jan', 2:'Feb', 3:'Mar', 4:'Apr', 5:'May', 6:'Jun', 7:'Jul', 8:'Aug', 9:'Sep', 10:'Oct', 11:'Nov', 12:'Dec'}
MONTHLY_ENERGY_COST_2023 = {1:189905, 2:174371, 3:200357, 4:178672, 5:208118, 6:197764, 7:197020, 8:208251, 9:190970, 10:192433, 11:191640, 12:190744}