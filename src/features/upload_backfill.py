import os

import hopsworks
import pandas as pd
from dotenv import load_dotenv

# Read the keys from the .env file
load_dotenv()

# My Hopsworks project
PROJECT_NAME = "agentweather_aimanrizwan"

# Columns the live pipeline fills later. Old data doesn't have them,
# so they stay empty here but the table gets the same shape.
EXTRA_RAW_COLUMNS = ["ow_temp", "ow_humidity", "ow_wind_speed", "aqicn_aqi", "aqicn_pm25"]


def prepare(df):
    """Turn the timestamp text from the CSV into a real UTC time."""
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True).dt.as_unit("us")
    return df


def delete_if_exists(fs, name):
    """Remove an older table with the same name (it was made in the wrong format)."""
    try:
        old = fs.get_feature_group(name, version=1)
        if old is not None:
            old.delete()
            print("Deleted old", name)
    except Exception:
        pass  # nothing to delete


if __name__ == "__main__":
    # Load the two files made by backfill.py
    raw = prepare(pd.read_csv("data/raw_history.csv"))
    features = prepare(pd.read_csv("data/backfill_features.csv"))

    # Add the empty extra columns to the raw table
    for col in EXTRA_RAW_COLUMNS:
        raw[col] = float("nan")

    print("Raw rows:", len(raw), "| Feature rows:", len(features))

    # Log in to Hopsworks using the key from .env
    project = hopsworks.login(
        project=PROJECT_NAME,
        api_key_value=os.getenv("HOPSWORKS_KEY"),
    )
    fs = project.get_feature_store()

    # Start clean: delete the empty Delta table from the failed attempt
    delete_if_exists(fs, "raw_observations")

    # Table 1: raw data, before any feature engineering
    # HUDI + stream=True is the way to write from a Python program
    raw_fg = fs.get_or_create_feature_group(
        name="raw_observations",
        version=1,
        primary_key=["timestamp"],
        event_time="timestamp",
        time_travel_format="HUDI",
        stream=True,
        description="Raw hourly weather and air quality for Karachi, before feature engineering.",
    )
    raw_fg.insert(raw)  # upload the rows
    print("Saved raw_observations")

    # Table 2: cleaned features plus the 24-hour-ahead targets
    features_fg = fs.get_or_create_feature_group(
        name="weather_features",
        version=1,
        primary_key=["timestamp"],
        event_time="timestamp",
        time_travel_format="HUDI",
        stream=True,
        description="Hourly engineered features plus 24-hour-ahead targets for Karachi.",
    )
    features_fg.insert(features)  # upload the rows
    print("Saved weather_features")