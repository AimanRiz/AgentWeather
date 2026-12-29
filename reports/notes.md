# Project Notes
- Dec 11-12: Created repo, setup done.
- Dec 12: Got API keys for OpenWeather, AQICN, Groq, Hopsworks.
- Hopsworks project name: agentweather_aimanrizwan

- Dec 18: Fetch works. Problem: AQICN geo lookup returned a station in Ahmedabad, India (not Karachi). Fix: use the city feed "karachi". Final station: Karachi US Consulate, Pakistan (AQI 161 at test time).
- Dec 18: Hopsworks test failed (pyarrow missing, client 5.3.1 vs backend 5.2.5). Fix: pip install "hopsworks[python]==5.2.*". Connection now works.

- Dec 21: Feature pipeline works. Problem: the Karachi US Consulate AQICN station only reports PM2.5 (pm10, no2, o3, so2 were None). Fix: dropped those four columns and made all columns numeric before imputation.
- Dec 22: Backfill done: 2179 hourly rows (Sep 22 to Dec 21), 2155 with targets, 24 without. Issue: historical AQI (Open-Meteo model, ~100) differs from live AQICN station (~161). Fix: model uses Open-Meteo AQI for both history and live; AQICN is stored as separate columns (aqicn_aqi, aqicn_pm25) in raw_observations.

- Dec 26: Hopsworks upload done (2173 rows each, Sep 27 to Dec 26). Materialization jobs finished. The optional compute_stats jobs failed (free tier), data unaffected.
- Dec 26: Live run failed when updating existing rows: Hudi "ClassCastException: Instant cannot be cast to Long" (timestamp column used as event time). Fix: added ts (epoch seconds, whole number) as primary key and event time; timestamp kept as a normal column. Tables recreated. The live pipeline now uses a 3-day window and sends the newest 48 rows, so older rows get real targets.

- Dec 28: Hourly GitHub Actions workflow (hourly_pipeline.yml) added; keys stored as GitHub secrets. Runs feature_pipeline.py at 5 minutes past each hour. Each run re-sends the last 120 hours, so outages repair themselves.

- Dec 29: Scheduled GitHub Actions runs were being skipped (1 scheduled run in ~14 hours at minute 5). Changed to two quieter slots per hour (minutes 17 and 47) with a concurrency group. Each run re-sends 120 hours, so gaps in the main features repair themselves, the live-only columns (ow_*, aqicn_*) only have values for hours when a run happened.

## EDA findings (Dec 29)

Data: 2,235 hourly rows for Karachi, 27 Sep to 29 Dec 2026, read from the Hopsworks feature group `weather_features`. The table has no missing values and no gaps in the hourly timestamps. Charts and `summary.csv` are in `reports/eda/`. Times below are UTC, Karachi is UTC+5, so add 5 hours for local time.

**Air quality (AQI).** AQI ranges from 60 to 177 with a mean of 98.5. It moves in slow waves lasting several days rather than a clear daily cycle, with a small bump around 14 UTC (7 PM local). The histogram is skewed to the right, with a tail of bad-air days above 150, which are flagged as 107 outliers. These values are Open-Meteo model estimates, not the live station readings.

**Temperature.** Temperature ranges from 8.4 to 36.9 °C with a mean of 25.7 °C. It has a strong daily cycle, peaking around 9 UTC (2 PM local) and bottoming out around 2 UTC. The series drifts downward from October to December, with a sharp cold drop in the last days. The newest 20% of the data (our validation set) is therefore colder than most of the training data.

**Rain amount.** Rain is almost always 0 mm, with a maximum of 1.5 mm and only a handful of tiny spikes. The 28 "outliers" are real rain events, not errors. Because nearly every value is zero, a model that always predicts "no rain" will score well, and R² will not be very meaningful for this metric.

**Rain chance.** Rain chance is also almost always 0%, with a mean of 0.6% and a maximum of 58%. The 141 "outliers" are the few rainy periods. The same caution as for rain amount applies. Rain amount and rain chance are moderately correlated (0.41).

**Humidity.** Humidity ranges from 10% to 99% with a mean of 56%. It has a clear daily cycle: lowest around midday (8 UTC) and highest at night. It also trends lower from October to December. The histogram has two humps. There are no outliers.

**UV index.** UV is exactly 0 at night (about 1,300 of the 2,235 rows) and peaks around 8 UTC, with a maximum of 6.85. The daily peaks shrink from about 6.9 in October to about 4.8 in December as winter arrives. UV is correlated with temperature (0.59) and negatively with humidity (-0.44).

**Wind speed.** Wind speed ranges from 0.07 to 5.5 m/s with a mean of 2.4 m/s and a roughly bell-shaped distribution. It is strongest around 10 to 11 UTC and weakest around 4 to 5 UTC. It is noisy from hour to hour, so I expect it to be harder to forecast than temperature. It is weakly linked to AQI (-0.28): windier hours tend to have cleaner air.

**Wind direction.** The histogram has two clear groups, one around 30° and one around 250 to 280°. A plain average of angles is meaningless (the 210.75 in the summary is not a typical direction), and 359° and 1° are almost the same direction. For this reason wind direction is modelled as `sin` and `cos`, and its row in the correlation heatmap should not be interpreted.

**Overall.** Temperature, humidity and UV have strong daily patterns that the hour features can capture. AQI and wind are noisier. Rain is almost always zero in this period. Temperature, UV and humidity also shift with the season, so the validation weeks differ from the training weeks, and I should expect this to hurt the models a little.

## Baseline, Ridge and Random Forest (Dec 29)

Split: time-based, no shuffling. Training = 1,768 rows (27 Sep to 9 Dec), validation = 443 rows (9 Dec to 28 Dec). Naive baseline = the value now, which is the same as the value 24 hours before the target time. Models: Ridge (StandardScaler + alpha 10) and Random Forest (200 trees, depth 12). Full RMSE/MAE/R2 per metric are in `reports/classical_results.csv`.

Result by RMSE: a model beat the baseline for AQI (Ridge 19.07 vs 23.65), humidity (Ridge 16.03 vs 17.90), rain chance (RF 5.50 vs 7.58), wind speed (RF 0.77 vs 0.94) and wind direction sin/cos. The baseline won for temperature (1.64 vs Ridge 1.68), UV index (0.067 vs 0.099) and rain amount (0.022 vs 0.026).

Why: temperature and UV follow a strong daily cycle, so the value 24 hours ago is already very accurate (UV R2 = 0.998). Random Forest did badly on temperature (RMSE 3.5), most likely because December is colder than most of the training data and trees cannot predict outside the range they saw. Rain is almost always zero in the validation weeks, so the rain scores and the negative R2 values are not very meaningful.

Next step: to train on the change from the current value so models start from the baseline and only learn corrections.