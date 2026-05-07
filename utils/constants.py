# =============================================================================
# utils/constants.py
# Engineering Source of Truth - IEIS v3 (Path A: XGBoost Simulation)
# =============================================================================

# ── Project Narrative & ML Branding ─────────────────────────────────────────
ML_ENGINE_NAME = "XGBoost Predictive Maintenance Engine"

# ── Machines & Core Parameters ──────────────────────────────────────────────
MACHINES = [
    'CNC_Turning', 'CNC_Milling', 'Induction_Hardener', 
    'Hydraulic_Press', 'Cylindrical_Grinder'
]

MACHINE_DISPLAY_NAMES = {
    'CNC_Turning':         'CNC Turning',
    'CNC_Milling':         'CNC Milling',
    'Induction_Hardener':  'Induction Hardener',
    'Hydraulic_Press':     'Hydraulic Press',
    'Cylindrical_Grinder': 'Cylindrical Grinder',
}

# New 16-Hour Dual Shift: 06:00 to 21:59
SHIFT_HOURS = list(range(6, 22))      
MAX_SHAFTS_PER_DAY = 35
BOTTLENECK_MINUTES = 18
SHAFTS_PER_HOUR = 3.333               # 60 / 18

# ── Revised Time of Day (ToD) Tariff Structure ──────────────────────────────
TARIFF_BY_HOUR = {}

# Nighttime (Rebate/Lowest): 22:00 to 06:00
for h in [22, 23, 0, 1, 2, 3, 4, 5]: 
    TARIFF_BY_HOUR[h] = 6.0    

# Daytime (Normal): 06:00 to 09:00 AND 12:00 to 18:00
for h in [6, 7, 8, 12, 13, 14, 15, 16, 17]: 
    TARIFF_BY_HOUR[h] = 8.0    

# Peak Time (Highest): 09:00 to 12:00 AND 18:00 to 22:00
for h in [9, 10, 11, 18, 19, 20, 21]: 
    TARIFF_BY_HOUR[h] = 11.0   

# We track all peak hours to force opportunistic maintenance into these expensive slots
PEAK_HOURS = [9, 10, 11, 18, 19, 20, 21]

# Average tariff across the specific 16-hour working shift (Used for Baseline math)
AVG_SHIFT_TARIFF = sum(TARIFF_BY_HOUR[h] for h in SHIFT_HOURS) / len(SHIFT_HOURS) 

# ── ISO 10816-3 Zones & Boundaries ──────────────────────────────────────────
RMS_ZONE_BOUNDARIES = {
    'CNC_Turning':         {'A': (0.00, 0.16), 'B': (0.16, 0.32), 'C': (0.32, 0.45), 'D': (0.45, 9.9)},
    'CNC_Milling':         {'A': (0.00, 0.16), 'B': (0.16, 0.26), 'C': (0.26, 0.44), 'D': (0.44, 9.9)},
    'Induction_Hardener':  {'A': (0.00, 0.16), 'B': (0.16, 0.27), 'C': (0.27, 0.45), 'D': (0.45, 9.9)},
    'Hydraulic_Press':     {'A': (0.00, 0.17), 'B': (0.17, 0.24), 'C': (0.24, 0.40), 'D': (0.40, 9.9)},
    'Cylindrical_Grinder': {'A': (0.00, 0.16), 'B': (0.16, 0.26), 'C': (0.26, 0.42), 'D': (0.42, 9.9)},
}

C_ALARM_THRESHOLD = {m: RMS_ZONE_BOUNDARIES[m]['C'][0] for m in MACHINES}
VIB_RMS_MAX = {
    'CNC_Turning': 0.70, 
    'CNC_Milling': 0.70, 
    'Induction_Hardener': 0.70, 
    'Hydraulic_Press': 1.40, 
    'Cylindrical_Grinder': 0.70
}

