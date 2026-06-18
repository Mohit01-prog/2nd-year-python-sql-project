import pandas as pd
from sqlalchemy import create_engine

def generate_report():
    print("\n" + "="*50)
    print(" EXTREME WEATHER EVENTS REPORT ")
    print("="*50 + "\n")

    # Connect to your local database
    engine = create_engine("sqlite:///weather_pipeline.db")

    # Day 17 & 18 Skill: SQL Joins and Filtering
    # We join extreme_events with weather_observations using the timestamp 
    # so we can see the exact temperature/rain that triggered the alarm.
    sql_query = """
        SELECT 
            e.event_type AS "Event",
            w.location_name AS "Location",
            e.start_date AS "Timestamp",
            ROUND(e.severity_z_score, 2) AS "Z-Score (Severity)",
            w.temperature_c AS "Temp (°C)",
            w.precipitation_mm AS "Rain (mm)"
        FROM extreme_events e
        JOIN weather_observations w 
          ON e.start_date = w.timestamp 
          -- Grouping by event and location just in case timestamps slightly overlap
        GROUP BY e.event_type, w.location_name, e.start_date
        ORDER BY e.severity_z_score DESC;
    """

    try:
        # Day 11 Skill: Reading SQL directly into a DataFrame
        df_report = pd.read_sql(sql_query, engine)
        
        if df_report.empty:
            print("All quiet on the global front. No extreme events detected in the current window.")
        else:
            print(f"ALERT: Detected {len(df_report)} extreme anomalies!\n")
            # Print the dataframe nicely formatted without the index numbers
            print(df_report.to_string(index=False))
            
    except Exception as e:
        print(f"Failed to generate report: {e}")

if __name__ == "__main__":
    generate_report()