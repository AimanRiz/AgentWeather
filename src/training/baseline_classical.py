import os

import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.training.common import (
    METRICS, feature_columns, load_data, scores, train_valid_split,
)


def run():
    df = load_data()
    train, valid = train_valid_split(df)
    features = feature_columns(df)

    print("Training rows:", len(train), "| from", train["timestamp"].min(), "to", train["timestamp"].max())
    print("Validation rows:", len(valid), "| from", valid["timestamp"].min(), "to", valid["timestamp"].max())

    # Fill any empty cell with the training median, so every model sees full numbers
    medians = train[features].median()
    X_train = train[features].fillna(medians)
    X_valid = valid[features].fillna(medians)

    rows = []
    for metric in METRICS:
        y_train = train[f"target_{metric}"]
        y_valid = valid[f"target_{metric}"]

        # Naive baseline: the forecast for tomorrow is simply the value right now,
        # which is the same as "the value from 24 hours before the target time"
        rows.append({"metric": metric, "model": "naive_baseline",
                     **scores(y_valid, valid[metric])})

        # Ridge: a straight-line model with a penalty that keeps it from overfitting
        ridge = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        ridge.fit(X_train, y_train)
        rows.append({"metric": metric, "model": "ridge",
                     **scores(y_valid, ridge.predict(X_valid))})

        # Random Forest: many small decision trees that vote together
        forest = RandomForestRegressor(
            n_estimators=200, max_depth=12, min_samples_leaf=3,
            n_jobs=-1, random_state=42,
        )
        forest.fit(X_train, y_train)
        rows.append({"metric": metric, "model": "random_forest",
                     **scores(y_valid, forest.predict(X_valid))})

    results = pd.DataFrame(rows)
    os.makedirs("reports", exist_ok=True)
    results.to_csv("reports/classical_results.csv", index=False)

    # One easy-to-read table per score
    for score in ["rmse", "mae", "r2"]:
        print(f"\n=== {score.upper()} ===")
        print(results.pivot(index="metric", columns="model", values=score).round(3))


if __name__ == "__main__":
    run()