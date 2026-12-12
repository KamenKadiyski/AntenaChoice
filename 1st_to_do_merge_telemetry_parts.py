import pandas as pd
import glob
import os

#Automatically finds all files in /data folder that starts with 'lte_log_part'
telemetry_files = sorted(glob.glob("data/source_data/lte_logs_part*"))
print(f'Found {len(telemetry_files)} telemetry files')

#Combines all telemetry files into a single data file, removes duplicates, and sorts by timestamp
telemetry_data = (pd.concat([pd.read_csv(file) for file in telemetry_files])
                  .drop_duplicates(subset=['timestamp']).sort_values(by='timestamp').reset_index(drop=True))

print(f'Combined telemetry data has {len(telemetry_data)} rows')
telemetry_data.to_csv('data/source_data/lte_logs.csv', index=False)
print('Telemetry data saved to data/source_data/lte_logs.csv')