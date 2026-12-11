"""
Pull historical daily weather for NYC (2013-2025) from NOAA's NCEI API.

This is a free, public API - no account or API key needed.
Station used: USW00094728 = NYC Central Park (the standard NYC reference station).

Install once: pip install requests pandas
"""

import requests
import pandas as pd
from io import StringIO

URL = "https://www.ncei.noaa.gov/access/services/data/v1"

params = {
    "dataset": "daily-summaries",
    "stations": "USW00094728",          # NYC Central Park
    "dataTypes": "TMAX,TMIN,PRCP,SNOW,AWND",  # max/min temp, precipitation, snow, avg wind
    "startDate": "2013-01-01",
    "endDate": "2025-05-31",
    "format": "csv",
    "units": "standard",                # Fahrenheit / inches, matching US convention
}

print("Requesting data from NOAA... (this can take a little while for 12+ years of data)")
response = requests.get(URL, params=params, timeout=60)
print("Status code:", response.status_code)

if response.status_code != 200:
    print("Request failed. Response text below - check for a message explaining why:")
    print(response.text[:1000])
else:
    df = pd.read_csv(StringIO(response.text))
    print("Rows received:", len(df))
    print("Columns:", list(df.columns))
    print(df.head())

    df.to_csv("weather_nyc_daily.csv", index=False)
    print("\nSaved weather_nyc_daily.csv")