import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# The 9 things we forecast (wind direction is split into sin and cos)
METRICS = [
    "aqi", "temp", "precip_mm", "rain_prob", "humidity",
    "uv_index", "wind_speed", "wind_dir_sin", "wind_dir_cos",
]


def load_data():
    """Read the copy of the feature table saved by load_data.py."""
    return pd.read_csv("data/features_from_hopsworks.csv", parse_dates=["timestamp"])


def feature_columns(df):
    """Every column the model may learn from (not the answers, not the ID columns)."""
    skip = {"timestamp", "ts"}
    return [c for c in df.columns if c not in skip and not c.startswith("target_")]


def train_valid_split(df, valid_share=0.2):
    """Time-based split: older rows train, the newest 20% test. No shuffling."""
    target_cols = [f"target_{m}" for m in METRICS]
    labelled = df.dropna(subset=target_cols).sort_values("timestamp").reset_index(drop=True)
    cut = int(len(labelled) * (1 - valid_share))
    return labelled.iloc[:cut], labelled.iloc[cut:]


def scores(y_true, y_pred):
    """The three scores: RMSE and MAE (smaller is better), R2 (closer to 1 is better)."""
    return {
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
    }