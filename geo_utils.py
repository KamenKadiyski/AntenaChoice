import numpy as np

R_c = 6371.0088 # Earth's nominal(mean) radius in km
# MikroTik LGHHR LTE Cat6 Antenna coordinates:
A_LAT = 43.3107764
A_LON = 24.9146513
A_AZIMUTH = 104.65


def haversine(lat1, lon1, lat2, lon2):
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlambda = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2.0 )**2 + np.cos(phi1)*np.cos(phi2) * np.sin(dlambda /2.0)**2
    return 2.0 * R_c * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))

def forward_bearing(lat1, lon1, lat2, lon2):
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dlambda = np.radians(lon2 - lon1)
    x = np.sin(dlambda) * np.cos(phi2)
    y = np.cos(phi1) * np.sin(phi2) - np.sin(phi1) * np.cos(phi2) * np.cos(dlambda)
    return (np.degrees(np.arctan2(x, y)) + 360.0) % 360.0

def add_rf_metrics(dataset,a_lat = A_LAT,a_lon = A_LON):
    out_dataset = dataset.copy()
    out_dataset['distance_km'] = haversine(a_lat, a_lon, out_dataset['lat'], out_dataset['lon']).round(2)
    out_dataset['bearing_to_home'] = forward_bearing(out_dataset['lat'], out_dataset['lon'], a_lat, a_lon).round(1)
    diffr = np.abs(out_dataset['azimuth_deg'] - out_dataset['bearing_to_home']) % 360.0
    out_dataset['off_axis_deg'] = np.where(diffr > 180.0, 360.0 - diffr, diffr).round(1)
    out_dataset['fspl_db'] = (
            20 * np.log10(out_dataset['distance_km']) + 20 * np.log10(out_dataset['downlink_mhz']) + 32.44
    ).round(2)
    return out_dataset