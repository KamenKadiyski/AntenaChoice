import pandas as pd
import numpy as np
import re
import os
if not os.path.exists("data"):
    os.makedirs("data")
if not os.path.exists("data/ready_to_use_data"):
    os.makedirs("data/ready_to_use_data")

#1.Telemetry data preparation
lte_dataset = pd.read_csv('data/source_data/lte_logs.csv')
lte_dataset['timestamp'] = pd.to_datetime(lte_dataset['timestamp'])
lte_dataset = lte_dataset.drop_duplicates(subset=['timestamp']).sort_values('timestamp').reset_index(drop=True)
# Pasrse bands, bandwidths and PCIs
lte_dataset['primary_band_clean'] = lte_dataset['primary_band'].str.extract(r'(B\d+)')
lte_dataset['primary_bw_mhz'] = lte_dataset['primary_band'].str.extract(r'@(\d+)MHz').astype(float)
lte_dataset['ca_band_clean'] = lte_dataset['ca_band'].fillna('None').str.extract(r'(B\d+)').fillna('None')
lte_dataset['ca_bw_mhz'] = lte_dataset['ca_band'].fillna('').str.extract(r'@(\d+)MHz').astype(float).fillna(0.0)
lte_dataset['ca_pci'] = lte_dataset['ca_band'].fillna('').str.extract(r'phy-cellid:\s*(\d+)').astype(float)

lte_dataset['total_bw_mhz'] = lte_dataset['primary_bw_mhz'] + lte_dataset['ca_bw_mhz']
lte_dataset['ca_mode'] = np.where(
    lte_dataset['ca_band_clean'] == 'None',
    '1xCA (Single Band)',
    '2xCA (' + lte_dataset['primary_band_clean'] + '+' + lte_dataset['ca_band_clean'] + ')'
)

#Normalise RSRQ
lte_dataset['rsrq_db'] = np.where(lte_dataset['rsrq'] < -30, lte_dataset['rsrq'] / 10.0, lte_dataset['rsrq'])

#Time features and merge key
lte_dataset['hour'] = lte_dataset['timestamp'].dt.hour
lte_dataset['timestamp_hour'] = lte_dataset['timestamp'].dt.strftime('%Y-%m-%d %H:00:00')
lte_dataset['time_period'] = pd.cut(
    lte_dataset['hour'],
    bins=[-1, 6, 18, 24],
    labels=['Night_PowerSafe (00-06)', 'Daytime (07-18)', 'Evening_peak (19-23)']
)



#2.Wheather data

w_dataset = pd.read_csv('data/source_data/antena_location_meteo_data.csv')
w_dataset['timestamp_hour'] = pd.to_datetime(w_dataset['date']).dt.strftime('%Y-%m-%d %H:00:00')
w_dataset = w_dataset.drop(columns=['date'])

merged_dataset = pd.merge(lte_dataset, w_dataset, on='timestamp_hour', how='left')


#3. Cell towers data

towers = pd.read_excel('data/source_data/cell_towers_data.xlsx')
towers = towers.dropna(subset=['Tower eNB']).reset_index(drop=True)
towers['Tower eNB'] = towers['Tower eNB'].astype(int)
towers['Tower location'] = towers['Tower location'].astype(str).str.strip()

def extract_num(value):
    if pd.isna(value):
        return np.nan
    m = re.search(r'-?\d+(\.\d+)?', str(value).replace(',', '.'))
    return float(m.group(0)) if m else np.nan


towers['pci_num'] = towers['PCI'].apply(extract_num).astype('Int64')
towers['bw_mhz'] = towers['Bandwidth'].apply(extract_num)
towers['ref_rsrp_dbm'] = towers['RSRP'].apply(extract_num)
towers['ref_rsrq_db'] = towers['RSRQ'].apply(extract_num)
towers['ref_snr_db'] = towers['SNR'].apply(extract_num)
towers['downlink_mhz'] = towers['Downlink MHz'].apply(extract_num)
towers['azimuth_deg'] = towers['Direction'].astype(str).str.extract(r'\((\d+(?:\.\d+)?)°\)')[0].astype(float)
towers['band_short'] = towers['Band'].astype(str).str.extract(r'\b(B\d+)\b')[0]


tower_coordinates = {
    5083: {"lat": 43.346760, "lon": 25.001350, "verified": True},
    5228: {"lat": 43.306655, "lon": 25.062649, "verified": True},
    5212: {"lat": 43.360756, "lon": 25.141271, "verified": True},
    5402: {"lat": 43.335529, "lon": 24.870792, "verified": True},
    5123: {"lat": 43.261623, "lon": 24.946909, "verified": False},
    5217: {"lat": 43.226206, "lon": 25.006391, "verified": False},
    5337: {"lat": 43.232996, "lon": 24.865389, "verified": False}
}

coordinates = pd.DataFrame.from_dict(tower_coordinates, orient='index').reset_index().rename(columns={'index': 'Tower eNB'})
towers_clean = pd.merge(towers, coordinates, on='Tower eNB', how='left')


#4.Elevation and Fresnel profile
elevation_data = pd.read_csv('data/source_data/elevation_profile.csv').sort_values('point').reset_index(drop=True)
ANTENNA_MAST_HEIGHT = 6.0
CONNECTED_TOWER_HEIGHT = 30.0

#Calculating distance - Haversine from point 0. R_c - Earth nominal(mean) radius in meters
R_c= 63710088.0
lat1, lon1 = np.radians(elevation_data['latitude'].iloc[0]), np.radians(elevation_data['longitude'].iloc[0])
lat2, lon2 = np.radians(elevation_data['latitude']), np.radians(elevation_data['longitude'])
a = np.sin((lat2-lat1)/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2-lon1)/2)**2
elevation_data['distance_from_home_m'] = (2*R_c*np.arctan2(np.sqrt(a), np.sqrt(1-a))).round(2)
total_distance_m = elevation_data['distance_from_home_m'].iloc[-1]
elevation_data['distance_to_tower_m'] = total_distance_m - elevation_data['distance_from_home_m'].round(2)


#Line of Sight and 1st Fresnel Zone - 1800Mhz -> lambda = 0.1665m
start_alt = elevation_data['elevation'].iloc[0] + ANTENNA_MAST_HEIGHT
end_alt = elevation_data['elevation'].iloc[-1] + CONNECTED_TOWER_HEIGHT
elevation_data['los_height_m'] = np.linspace(start_alt, end_alt, len(elevation_data)).round(2)
wave_length = 299792458 / (1800 * 10e6)
elevation_data['fresnel_r1_m'] = np.sqrt((wave_length * elevation_data['distance_from_home_m']) * elevation_data['distance_to_tower_m'] / total_distance_m).round(2)
elevation_data['fresnel_lower_m'] = (elevation_data['los_height_m'] - elevation_data['fresnel_r1_m']).round(2)
elevation_data['clearance_m'] = elevation_data['fresnel_lower_m'] - elevation_data['elevation'].round(2)

#5.Save all processed data

merged_dataset.to_csv('data/ready_to_use_data/master_lte_dataset.csv', index=False)
towers_clean.to_csv('data/ready_to_use_data/cell_towers_cleaned.csv', index=False)
elevation_data.to_csv('data/ready_to_use_data/elevation_fersnel_cleaned.csv', index=False)
print('3 dataset files saved and ready for Jupyter Notebooks')
