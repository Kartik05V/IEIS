# =============================================================================
# dashboard/tab1_overview.py
# Tactical Floor Status & Real-Time Quality Risk (DSP Driven)
# =============================================================================

import streamlit as st
import pandas as pd
from utils.constants import MACHINES, MACHINE_DISPLAY_NAMES, DEFECT_PROBABILITY, ML_ENGINE_NAME
from utils.helpers import impute_vib_features, zone_badge_html, ML_MODELS
from utils.dsp import synthesize_waveform, extract_rolling_features

def render_tab1():
    st.header("Tactical Floor Status")
    st.markdown(f"Real-time digital signal processing & ML condition monitoring via **{ML_ENGINE_NAME}**.")

    st.subheader("Asset Health & AI Risk Overview")
    cols = st.columns(len(MACHINES))
    
    alert_machines = []

    for idx, m in enumerate(MACHINES):
        slider_input = st.session_state['vib_rms_inputs'][m]
        
        # ── DSP PIPELINE ──
        # Convert slider input to physical severity (gamma) parameter
        severity_gamma = min(slider_input / 0.5, 1.0)
        
        # Synthesize raw waveform and extract true mathematical moments
        signal = synthesize_waveform(severity_gamma)
        extracted_features = extract_rolling_features(signal)
        
        dsp_rms = extracted_features['Vib_RMS']
        zone = impute_vib_features(m, dsp_rms)['zone']
        iso_risk_pct = DEFECT_PROBABILITY[m][zone] * 100
        
        # ── ML PREDICTION ──
        ml_risk_pct = 0.0
        ai_alert = False
        model_data = ML_MODELS.get(m)
        
        if model_data and model_data.get('model'):
            features = pd.DataFrame({
                'Vib_RMS': [dsp_rms],
                'Vib_Kurtosis': [extracted_features['Vib_Kurtosis']],
                'Vib_CrestFactor': [extracted_features['Vib_CrestFactor']],
                'cum_hours': [8] # Assume mid-shift analysis
            })
            
            prob = model_data['model'].predict_proba(features)[:, 1][0]
            ml_risk_pct = prob * 100
            
            # Check against the custom safety threshold
            if prob >= model_data['threshold']:
                ai_alert = True
                zone = 'D' # AI dynamically overrides visual zone
        
        with cols[idx]:
            # Display the true DSP-extracted RMS
            st.metric(MACHINE_DISPLAY_NAMES[m], f"{dsp_rms:.2f} mm/s")
            st.markdown(zone_badge_html(zone), unsafe_allow_html=True)
            
            if model_data:
                risk_color = "red" if ai_alert else "green"
                st.markdown(f"**AI Failure Risk:** <span style='color:{risk_color}'>{ml_risk_pct:.1f}%</span>", unsafe_allow_html=True)
                # Show DSP Proof in UI
                st.caption(f"DSP Kurtosis: {extracted_features['Vib_Kurtosis']:.2f}")
            else:
                st.write(f"**Standard Risk:** {iso_risk_pct:.1f}%")
                
        if ai_alert or zone in ['C', 'D']:
            alert_machines.append(MACHINE_DISPLAY_NAMES[m])

    st.markdown("---")
    
    if alert_machines:
        st.error(f"🚨 **CRITICAL AI ALERT:** The XGBoost Engine has detected elevated failure signatures on: **{', '.join(alert_machines)}**.")
    else:
        st.success("✅ All assets are currently operating safely below the ML failure threshold.")