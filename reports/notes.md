# Project Notes
- Dec 11-12: Created repo, setup done.
- Dec 12: Got API keys for OpenWeather, AQICN, Groq, Hopsworks.
- Hopsworks project name: agentweather_aimanrizwan

- Dec 18: Fetch works. Problem: AQICN geo lookup returned a station in Ahmedabad, India (not Karachi). Fix: use the city feed "karachi". Final station: Karachi US Consulate, Pakistan (AQI 161 at test time).
