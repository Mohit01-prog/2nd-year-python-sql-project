import pandas as pd
import logging

def transform_api_data(raw_json, location_name):
    """
    Parses the raw JSON payload from Open-Meteo, converts lists into 
    a structured Pandas DataFrame, and applies interpolation for missing entries.
    """
    if not raw_json or 'hourly' not in raw_json:
        logging.warning(f"No hourly data found to transform for {location_name}")
        return None
    
    try:
        hourly_data = raw_json['hourly']
        df = pd.DataFrame(hourly_data)
        
        df['time'] = pd.to_datetime(df['time'])
        
        df = df.rename(columns={
            'time': 'timestamp',
            'temperature_2m': 'temperature_c',
            'precipitation': 'precipitation_mm',
            'wind_speed_10m': 'wind_speed_kmh',
            'relative_humidity_2m': 'humidity'
        })
        
        # FIX: Isolate only the numeric columns for mathematical interpolation
        numeric_cols = ['temperature_c', 'precipitation_mm', 'wind_speed_kmh', 'humidity']
        df[numeric_cols] = df[numeric_cols].interpolate(method='linear')
        
        # Add the string identifier column safely after interpolation is done
        df['location_name'] = location_name
        
        logging.info(f"Transformed {len(df)} rows of data for {location_name}")
        return df
        
    except Exception as e:
        logging.error(f"Transformation engine crashed for {location_name}: {e}")
        return None