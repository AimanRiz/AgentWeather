import os

import hopsworks
import pandas as pd
from dotenv import load_dotenv

import src.features.backfill as backfill
from src.features.build_features import build_features
from src.features.fetch import fetch_openweather, fetch_aqicn
from src.features.upload_backfill import prepare  # adds the ts column

# Read the keys from the .env file (on GitHub they come from secrets)
load_dotenv()

PROJECT_NAME = "agentweather_aimanrizwan"

# Download 3 days so the older rows can get their real targets
PAST_DAYS = 5

# Send the newest 48 feature rows each hour. Rows from 24-48 hours ago now
# have targets, and re-sending an hour just updates it, so missed runs repair themselves.
HOURS_TO_INSERT = 120

# These columns are whole numbers in Hopsworks, so we must send whole numbers
WHOLE_NUMBER_COLUMNS = [
    "humidity", "wind_deg", "rain_prob", "aqi",
    "hour", "day", "month", "day_of_week", "ts",
]


def to_number(value):
    """Turn a value into a float. Anything odd (None, '-') becomes NaN."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def get_extra_sources():
    """Current values from OpenWeather and the AQICN station, kept as separate columns."""
    nan = float("nan")
    extra = {
        "ow_temp": nan, "ow_humidity": nan, "ow_wind_speed": nan,
        "aqicn_aqi": nan, "aqicn_pm25": nan,
    }

    # If a website is down we leave its cells empty and carry on.
    # Only the error type is printed.
    try:
        ow = fetch_openweather()
        extra["ow_temp"] = to_number(ow["main"]["temp"])
        extra["ow_humidity"] = to_number(ow["main"]["humidity"])
        extra["ow_wind_speed"] = to_number(ow["wind"]["speed"])
    except Exception as error:
        print("OpenWeather failed, leaving empty:", type(error).__name__)

    try:
        aq = fetch_aqicn()["data"]
        extra["aqicn_aqi"] = to_number(aq.get("aqi"))
        extra["aqicn_pm25"] = to_number(aq.get("iaqi", {}).get("pm25", {}).get("v"))
    except Exception as error:
        print("AQICN failed, leaving empty:", type(error).__name__)

    return extra


def match_table(df, feature_group):
    """Give the data the same columns and number types the Hopsworks table has."""
    names = [f.name for f in feature_group.features]
    df = df.reindex(columns=names)  # missing columns become empty
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True).dt.as_unit("us")

    for col in names:
        if col == "timestamp":
            continue
        if col in WHOLE_NUMBER_COLUMNS and df[col].notna().all():
            df[col] = df[col].round().astype("int64")
        elif col not in WHOLE_NUMBER_COLUMNS:
            df[col] = df[col].astype("float64")
    return df


if __name__ == "__main__":
    # Reuse the backfill code for the last few days.
    # Same code for old and live data keeps the columns and units identical.
    backfill.PAST_DAYS = PAST_DAYS
    history = backfill.build_history()
    features = backfill.add_targets(build_features(history))

    # Newest raw row (copy the last value if the newest hour has a gap),
    # plus the extra values from the other two websites
    latest_raw = prepare(history.ffill().tail(1))
    for col, value in get_extra_sources().items():
        latest_raw[col] = value

    # Newest feature rows. The newest 24 have no targets yet (the future hasn't happened)
    recent_features = prepare(features.tail(HOURS_TO_INSERT))

    # Log in to Hopsworks and open the two tables made by upload_backfill.py
    project = hopsworks.login(
        project=PROJECT_NAME,
        api_key_value=os.getenv("HOPSWORKS_KEY"),
    )
    fs = project.get_feature_store()
    raw_fg = fs.get_feature_group("raw_observations", version=1)
    features_fg = fs.get_feature_group("weather_features", version=1)

    raw_fg.insert(match_table(latest_raw, raw_fg))
    features_fg.insert(match_table(recent_features, features_fg))

    print("Newest hour saved:", latest_raw["timestamp"].iloc[0])
    print("Feature rows saved:", len(recent_features))