# ── Financial Parameters (Realistic ROI) ────────────────────────────────────
AVERAGE_POWER_KW = {
    'CNC_Turning':         {'A': 10.2, 'B': 9.4, 'C': 9.7, 'D': 10.0},
    'CNC_Milling':         {'A': 5.6,  'B': 7.8, 'C': 5.2, 'D': 8.0},
    'Induction_Hardener':  {'A': 11.6, 'B': 15.7, 'C': 11.8, 'D': 15.6},
    'Hydraulic_Press':     {'A': 16.6, 'B': 17.4, 'C': 17.1, 'D': 17.0},
    'Cylindrical_Grinder': {'A': 4.5,  'B': 5.5, 'C': 3.9, 'D': 5.8},
}

DEFECT_PROBABILITY = {
    'CNC_Turning':         {'A': 0.000, 'B': 0.005, 'C': 0.040, 'D': 0.120},
    'CNC_Milling':         {'A': 0.000, 'B': 0.005, 'C': 0.035, 'D': 0.100},
    'Induction_Hardener':  {'A': 0.000, 'B': 0.003, 'C': 0.050, 'D': 0.150},
    'Hydraulic_Press':     {'A': 0.000, 'B': 0.006, 'C': 0.045, 'D': 0.130},
    'Cylindrical_Grinder': {'A': 0.000, 'B': 0.004, 'C': 0.060, 'D': 0.180},
}

REWORK_COST_INR = 2000

# ── Simulated XGBoost Drift & Recovery Data ─────────────────────────────────
# This acts as our "Digital Twin" for Path A until the real model is connected.
DRIFT_RATE_PER_HOUR = {
    'CNC_Turning':         {'A': 0.0003, 'B': 0.0010, 'C': 0.0050, 'D': 0.0150},
    'CNC_Milling':         {'A': 0.0002, 'B': 0.0009, 'C': 0.0045, 'D': 0.0140},
    'Induction_Hardener':  {'A': 0.0002, 'B': 0.0008, 'C': 0.0042, 'D': 0.0145},
    'Hydraulic_Press':     {'A': 0.0001, 'B': 0.0007, 'C': 0.0035, 'D': 0.0100},
    'Cylindrical_Grinder': {'A': 0.0003, 'B': 0.0011, 'C': 0.0055, 'D': 0.0160},
}

MAINT_RECOVERY_RMS = {
    'CNC_Turning':         {'C': 0.20, 'D': 0.38},
    'CNC_Milling':         {'C': 0.18, 'D': 0.38},
    'Induction_Hardener':  {'C': 0.19, 'D': 0.40},
    'Hydraulic_Press':     {'C': 0.12, 'D': 0.42},
    'Cylindrical_Grinder': {'C': 0.21, 'D': 0.36},
}
MAINT_DURATION_HOURS = {'C': 2, 'D': 4}

MACHINE_QUALITY_RISKS = {
    'CNC_Turning':         'Diameter and length tolerances on shaft body (±0.05 mm)',
    'CNC_Milling':         'Keyway and spline geometry (±0.02 mm)',
    'Induction_Hardener':  'Case depth and surface hardness variation',
    'Hydraulic_Press':     'Press-fit force consistency and shaft straightness',
    'Cylindrical_Grinder': 'Bearing seat finish h6/g6 tolerance (±0.008 mm)',
}

# ── UI Labels & Strategic Data ──────────────────────────────────────────────
CELL_LABELS = {
    'RUN':            '▶ RUN',
    'MAINT':          '🔧 MAINT',
    'DEFER-Cost':     '💰 DEFER',
    'STOP':           '🛑 STOP',
    'OUTSIDE_SHIFT':  '—',
}

MONTH_NAMES = {
    1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun',
    7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'
}

MONTHLY_ENERGY_COST_2023 = {
    1: 189905, 2: 174371, 3: 200357, 4: 178672, 5: 208118, 6: 197764,
    7: 197020, 8: 208251, 9: 190970, 10: 192433, 11: 191640, 12: 190744
}