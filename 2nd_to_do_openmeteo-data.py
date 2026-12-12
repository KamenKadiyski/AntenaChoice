# This is official https://open-meteo.com data retrieval source code

import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

# Setup the Open-Meteo API client with cache and retry  on error
cache_session = requests_cache.CachedSession('.cache' , expire_after = -1)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session=retry_session)

# Make sure all required weather variables are installed here
# The order of variables in hourly or daily is important to assign them correctly below

url = "https://archive-api.open-meteo.com/v1/archive"
lte_logs_data = pd.read_csv("data/source_data/lte_logs.csv")
start_day = lte_logs_data["timestamp"].min()[:10]
end_day = lte_logs_data["timestamp"].max()[:10]
params = {
    "latitude" : 43.310777,
    "longitude" : 24.914704,
    "start_date" : start_day,
    "end_date" : end_day,
    "hourly" : ["temperature_2m", "relative_humidity_2m", "rain", "snowfall", "dew_point_2m", "surface_pressure",
                "wind_gusts_10m", "cloud_cover"],
    "timezone" : "auto"
}

responses = openmeteo.weather_api(url, params = params)

# Process first location. Add a for-loop for multiple locations or weather models
response = responses[0]
print(f"Coordinates: {abs(response.Latitude())}°{ 'S' if response.Latitude() < 0 else 'N'} "
      f"{abs(response.Longitude())}°{ 'W' if response.Longitude() < 0 else 'E'}")
print(f"Elevation: {response.Elevation()} m asl")
print(f"Timezone: {response.Timezone()}{response.TimezoneAbbreviation()}")
print(f"Timezone difference to GMT+0: {response.UtcOffsetSeconds()} s")

# Process hourly data. The order of variables needs to be the same as requested.
hourly = response.Hourly()
hourly_temperature_2m = hourly.Variables(0).ValuesAsNumpy()
hourly_relative_humidity_2m = hourly.Variables(1).ValuesAsNumpy()
hourly_rain = hourly.Variables(2).ValuesAsNumpy()
hourly_snowfall = hourly.Variables(3).ValuesAsNumpy()
hourly_dew_point_2m = hourly.Variables(4).ValuesAsNumpy()
hourly_surface_pressure = hourly.Variables(5).ValuesAsNumpy()
hourly_wind_gusts_10m = hourly.Variables(6).ValuesAsNumpy()
hourly_cloud_cover = hourly.Variables(7).ValuesAsNumpy()

hourly_data = {
    "date" : pd.date_range(
        start = pd.to_datetime(hourly.Time(), unit = "s", utc = True),
        end = pd.to_datetime(hourly.TimeEnd(), unit = "s", utc = True),
        freq = pd.Timedelta(seconds = hourly.Interval()),
        inclusive = "left").tz_convert(response.Timezone().decode())
}

hourly_data["temperature_2m"] = hourly_temperature_2m
hourly_data["relative_humidity_2m"] = hourly_relative_humidity_2m
hourly_data["rain"] = hourly_rain
hourly_data["snowfall"] = hourly_snowfall
hourly_data["dew_point_2m"] = hourly_dew_point_2m
hourly_data["surface_pressure"] = hourly_surface_pressure
hourly_data["wind_gusts_10m"] = hourly_wind_gusts_10m
hourly_data["cloud_cover"] = hourly_cloud_cover

hourly_dataframe = pd.DataFrame(data = hourly_data)
print("\nHourly data\n", hourly_dataframe)
hourly_dataframe.to_csv("data/source_data/antena_location_meteo_data.csv", index = False)
