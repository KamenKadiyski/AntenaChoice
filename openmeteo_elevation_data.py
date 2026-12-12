# Retrieving elevation data of points located between the antenna MikroTik LGHHR LTE6 and the mobile operator tower

import os
import math
import requests
import numpy as np
import pandas as pd

# Coordinates (Antenna -> tower 5083)
#Antenna
lat_antenna = 43.310777
lon_antenna = 24.914704
# Tower eNB 5083
lat_tower = 43.346384
lon_tower = 25.0015116

CACHE_FILE = "data/elevation_profile.csv"
if not os.path.exists("data"):
    os.makedirs("data")


# The function calculates the shortest distance in kilometers between two GPS points
# on the Earth's surface, using Haversine formula
def haversine_distance(lat_p1, lon_p1, lat_p2, lon_p2):
    #Earth's radius in kilometers
    R = 6371.0088
    lat1 = math.radians(lat_p1)
    lon1 = math.radians(lon_p1)
    lat2 = math.radians(lat_p2)
    lon2 = math.radians(lon_p2)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c
    return distance

two_points_distance = haversine_distance(lat_antenna, lon_antenna, lat_tower, lon_tower)
samples = 100
lats = np.linspace(lat_antenna, lat_tower, samples)
lons = np.linspace(lon_antenna, lon_tower, samples)

elevation_dataset = None


# Source 1: OpenMeteo ELevation API
try:
    print("Attempting to retrieve elevation data from OpenMeteo API...")
    url_meteo = f"https://api.open-meteo.com/v1/elevation?latitude={','.join(map(str, lats))}&longitude={','.join(map(str, lons))}"
    response = requests.get(url_meteo, timeout=20)
    response.raise_for_status()
    e_data = response.json()
    elevation_dataset = pd.DataFrame({
        "latitude": lats,
        "longitude": lons,
        "elevation": e_data["elevation"]
    })
    print("Successfully retrieved elevation data from OpenMeteo API.")
except Exception as e1:
    print(f"Failed to retrieve elevation data from OpenMeteo API: {e1}")

# Source 2 (if first source fails): OpenTopoData (SRTM 30m)

if elevation_dataset is None:
    try:
        print("Attempting to retrieve elevation data from OpenTopoData API...")
        url_topo = "https://api.opentododata.org/v1/srtm30m"
        locations_str = "|".join(f"{lat:.6f},{lon:.6f}" for lat, lon in zip(lats, lons))
        response = requests.get(url_topo, params={"locations": locations_str}, timeout=20)
        response.raise_for_status()
        results = response.json()["results"]
        elevation_dataset = pd.DataFrame({
            "latitude": lats,
            "longitude": lons,
            "elevation": [r["elevation"] for r in results]
        })
        print("Successfully retrieved elevation data from OpenTopoData API.")
    except Exception as e2:
        raise RuntimeError(f"Both attempts failed: {e2}")

elevation_dataset["point"] = range(len(elevation_dataset))
elevation_dataset["distance_km"] = np.linspace(0, two_points_distance, len(elevation_dataset))

elevation_dataset.to_csv(CACHE_FILE , index=False)
print(f"Elevation data saved to {CACHE_FILE}. {len(elevation_dataset)} points are recorded (distance: {two_points_distance:.2f} km).")
