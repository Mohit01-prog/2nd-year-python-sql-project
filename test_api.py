import requests
import json

# Testing with coordinates for Tokyo
url = "https://api.open-meteo.com/v1/forecast"
params = {
    "latitude": 35.6895,
    "longitude": 139.6917,
    "hourly": "temperature_2m,precipitation",
    "timezone": "Asia/Tokyo"
}

print("Pinging Open-Meteo API...")
response = requests.get(url, params=params)

if response.status_code == 200:
    data = response.json()
    # Print just the first 5 hours of data to see the structure
    print("\nAPI Connection Successful! Here is a sample of the hourly data:")
    print(json.dumps(data['hourly'], indent=2)[:500] + "\n... [Truncated]")
else:
    print(f"Failed! Status code: {response.status_code}")