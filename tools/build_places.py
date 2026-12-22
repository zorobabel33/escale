# Last step of the data: joins the places of Wikivoyage and the cafes of OpenStreetMap, gives
# tags to each place ("coffee", "history"...), keeps the best ones and finds the links of their photos.
# Run from the project folder: venv/bin/python tools/build_places.py  (writes data/places.csv)
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
from escale.geo import distance  # noqa: E402
from escale.spots import is_indoor, make_tags  # noqa: E402
from get_photos import file_links  # noqa: E402

KEEP = {'see': 55, 'do': 25, 'eat': 30, 'drink': 24, 'buy': 10, 'sleep': 18}


def main():
    df = pd.read_csv(os.path.join(HERE, 'data', 'places_all.csv'), keep_default_na=False, low_memory=False)
    cafes = pd.read_csv(os.path.join(HERE, 'data', 'cafes.csv'), keep_default_na=False)
    for c in ('lat', 'lon'):
        df[c] = pd.to_numeric(df[c], errors='coerce')
    cafes = cafes.assign(kind='drink', section='coffee', text='', source='osm')
    # coordinates and extra places found by tools/get_more_places.py (for the short guides)
    path = os.path.join(HERE, 'data', 'places_coords.csv')
    if os.path.exists(path):
        coords = pd.read_csv(path)
        df.loc[coords['row'], 'lat'] = coords['lat'].values
        df.loc[coords['row'], 'lon'] = coords['lon'].values
    path = os.path.join(HERE, 'data', 'places_more.csv')
    more = pd.read_csv(path, keep_default_na=False).assign(source='wikipedia') if os.path.exists(path) else None
    df = pd.concat([df.assign(source='wikivoyage'), cafes, more], ignore_index=True)
    df['fame'] = pd.to_numeric(df['fame'], errors='coerce').fillna(0).astype(int)
    df['level'] = pd.to_numeric(df['level'], errors='coerce').fillna(0).astype(int)
    words = [c for c in df.columns if c not in ('lat', 'lon', 'fame', 'level', 'details')]
    df[words] = df[words].astype(object).fillna('')
    df = df[~df['text'].str.contains(r'permanently closed|closed permanently|has closed|closed down|is closed for|closed until', case=False)]
    df = df[df['name'].str.len().between(2, 70)].drop_duplicates(['id', 'name'])

    destinations = pd.read_csv(os.path.join(HERE, 'data', 'destinations.csv'), sep='|', keep_default_na=False, index_col='id')
    far = [distance(destinations.at[i, 'lat'], destinations.at[i, 'lon'], a, b) if pd.notna(a) and pd.notna(b) else 0
           for i, a, b in zip(df['id'], df['lat'], df['lon'])]
    df = df[np.array(far) < 90]          # wrong coordinates

    df['tags'] = [make_tags(k, n, t, s) for k, n, t, s in zip(df['kind'], df['name'], df['text'], df['section'])]
    df['indoor'] = [is_indoor(k, n, t) for k, n, t in zip(df['kind'], df['name'], df['text'])]
    df['image'] = [i if re.search(r'\.(jpe?g|png|webp)$', i, re.I) else '' for i in df['image']]
    # a famous place with a photo, a text and coordinates is more useful on a card
    df['rank'] = np.log1p(df['fame']) + 0.8 * (df['image'] != '') + 0.5 * (df['text'].str.len() > 40) + 0.7 * df['lat'].notna() \
        + 0.6 * (df['source'] == 'osm') + 0.4 * (df['level'] > 0) + 0.3 * (df['url'] != '')
    parts = [g.nlargest(KEEP[k], 'rank') for (_, k), g in df.groupby(['id', 'kind'], sort=False)]
    df = pd.concat(parts)
    links = file_links([i.replace('_', ' ') for i in df['image'] if i], 500)
    df['photo'] = [links.get(i.replace('_', ' '), ('',))[0] if i else '' for i in df['image']]
    df['tags'] = df['tags'].str.join(' ')
    df['text'] = [shorten(t) for t in df['text']]
    columns = ['id', 'kind', 'name', 'name_fr', 'name_es', 'lat', 'lon', 'level', 'address', 'hours', 'url', 'text', 'desc_en', 'desc_fr',
               'desc_es', 'fame', 'tags', 'indoor', 'photo', 'source']
    df[columns].to_csv(os.path.join(HERE, 'data', 'places.csv'), index=False)
    print(len(df), 'places,', (df['photo'] != '').sum(), 'photos')
    print(df.groupby('kind').size().to_dict())
    coffee = df[df['tags'].str.contains('coffee')].groupby('id').size().reindex(destinations.index).fillna(0)
    print('destinations with less than 4 coffee shops:', list(coffee[coffee < 4].index))


def shorten(text, n=230):
    # I cut at the end of a sentence when I can
    if len(text) <= n:
        return text
    cut = text[:n]
    end = max(cut.rfind('. '), cut.rfind('! '))
    return cut[:end + 1] if end > 90 else cut[:cut.rfind(' ')] + '...'


if __name__ == '__main__':
    main()
