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