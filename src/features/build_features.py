import numpy as np
import pandas as pd

from src.features.fetch import fetch_openweather, fetch_aqicn, fetch_openmeteo


def build_raw_row():
    """Ask the 3 websites and mix the answers into ONE row (one timestamp)."""
    ow = fetch_openweather()
    aq = fetch_aqicn()["data"]
    om = fetch_openmeteo()

    # The current hour on the world clock (UTC)
    now = pd.Timestamp.now(tz="UTC").floor("h")
    hour_text = now.strftime("%Y-%m-%dT%H:00")

    # Finding this hour inside Open-Meteo's list of hours
    times = om["hourly"]["time"]
    uv = rain_prob = precip_om = None
    if hour_text in times:
        i = times.index(hour_text)
        uv = om["hourly"]["uv_index"][i]
        rain_prob = om["hourly"]["precipitation_probability"][i]
        precip_om = om["hourly"]["precipitation"][i]

    # Rain from OpenWeather only exists when it is raining
    precip_ow = ow.get("rain", {}).get("1h", 0)
    precip = precip_om if precip_om is not None else precip_ow

    iaqi = aq.get("iaqi", {})

    def pollutant(name):
        return iaqi.get(name, {}).get("v")

    row = {
        "timestamp": now,
        # OpenWeather
        "temp": ow["main"]["temp"],
        "humidity": ow["main"]["humidity"],
        "pressure": ow["main"]["pressure"],
        "wind_speed": ow["wind"]["speed"],
        "wind_deg": ow["wind"].get("deg"),
        # Open-Meteo
        "uv_index": uv,
        "precip_mm": precip,
        "rain_prob": rain_prob,
        # AQICN (the Karachi US Consulate station only reports PM2.5)
        "aqi": aq.get("aqi"),
        "pm25": pollutant("pm25"),
    }
    return pd.DataFrame([row])


def impute(df):
    """Fill missing values: copy the last value (up to 6 hours), then use the median, then 0."""
    df = df.sort_values("timestamp").reset_index(drop=True)

    # Making sure every column except the timestamp is a number (None becomes NaN)
    for col in df.columns:
        if col != "timestamp":
            df[col] = pd.to_numeric(df[col], errors="coerce")

    number_columns = df.select_dtypes(include="number").columns
    df[number_columns] = df[number_columns].ffill(limit=6)
    df[number_columns] = df[number_columns].fillna(df[number_columns].median())
    df[number_columns] = df[number_columns].fillna(0)
    return df


def add_time_features(df):
    """Hour, day, month, plus wind direction as sin and cos."""
    df = df.copy()
    df["hour"] = df["timestamp"].dt.hour
    df["day"] = df["timestamp"].dt.day
    df["month"] = df["timestamp"].dt.month
    df["day_of_week"] = df["timestamp"].dt.dayofweek

    # Wind direction is an angle (359 and 1 are almost the same), so we use sin and cos
    radians = np.radians(df["wind_deg"])
    df["wind_dir_sin"] = np.sin(radians)
    df["wind_dir_cos"] = np.cos(radians)
    return df


def add_derived_features(df):
    """Rate of change and rolling averages. Needs rows sorted by time."""
    df = df.sort_values("timestamp").reset_index(drop=True)
    for col in ["temp", "humidity", "pressure", "wind_speed", "aqi", "pm25"]:
        df[f"{col}_change_1h"] = df[col].diff().fillna(0)
        df[f"{col}_roll6"] = df[col].rolling(6, min_periods=1).mean()
    return df


def build_features(df):
    """The same steps for live data and for old data."""
    df = impute(df)
    df = add_time_features(df)
    df = add_derived_features(df)
    return df


if __name__ == "__main__":
    raw = build_raw_row()
    print("=== RAW ROW ===")
    print(raw.T)

    features = build_features(raw)
    print("=== FEATURES ===")
    print(features.T)