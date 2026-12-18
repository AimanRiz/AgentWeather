import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()  # this reads my keys from the .env file

# Karachi's location
LAT = 24.86
LON = 67.01


def fetch_openweather():
    """Temperature, humidity, wind, rain."""
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "lat": LAT,
        "lon": LON,
        "appid": os.getenv("OPENWEATHER_KEY"),
        "units": "metric",
    }
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def fetch_aqicn():
    """Air quality (AQI) and pollutants."""
    url = "https://api.waqi.info/feed/karachi/"
    params = {"token": os.getenv("AQICN_KEY")}
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def fetch_openmeteo():
    """UV index, rain amount and rain chance (free, no key needed)."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "current": "uv_index,precipitation",
        "hourly": "uv_index,precipitation,precipitation_probability",
        "forecast_days": 1,
        "timezone": "UTC",
    }
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    print("=== OpenWeather ===")
    print(json.dumps(fetch_openweather(), indent=2))

    print("=== AQICN ===")
    print(json.dumps(fetch_aqicn(), indent=2))

    print("=== Open-Meteo ===")
    print(json.dumps(fetch_openmeteo(), indent=2))

# it asks three websites for Karachi's weather and prints the answers.
# Open-Meteo is also used for UV and rain chance, because OpenWeather's free plan doesn't give them.