import requests
import logging

def geocode_city(city_name):
    """
    Resolves a city name to latitude and longitude using Open-Meteo Geocoding API.
    """
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {
        "name": city_name,
        "count": 1,
        "language": "en",
        "format": "json"
    }
    
    logging.info(f"Resolving coordinates for city: {city_name}...")
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if "results" in data and len(data["results"]) > 0:
            result = data["results"][0]
            resolved = {
                "name": result["name"],
                "lat": result["latitude"],
                "lon": result["longitude"]
            }
            logging.info(f"Resolved {city_name} to {resolved['name']} (Lat: {resolved['lat']}, Lon: {resolved['lon']})")
            return resolved
        else:
            logging.warning(f"No results found for city: {city_name}")
            return None
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to geocode city {city_name}. Reason: {e}")
        return None

def fetch_weather_data(lat, lon, location_name):
    """
    Reaches out to the Open-Meteo API to grab hourly weather data.
    Includes error handling for network drops or timeouts.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,precipitation,wind_speed_10m,relative_humidity_2m",
        "timezone": "auto"
    }
    
    logging.info(f"Initiating API request for {location_name}...")
    
    try:
        # The timeout parameter is a best practice so our pipeline doesn't hang forever!
        response = requests.get(url, params=params, timeout=10)
        
        # This will automatically trigger an exception if the API returns a 404 or 500 error
        response.raise_for_status() 
        
        logging.info(f"Data successfully extracted for {location_name}")
        return response.json()
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Pipeline Failed to fetch data for {location_name}. Reason: {e}")
        return None

def fetch_historical_weather_data(lat, lon, location_name, start_date, end_date):
    """
    Reaches out to the Open-Meteo Archive API to grab historical hourly weather data.
    Includes error handling for network drops or timeouts.
    """
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "temperature_2m,precipitation,wind_speed_10m,relative_humidity_2m",
        "timezone": "auto"
    }
    
    logging.info(f"Initiating historical API request for {location_name} from {start_date} to {end_date}...")
    
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status() 
        
        logging.info(f"Historical data successfully extracted for {location_name}")
        return response.json()
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Pipeline Failed to fetch historical data for {location_name}. Reason: {e}")
        return None