import os

import matplotlib
matplotlib.use("Agg")  # draw to files, no pop-up windows
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

OUT = "reports/eda"
os.makedirs(OUT, exist_ok=True)

# The 8 things we forecast, and a readable name for each
METRICS = {
    "aqi": "Air quality (AQI)",
    "temp": "Temperature (C)",
    "precip_mm": "Rain amount (mm)",
    "rain_prob": "Rain chance (%)",
    "humidity": "Humidity (%)",
    "uv_index": "UV index",
    "wind_speed": "Wind speed (m/s)",
    "wind_deg": "Wind direction (degrees)",
}

df = pd.read_csv("data/features_from_hopsworks.csv", parse_dates=["timestamp"])
df["hour"] = df["timestamp"].dt.hour

summary = []

for col, name in METRICS.items():
    series = df[col]

    # Outliers: values far outside the usual range (the 1.5 x IQR rule)
    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    outliers = int(((series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)).sum())

    summary.append({
        "metric": name,
        "missing": int(series.isna().sum()),
        "mean": round(series.mean(), 2),
        "min": series.min(),
        "max": series.max(),
        "outliers": outliers,
        "peak_hour": int(df.groupby("hour")[col].mean().idxmax()),
    })

    # Three charts per metric: over time, average by hour, and the spread of values
    fig, axes = plt.subplots(1, 3, figsize=(16, 4))
    axes[0].plot(df["timestamp"], series, linewidth=0.7)
    axes[0].set_title(name + " over time")
    axes[0].tick_params(axis="x", rotation=30)

    df.groupby("hour")[col].mean().plot(ax=axes[1], marker="o")
    axes[1].set_title("Average by hour of day (UTC)")
    axes[1].set_xlabel("hour")

    axes[2].hist(series.dropna(), bins=30)
    axes[2].set_title("Spread of values")

    plt.tight_layout()
    plt.savefig(f"{OUT}/{col}.png", dpi=110)
    plt.close()

# One heatmap showing how the metrics relate to each other
plt.figure(figsize=(8, 6))
sns.heatmap(df[list(METRICS)].corr(), annot=True, fmt=".2f", cmap="coolwarm")
plt.title("Correlation between metrics")
plt.tight_layout()
plt.savefig(f"{OUT}/correlation.png", dpi=110)
plt.close()

summary = pd.DataFrame(summary)
summary.to_csv(f"{OUT}/summary.csv", index=False)
print(summary.to_string(index=False))
print("Charts saved in", OUT)