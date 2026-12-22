# Adds more coffee shops from OpenStreetMap (Nominatim search, free, no key) because Wikivoyage
# doesn't have many of them. I keep the cafes with the most complete description on the map.
# Run once from the project folder: venv/bin/python tools/get_cafes.py  (writes data/cafes.csv)
import os
import time

import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://nominatim.openstreetmap.org/search'
HEADERS = {'User-Agent': 'escale-student-project/1.0 (python requests)'}
CHAINS = ('starbucks', 'costa coffee', 'mcdonald', 'mccaf', 'dunkin', 'nero', 'pret a', 'tim hortons', 'paul', 'segafredo', 'fnac', 'ikea')


def cafes(lat, lon):
    # a box of about 4 km around the center
    up, side = 0.02, 0.027
    for _ in range(4):
        try:
            r = requests.get(URL, headers=HEADERS, timeout=40, params={
                'amenity': 'cafe', 'viewbox': f'{lon - side},{lat + up},{lon + side},{lat - up}', 'bounded': 1,
                'format': 'jsonv2', 'extratags': 1, 'namedetails': 1, 'addressdetails': 1, 'limit': 40})
            if r.status_code == 200:
                return r.json()
            print(r.status_code, flush=True)
        except (requests.RequestException, ValueError) as e:
            print(type(e).__name__, flush=True)
        time.sleep(20)
    return []


if __name__ == '__main__':
    destinations = pd.read_csv(os.path.join(HERE, 'data', 'destinations.csv'), sep='|', keep_default_na=False)
    rows = []
    for _, d in destinations.iterrows():
        found = []
        for c in cafes(d['lat'], d['lon']):
            t = c.get('extratags') or {}
            name = (c.get('namedetails') or {}).get('name:en') or c['name']
            if not name or c['type'] != 'cafe' or any(x in name.lower() for x in CHAINS):
                continue
            words = (name + str(t)).lower()
            special = any(x in words for x in ('special', 'roast', 'torref', 'tostad', 'coffee_shop', 'barista'))
            a = c.get('address', {})
            found.append({'id': d['id'], 'name': name, 'lat': c['lat'], 'lon': c['lon'],
                          'address': ' '.join(x for x in (a.get('road', ''), a.get('house_number', '')) if x),
                          'hours': t.get('opening_hours', '')[:90], 'url': t.get('website', t.get('contact:website', '')),
                          'details': len(t) + 8 * special})
        found.sort(key=lambda x: -x['details'])
        rows += found[:14]
        print(d['id'], len(found), flush=True)
        pd.DataFrame(rows).to_csv(os.path.join(HERE, 'data', 'cafes.csv'), index=False)
        time.sleep(1.5)
    print('done')
