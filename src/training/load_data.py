import os

import hopsworks
import pandas as pd
from dotenv import load_dotenv

# Read the keys from the .env file
load_dotenv()

PROJECT_NAME = "agentweather_aimanrizwan"


def load_features():
    """Read the feature table from Hopsworks, oldest row first."""
    project = hopsworks.login(
        project=PROJECT_NAME,
        api_key_value=os.getenv("HOPSWORKS_KEY"),
    )
    fs = project.get_feature_store()
    fg = fs.get_feature_group("weather_features", version=1)
    df = fg.read()

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


if __name__ == "__main__":
    df = load_features()

    # Save a copy so the next steps don't have to ask Hopsworks every time
    os.makedirs("data", exist_ok=True)
    df.to_csv("data/features_from_hopsworks.csv", index=False)

    print("Rows:", len(df))
    print("From:", df["timestamp"].min())
    print("To:  ", df["timestamp"].max())
    print("Rows with targets (for training):", df["target_temp"].notna().sum())
    print("Rows without targets (forecasting only):", df["target_temp"].isna().sum())