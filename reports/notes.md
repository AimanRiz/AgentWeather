# Project Notes
- Dec 11-12: Created repo, setup done.
- Dec 12: Got API keys for OpenWeather, AQICN, Groq, Hopsworks.
- Hopsworks project name: agentweather_aimanrizwan

- Dec 18: Fetch works. Problem: AQICN geo lookup returned a station in Ahmedabad, India (not Karachi). Fix: use the city feed "karachi". Final station: Karachi US Consulate, Pakistan (AQI 161 at test time).
- Dec 18: Hopsworks test failed (pyarrow missing, client 5.3.1 vs backend 5.2.5). Fix: pip install "hopsworks[python]==5.2.*". Connection now works.