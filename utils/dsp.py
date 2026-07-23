# =============================================================================
# utils/dsp.py
# Production-Grade Digital Signal Processing (DSP) Pipeline
# =============================================================================

import numpy as np
from scipy.stats import kurtosis

def synthesize_waveform(severity_gamma, fs=10000, duration=1.0):
    """
    Synthesizes a 1-second raw accelerometer vibration signal.
    
    Parameters:
    - severity_gamma (float): Physical degradation severity (0.0 to 1.0).
    - fs (int): Sampling frequency in Hz (default 10kHz).
    - duration (float): Duration in seconds.
    
    Returns:
    - numpy array: Raw time-domain vibration signal x(t).
    """
    t = np.linspace(0, duration, int(fs * duration), endpoint=False)
    
    # 1. Rotational Baseline (e.g., 30 Hz = 1800 RPM shaft rotation)
    base_signal = 0.05 * np.sin(2 * np.pi * 30 * t)
    
    # 2. Additive White Gaussian Noise (AWGN) - True sensor background noise
    # Note: This is physically modeled noise, not UI bluffing.
    noise = np.random.normal(0, 0.02, size=t.shape)
    
    # 3. High-frequency impact transients (e.g., Inner Race Bearing Fault at 120 Hz)
    # The amplitude of the impacts scales with physical severity_gamma
    impact_freq = 120
    # Exponential decay simulates the "ringing" of the metal after an impact
    impacts = (severity_gamma * 0.9) * np.sin(2 * np.pi * 2000 * t) * np.exp(-100 * (t % (1 / impact_freq)))
    
    # Combine signals
    raw_signal = base_signal + noise + impacts
    return raw_signal

def extract_rolling_features(signal):
    """
    Extracts statistical moments from the raw waveform array.
    """
    # Root Mean Square (Overall energy)
    rms = np.sqrt(np.mean(signal**2))
    
    # Pearson's Kurtosis (Peakedness / Impact severity)
    # A healthy Gaussian signal has a kurtosis of 3.0
    kurt = kurtosis(signal, fisher=False) 
    
    # Crest Factor (Peak-to-RMS ratio)
    crest_factor = np.max(np.abs(signal)) / rms if rms > 0 else 1.0
    
    return {
        'Vib_RMS': rms,
        'Vib_Kurtosis': kurt,
        'Vib_CrestFactor': crest_factor
    }