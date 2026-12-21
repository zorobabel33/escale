# Downloads the daily weather of the last years for each destination (Open-Meteo archive,
# free, no key) and saves averages by month in data/climate.csv.
# Run once from the project folder: venv/bin/python tools/get_climate.py
# Open-Meteo has a limit per hour, so the script waits and tries again when it is blocked.
import os
import time

import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(HERE, 'data', 'weather_raw')
URL = 'https://archive-api.open-meteo.com/v1/archive'
DAILY = 'temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration,snowfall_sum'


def download(dest):
    path = os.path.join(RAW, dest['id'] + '.csv')
    if os.path.exists(path):
        return pd.read_csv(path, parse_dates=['time'])
    while True:
        try:
            r = requests.get(URL, timeout=60, params={
                'latitude': dest['lat'], 'longitude': dest['lon'], 'daily': DAILY, 'timezone': 'auto',
                'start_date': '2022-01-01', 'end_date': '2024-12-31'})
            if r.status_code == 200:
                break
            print(dest['id'], r.status_code, r.text[:120], flush=True)
        except requests.RequestException as e:
            print(dest['id'], e, flush=True)
        time.sleep(90)
    df = pd.DataFrame(r.json()['daily'])
    df.to_csv(path, index=False)
    time.sleep(3)
    return pd.read_csv(path, parse_dates=['time'])


def by_month(df):
    df['month'] = df['time'].dt.month
    df['rainy'] = df['precipitation_sum'] >= 1
    g = df.groupby('month')
    return pd.DataFrame({
        'tmax': g['temperature_2m_max'].mean().round(1),
        'tmin': g['temperature_2m_min'].mean().round(1),
        'rain_days': (g['rainy'].mean() * 30).round(1),
        'sun_hours': (g['sunshine_duration'].mean() / 3600).round(1),
        'snow_cm': (g['snowfall_sum'].mean() * 30).round(1)}).reset_index()


if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    destinations = pd.read_csv(os.path.join(HERE, 'data', 'destinations.csv'), sep='|', keep_default_na=False)
    parts = []
    for _, dest in destinations.iterrows():
        month = by_month(download(dest))
        month.insert(0, 'id', dest['id'])
        parts.append(month)
        print(dest['id'], 'ok', flush=True)
    pd.concat(parts).to_csv(os.path.join(HERE, 'data', 'climate.csv'), index=False)
    print('done')
