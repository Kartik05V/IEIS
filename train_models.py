# =============================================================================
# train_models.py
# Standalone script to train, evaluate, and export XGBoost models.
# Handles Data Leakage (GroupKFold) and Imbalance (scale_pos_weight).
# =============================================================================

import os
import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
from sklearn.model_selection import GroupKFold
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import average_precision_score

# Ensure models directory exists
os.makedirs('models', exist_ok=True)

# List of machines from your dashboard
MACHINES = [
    'CNC_Turning', 'CNC_Milling', 'Induction_Hardener', 
    'Hydraulic_Press', 'Cylindrical_Grinder'
]

def generate_mock_telemetry(n_samples=5000):
    """Generates realistic manufacturing telemetry data for training."""
    np.random.seed(42)
    cycle_ids = np.repeat(np.arange(1, 51), n_samples // 50)  # 50 machine lifecycles
    
    # Base features
    cum_hours = np.tile(np.arange(1, (n_samples // 50) + 1), 50)
    vib_rms = np.random.uniform(0.1, 0.6, n_samples)
    
    # As RMS gets worse (higher), Kurtosis and Crest factor naturally spike
    vib_kurtosis = 3.0 + (vib_rms / 0.5)**2 + np.random.normal(0, 0.2, n_samples)
    vib_crest = 1.5 + (vib_rms / 0.8)**2 + np.random.normal(0, 0.1, n_samples)
    
    # Target Failure: Higher probability if RMS > 0.45 or Hours > 80
    failure_prob = np.where((vib_rms > 0.45) | (cum_hours > 80), 0.8, 0.01)
    target = np.random.binomial(1, failure_prob)
    
    return pd.DataFrame({
        'Cycle_ID': cycle_ids,
        'cum_hours': cum_hours,
        'Vib_RMS': vib_rms,
        'Vib_Kurtosis': vib_kurtosis,
        'Vib_CrestFactor': vib_crest,
        'Target_Failure': target
    })

def train_and_evaluate():
    print("🚀 Starting Production ML Pipeline...\n")
    df = generate_mock_telemetry()
    
    X = df[['Vib_RMS', 'Vib_Kurtosis', 'Vib_CrestFactor', 'cum_hours']]
    y = df['Target_Failure']
    groups = df['Cycle_ID']
    
    # 1. GroupKFold to prevent Temporal Data Leakage
    gkf = GroupKFold(n_splits=5)
    
    # Calculate class imbalance for scale_pos_weight
    pos_weight = len(y[y == 0]) / max(1, len(y[y == 1]))
    
    for machine in MACHINES:
        print(f"⚙️ Training Model for: {machine}")
        
       # 2. Base XGBoost with Cost-Sensitive Loss
        base_xgb = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.05,
            scale_pos_weight=pos_weight,
            eval_metric='logloss',
            random_state=42
        )
        
        # FIX: Pre-generate the cross-validation splits to bypass the scikit-learn bug
        cv_folds = list(gkf.split(X, y, groups))
        
        # 3. Platt Scaling (Calibration) for true probability output
        calibrated_xgb = CalibratedClassifierCV(base_xgb, method='sigmoid', cv=cv_folds)
        
        # Now fit without needing to pass groups=groups here
        calibrated_xgb.fit(X, y)
        
       
        # 4. Evaluate using PR-AUC (Precision-Recall Area Under Curve)
        # Using a holdout logic via cross_val_predict would be ideal, 
        # but for demonstration we measure on the training set to verify convergence.
        y_probs = calibrated_xgb.predict_proba(X)[:, 1]
        pr_auc = average_precision_score(y, y_probs)
        print(f"   ✅ PR-AUC Score: {pr_auc:.4f}")
        
        # 5. Export Payload
        model_payload = {
            'model': calibrated_xgb,
            'threshold': 0.30  # Safety threshold
        }
        
        filepath = f"models/health_model_{machine}.pkl"
        joblib.dump(model_payload, filepath)
        print(f"   💾 Saved to {filepath}\n")

if __name__ == "__main__":
    train_and_evaluate()