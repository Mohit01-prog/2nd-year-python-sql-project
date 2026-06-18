import logging
import sys

# Ensure stdout and stderr support UTF-8 characters on Windows command line
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

from database.connection import init_db, SessionLocal
from database.models import WeatherObservation, ExtremeEvent
from pipeline.ingestion import fetch_weather_data, geocode_city, fetch_historical_weather_data
from pipeline.transformation import transform_api_data
from pipeline.analytics import detect_extreme_events

# Ensure logging is capturing information to both console and a log file
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/pipeline.log"),
        logging.StreamHandler()
    ]
)

def select_cities():
    print("\n" + "="*50)
    print(" WEATHER DATA INGESTION CONFIGURATOR ")
    print("="*50)
    
    selected_locations = []
    while True:
        try:
            city_input = input("\nEnter the name of a city: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nIngestion configurator cancelled.")
            break
            
        if not city_input:
            print("City name cannot be empty. Please enter a valid city name.")
            continue
            
        resolved = geocode_city(city_input)
        if resolved:
            try:
                hist_choice = input(f"Do you want to fetch historical weather data for {resolved['name']}? (y/n): ").strip().lower()
            except (KeyboardInterrupt, EOFError):
                hist_choice = "n"
                
            if hist_choice in ('y', 'yes'):
                try:
                    years_input = input("How many years of history to fetch? (default: 1, max: 10): ").strip()
                    years = int(years_input) if years_input.isdigit() else 1
                    if years < 1: years = 1
                    if years > 10: years = 10
                except (KeyboardInterrupt, EOFError, ValueError):
                    years = 1
                resolved['historical_years'] = years
                print(f"Added {resolved['name']} to list (with {years} year(s) of historical data).")
            else:
                resolved['historical_years'] = None
                print(f"Added {resolved['name']} to list (forecast only).")
                
            selected_locations.append(resolved)
        else:
            print(f"Could not resolve coordinate details for city: '{city_input}'. Please check spelling.")
            
        # Ask if they want to fetch more cities
        try:
            more = input("Do you want to add data for another city? (y/n): ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            break
            
        if more not in ('y', 'yes'):
            break
            
    return selected_locations

def query_weather_cli():
    print("\n" + "="*50)
    print(" WEATHER METRIC QUERY TOOL (CLI) ")
    print("="*50)
    
    db_session = SessionLocal()
    try:
        from sqlalchemy import func
        cities = db_session.query(WeatherObservation.location_name).distinct().all()
        cities = [c[0] for c in cities]
        if not cities:
            print("No weather observations found in the database. Please ingest some data first.")
            return
            
        while True:
            try:
                run_query = input("\nDo you want to query weather data for a specific time and city? (y/n): ").strip().lower()
            except (KeyboardInterrupt, EOFError):
                break
            if run_query not in ('y', 'yes'):
                break
                
            print(f"Available cities in database: {', '.join(cities)}")
            try:
                city_name = input("Enter City Name: ").strip()
            except (KeyboardInterrupt, EOFError):
                break
                
            matched_city = None
            for c in cities:
                if c.lower() == city_name.lower():
                    matched_city = c
                    break
            
            if not matched_city:
                print(f"Error: City '{city_name}' is not in the database.")
                continue
                
            time_range = db_session.query(
                func.min(WeatherObservation.timestamp),
                func.max(WeatherObservation.timestamp)
            ).filter(WeatherObservation.location_name == matched_city).first()
            min_time, max_time = time_range if time_range is not None else (None, None)
            
            print(f"Available time range for {matched_city}: {min_time} to {max_time}")
            
            try:
                time_str = input("Enter time (YYYY-MM-DD HH:MM, e.g. 2026-06-18 12:00): ").strip()
            except (KeyboardInterrupt, EOFError):
                break
                
            try:
                import pandas as pd
                query_dt = pd.to_datetime(time_str)
            except Exception:
                print("Error: Invalid datetime format. Please use YYYY-MM-DD HH:MM.")
                continue
                
            obs = db_session.query(WeatherObservation).filter(
                WeatherObservation.location_name == matched_city,
                WeatherObservation.timestamp == query_dt
            ).order_by(WeatherObservation.id.desc()).first()
            
            if obs:
                temp_str = f"{obs.temperature_c:.1f} °C" if obs.temperature_c is not None else "N/A"
                wind_str = f"{obs.wind_speed_kmh:.1f} km/h" if obs.wind_speed_kmh is not None else "N/A"
                hum_str = f"{obs.humidity:.1f} %" if obs.humidity is not None else "N/A"
                precip_str = f"{obs.precipitation_mm:.1f} mm" if obs.precipitation_mm is not None else "N/A"
                
                print(f"\nWeather for {matched_city} at {obs.timestamp}:")
                print(f"   Temperature:  {temp_str}")
                print(f"   Wind Speed:   {wind_str}")
                print(f"   Humidity:     {hum_str}")
                print(f"   Precipitation: {precip_str}")
            else:
                all_obs = db_session.query(WeatherObservation).filter(
                    WeatherObservation.location_name == matched_city
                ).all()
                if all_obs:
                    closest_obs = min(all_obs, key=lambda o: (abs(o.timestamp - query_dt.to_pydatetime()), -o.id))
                    
                    c_temp_str = f"{closest_obs.temperature_c:.1f} °C" if closest_obs.temperature_c is not None else "N/A"
                    c_wind_str = f"{closest_obs.wind_speed_kmh:.1f} km/h" if closest_obs.wind_speed_kmh is not None else "N/A"
                    c_hum_str = f"{closest_obs.humidity:.1f} %" if closest_obs.humidity is not None else "N/A"
                    c_precip_str = f"{closest_obs.precipitation_mm:.1f} mm" if closest_obs.precipitation_mm is not None else "N/A"
                    
                    print(f"\nNo exact match found. Showing closest available weather at {closest_obs.timestamp}:")
                    print(f"   Temperature:  {c_temp_str}")
                    print(f"   Wind Speed:   {c_wind_str}")
                    print(f"   Humidity:     {c_hum_str}")
                    print(f"   Precipitation: {c_precip_str}")
                else:
                    print(f"Error: No records found for {matched_city} in database.")
                    
    except Exception as e:
        print(f"Query error: {e}")
    finally:
        db_session.close()

def run_pipeline():
    logging.info("Starting Advanced Global Weather Analytics Pipeline...")
    
    # Initialize database tables and columns if they don't exist yet
    init_db()
    
    target_locations = select_cities()
    
    db_session = SessionLocal()
    try:
        for loc in target_locations:
            logging.info(f"--- Processing Region: {loc['name']} ---")
            
            # Step 1: Ingestion Layer (API Fetch)
            datasets = []
            
            # 1a. Check for historical data request
            hist_years = loc.get('historical_years')
            if hist_years:
                import datetime
                end_date = datetime.date.today() - datetime.timedelta(days=2)
                start_date = end_date - datetime.timedelta(days=hist_years * 365)
                
                raw_hist_data = fetch_historical_weather_data(
                    loc['lat'], loc['lon'], loc['name'],
                    start_date.strftime("%Y-%m-%d"),
                    end_date.strftime("%Y-%m-%d")
                )
                if raw_hist_data:
                    datasets.append((raw_hist_data, True))
            
            # 1b. Standard Forecast data
            raw_data = fetch_weather_data(loc['lat'], loc['lon'], loc['name'])
            if raw_data:
                datasets.append((raw_data, False))
                
            if not datasets:
                continue
                
            for raw_json, is_hist in datasets:
                # Step 2: Transformation Layer (Pandas Cleaning)
                df_clean = transform_api_data(raw_json, loc['name'])
                if df_clean is None or df_clean.empty:
                    continue
                    
                # Step 3: Analytics Engine (NumPy Statistical Flagging)
                anomalies = detect_extreme_events(df_clean, z_threshold=2.0)
                
                # Step 4: Storage Layer (SQLAlchemy Bulk Insertions)
                ingest_type = "historical" if is_hist else "forecast"
                logging.info(f"Storing cleaned {ingest_type} records to database...")
                for _, row in df_clean.iterrows():
                    observation = WeatherObservation(
                        location_name=row['location_name'],
                        timestamp=row['timestamp'].to_pydatetime(),
                        temperature_c=row['temperature_c'],
                        precipitation_mm=row['precipitation_mm'],
                        wind_speed_kmh=row['wind_speed_kmh'],
                        humidity=row['humidity']
                    )
                    db_session.add(observation)
                    
                for event in anomalies:
                    extreme_record = ExtremeEvent(
                        event_type=f"{event['event_type']} ({ingest_type.capitalize()})",
                        start_date=event['start_date'].to_pydatetime(),
                        severity_z_score=event['severity_z_score']
                    )
                    db_session.add(extreme_record)
                
        # Commit all changes securely to the database
        db_session.commit()
        logging.info("Pipeline execution completed successfully! All records saved.")
        
    except Exception as e:
        db_session.rollback()
        logging.error(f"Critical Pipeline Failure! Transaction rolled back. Error: {e}")
    finally:
        db_session.close()
        logging.info("Database connection safely closed.")
    
    # Launch query interface
    query_weather_cli()

if __name__ == "__main__":
    run_pipeline()