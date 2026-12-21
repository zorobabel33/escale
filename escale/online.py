# Everything that needs internet during the conversation: the weather forecast (Open-Meteo),
# the story of a city (Wikipedia) and the cities that are not in my list (Open-Meteo + Wikivoyage).
# If internet is down, the functions return None and the bot continues without them.

import time
from datetime import date, timedelta
from functools import lru_cache
from urllib.parse import quote

import requests

HEADERS = {'User-Agent': 'escale-student-project/1.0 (python requests)'}


def get(url, **params):
    for attempt in range(2):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=8)
            if r.status_code == 429 and attempt == 0:
                # too many requests: Wikimedia says how long to wait, I wait at most 5 seconds once
                time.sleep(min(5, int(r.headers.get('retry-after', 2))))
                continue
            return r.json() if r.status_code == 200 else None
        except (requests.RequestException, ValueError):
            return None
    return None


@lru_cache(maxsize=200)
def forecast(lat, lon, today):
    # real forecast, only for the next 16 days. "today" is here so the cache is renewed every day.
    data = get('https://api.open-meteo.com/v1/forecast', latitude=lat, longitude=lon, timezone='auto', forecast_days=16,
               daily='weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum')
    if not data or 'daily' not in data:
        return {}
    d = data['daily']
    return {day: {'code': c, 'tmax': a, 'tmin': b, 'rain': r or 0}
            for day, c, a, b, r in zip(d['time'], d['weather_code'], d['temperature_2m_max'], d['temperature_2m_min'], d['precipitation_sum'])
            if a is not None}


def icon_of(code):
    if code <= 1:
        return 'sun'
    if code == 2:
        return 'partly'
    if code in (3, 45, 48):
        return 'cloud'
    if code in (71, 73, 75, 77, 85, 86):
        return 'snow'
    return 'storm' if code >= 95 else 'rain'


def trip_weather(lat, lon, start, end, normal, today=None):
    """One line for each day of the trip. "normal" is the usual climate of the month,
    I use it for the dates that are too far for a forecast."""
    today = today or date.today()
    real = forecast(lat, lon, str(today)) if (start - today).days < 16 else {}
    days = []
    for k in range((end - start).days + 1):
        day = start + timedelta(days=k)
        w = real.get(str(day))
        if w:
            days.append({'date': day, 'real': True, 'icon': icon_of(w['code']), 'tmax': round(w['tmax']), 'tmin': round(w['tmin']), 'rain': w['rain']})
        else:
            n = normal(day.month)
            icon = 'snow' if n['snow_cm'] > 12 and n['tmax'] < 4 else 'rain' if n['rain_days'] > 14 else 'partly' if n['rain_days'] > 7 or n['sun_hours'] < 6 else 'sun'
            days.append({'date': day, 'real': False, 'icon': icon, 'tmax': round(n['tmax']), 'tmin': round(n['tmin']), 'rain': 0})
    return days


@lru_cache(maxsize=300)
def city_story(name, lang):
    # first lines of the Wikipedia article, in the language of the user
    data = get(f'https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quote(name.replace(" ", "_"), safe="")}')
    if not data or data.get('type') != 'standard':
        return None
    return {'text': data.get('extract', ''), 'url': data['content_urls']['desktop']['page']}


@lru_cache(maxsize=100)
def find_city(name):
    # latitude, longitude and country of any city in the world
    data = get('https://geocoding-api.open-meteo.com/v1/search', name=name, count=3, language='en', format='json')
    for c in (data or {}).get('results', []):
        if c.get('population', 0) > 5000 or c.get('feature_code', '').startswith(('PPL', 'ISL')):
            return c
    return None
