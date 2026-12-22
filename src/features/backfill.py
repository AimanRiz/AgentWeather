import os
import pandas as pd
import requests

from src.features.build_features import build_features

LAT = 24.86
LON = 67.01
PAST_DAYS = 90  # how many days of history to download

# The 9 things we want to forecast
TARGET_COLUMNS = [
    "aqi",
    "temp",
    "precip_mm",
    "rain_prob",
    "humidity",
    "uv_index",
    "wind_speed",
    "wind_dir_sin",
    "wind_dir_cos",
]


def get_weather_history():
    """Old weather: temperature, humidity, pressure, wind, rain, UV."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": (
            "temperature_2m,relative_humidity_2m,surface_pressure,"
            "wind_speed_10m,wind_direction_10m,precipitation,"
            "precipitation_probability,uv_index"
        ),
        "wind_speed_unit": "ms",  # metres per second, same as OpenWeather
        "past_days": PAST_DAYS,
        "forecast_days": 1,
        "timezone": "UTC",
    }
    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    df = pd.DataFrame(response.json()["hourly"])
    return df.rename(
        columns={
            "temperature_2m": "temp",
            "relative_humidity_2m": "humidity",
            "surface_pressure": "pressure",
            "wind_speed_10m": "wind_speed",
            "wind_direction_10m": "wind_deg",
            "precipitation": "precip_mm",
            "precipitation_probability": "rain_prob",
        }
    )


def get_air_quality_history():
    """Old air quality: AQI and PM2.5."""
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": "pm2_5,us_aqi",
        "past_days": PAST_DAYS,
        "forecast_days": 1,
        "timezone": "UTC",
    }
    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    df = pd.DataFrame(response.json()["hourly"])
    return df.rename(columns={"pm2_5": "pm25", "us_aqi": "aqi"})


def build_history():
    weather = get_weather_history()
    air = get_air_quality_history()

    # Mixing the two tables: one row per hour
    df = weather.merge(air, on="time", how="left")
    df["timestamp"] = pd.to_datetime(df["time"], utc=True)
    df = df.drop(columns=["time"])

    # Removing hours that are still in the future
    now = pd.Timestamp.now(tz="UTC").floor("h")
    df = df[df["timestamp"] <= now].reset_index(drop=True)

    # If the old data has no rain chance, we use 100 when it rained and 0 when it did not
    if df["rain_prob"].isna().all():
        df["rain_prob"] = (df["precip_mm"] > 0).astype(int) * 100
        print("NOTE: rain chance was missing, so it was set from rain amount.")

    # Same column order as the live row
    df = df[
        [
            "timestamp", "temp", "humidity", "pressure", "wind_speed", "wind_deg",
            "uv_index", "precip_mm", "rain_prob", "aqi", "pm25",
        ]
    ]
    return df


def add_targets(df):
    """Answer columns: the value 24 hours in the future."""
    df = df.sort_values("timestamp").reset_index(drop=True)
    for col in TARGET_COLUMNS:
        df[f"target_{col}"] = df[col].shift(-24)
    return df


if __name__ == "__main__":
    raw = build_history()
    print("Raw rows downloaded:", len(raw))
    print("Missing values before filling:")
    print(raw.isna().sum()[raw.isna().sum() > 0])

    features = build_features(raw)  # the same code as the live pipeline
    features = add_targets(features)

    os.makedirs("data", exist_ok=True)
    raw.to_csv("data/raw_history.csv", index=False)
    features.to_csv("data/backfill_features.csv", index=False)

    with_answers = features["target_temp"].notna().sum()
    print("Feature rows:", len(features))
    print("Rows WITH answers (for training):", with_answers)
    print("Rows WITHOUT answers (forecasting only):", len(features) - with_answers)
    print("From:", features["timestamp"].min())
    print("To:  ", features["timestamp"].max())
    print(features.tail(3).T)