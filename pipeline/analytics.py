import numpy as np
import logging

def detect_extreme_events(df, z_threshold=2.0):
    """
    Uses vectorized NumPy math and Pandas operations to identify climate anomalies.
    Returns a dataframe of isolated extreme weather incidents.
    """
    if df is None or df.empty:
        return []
    
    extreme_records = []
    
    # Let's assess Temperature Anomaly using Z-Scores
    # Day 10 & 14 Skill: Use rolling window calculations to establish localized baseline
    # We'll use a 24-hour window here for illustration
    rolling_mean = df['temperature_c'].rolling(window=24, min_periods=1).mean()
    rolling_std = df['temperature_c'].rolling(window=24, min_periods=1).std()
    
    # Avoid dividing by zero if standard deviation is perfectly stable
    rolling_std = rolling_std.replace(0, 0.1)
    
    # Day 9 & 10 Skill: Vectorized NumPy equation: Z = (X - Mean) / Std
    z_scores = (df['temperature_c'].to_numpy() - rolling_mean.to_numpy()) / rolling_std.to_numpy()
    
    # Find records where temperature is wildly above normal
    heatwave_indices = np.where(z_scores > z_threshold)[0]
    
    for idx in heatwave_indices:
        # Pull data out safely using .iloc[] (Day 11 skill)
        row = df.iloc[idx]
        extreme_records.append({
            'event_type': 'Heatwave Anomaly',
            'start_date': row['timestamp'],
            'severity_z_score': float(z_scores[idx])
        })
        
    # Let's assess Extreme Precipitation using Percentiles (Day 9 skill)
    precip_array = df['precipitation_mm'].to_numpy()
    if np.max(precip_array) > 0:
        # Calculate the 95th percentile baseline for precipitation
        p95 = np.percentile(precip_array, 95)
        
        # If any single hour is above the 95th percentile and has actual rain, flag it
        flood_indices = np.where((precip_array > p95) & (precip_array > 5.0))[0]
        
        for idx in flood_indices:
            row = df.iloc[idx]
            extreme_records.append({
                'event_type': 'Extreme Precipitation',
                'start_date': row['timestamp'],
                'severity_z_score': float(precip_array[idx] / (p95 if p95 > 0 else 1.0))
            })
            
    logging.info(f"Detected {len(extreme_records)} extreme events/anomalies in timeline.")
    return extreme_records