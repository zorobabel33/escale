# When the user wants a city that is not in my list ("I want to go to Oslo"), I build it during
# the conversation: position with Open-Meteo, places with Wikivoyage, climate of the last year.

import re
from urllib.parse import quote

import numpy as np
import pandas as pd

from . import meaning, online
from .nlu import TASTES
from .spots import is_indoor, make_tags
from .wikivoyage import intro, listings

COLUMNS = ['id', 'kind', 'name', 'name_fr', 'name_es', 'lat', 'lon', 'level', 'address', 'hours', 'url', 'text', 'desc_en', 'desc_fr', 'desc_es',
           'fame', 'tags', 'indoor', 'photo', 'source']


def guide(name):
    data = online.get('https://en.wikivoyage.org/w/api.php', action='query', prop='revisions', rvprop='content', rvslots='main', redirects=1,
                      titles=name, format='json', formatversion=2)
    try:
        page = data['query']['pages'][0]
        return page['revisions'][0]['slots']['main']['content']
    except (KeyError, IndexError, TypeError):
        pass
    # the title can be written another way ("Hoi An" is "Hội An"): I take the first result of the search
    found = online.get('https://en.wikivoyage.org/w/api.php', action='query', list='search', srsearch=name, srlimit=1, format='json', formatversion=2)
    try:
        title = found['query']['search'][0]['title']
    except (KeyError, IndexError, TypeError):
        return None
    return guide(title) if title != name else None


def district_guides(city, text):
    # the guide of a big city is cut in districts ("Oslo/Sentrum"), the places are in these pages
    names = list(dict.fromkeys(x.strip() for x in re.findall(r'\[\[(' + re.escape(city) + r'/[^|\]#]+)', text)))[:20]
    if not names:
        return []
    data = online.get('https://en.wikivoyage.org/w/api.php', action='query', prop='revisions', rvprop='content', rvslots='main', redirects=1,
                      titles='|'.join(names), format='json', formatversion=2) or {}
    return [p['revisions'][0]['slots']['main']['content'] for p in data.get('query', {}).get('pages', []) if 'revisions' in p]


def add_fame(places):
    # how many Wikipedias talk about the place, and its photo, like for my own cities
    places['fame'] = 0
    ids = [q for k, q in zip(places['kind'], places['wikidata']) if k in ('see', 'do') and re.fullmatch(r'Q\d+', q)]
    ids = list(dict.fromkeys(ids))[:150]
    for k in range(0, len(ids), 50):
        data = online.get('https://www.wikidata.org/w/api.php', action='wbgetentities', ids='|'.join(ids[k:k + 50]), props='sitelinks|claims', format='json') or {}
        for q, e in data.get('entities', {}).items():
            rows = places['wikidata'] == q
            places.loc[rows, 'fame'] = sum(1 for s in e.get('sitelinks', {}) if s.endswith('wiki'))
            try:
                image = e['claims']['P18'][0]['mainsnak']['datavalue']['value']
                places.loc[rows & (places['image'] == ''), 'image'] = image
            except (KeyError, IndexError):
                pass
    places['photo'] = ['https://commons.wikimedia.org/wiki/Special:FilePath/' + quote(x) + '?width=500' if x else '' for x in places['image']]


def coffee_shops(lat, lon):
    # one request to OpenStreetMap, the cafes with the most details first
    data = online.get('https://nominatim.openstreetmap.org/search', amenity='cafe', viewbox=f'{lon - 0.027},{lat + 0.02},{lon + 0.027},{lat - 0.02}', bounded=1,
                      format='jsonv2', extratags=1, addressdetails=1, limit=40) or []
    data = [c for c in data if c.get('name') and c.get('type') == 'cafe' and 'starbucks' not in c['name'].lower()]
    data.sort(key=lambda c: -len(c.get('extratags') or {}))
    out = []
    for c in data[:14]:
        more, a = c.get('extratags') or {}, c.get('address', {})
        out.append({'kind': 'drink', 'section': 'coffee', 'name': c['name'], 'lat': c['lat'], 'lon': c['lon'], 'text': '', 'image': '', 'wikidata': '', 'level': 0,
                    'address': f"{a.get('road', '')} {a.get('house_number', '')}".strip(), 'hours': more.get('opening_hours', '')[:90],
                    'url': more.get('website', '')})
    return out


def climate(lat, lon):
    data = online.get('https://archive-api.open-meteo.com/v1/archive', latitude=lat, longitude=lon, timezone='auto', start_date='2024-01-01', end_date='2024-12-31',
                      daily='temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration,snowfall_sum')
    if not data or 'daily' not in data:
        return None
    df = pd.DataFrame(data['daily'])
    g = df.groupby(pd.to_datetime(df['time']).dt.month)
    out = pd.DataFrame({'tmax': g['temperature_2m_max'].mean(), 'tmin': g['temperature_2m_min'].mean(),
                        'rain_days': g['precipitation_sum'].apply(lambda x: (x >= 1).mean() * 30), 'sun_hours': g['sunshine_duration'].mean() / 3600,
                        'snow_cm': g['snowfall_sum'].mean() * 30}).round(1)
    return out if len(out) == 12 else None


def photo_of(name):
    data = online.get('https://en.wikipedia.org/api/rest_v1/page/summary/' + name.replace(' ', '_'))
    return ((data or {}).get('originalimage') or {}).get('source', '')


def add_city(bot, name):
    """Adds the city to the tables of this conversation and returns its id, or None."""
    city = online.find_city(name)
    if not city:
        return None
    dest = 'new_' + str(city['id'])
    if dest in bot.rec.d.index:
        return dest
    text = guide(city['name']) or guide(name)
    if not text:
        return None
    places = pd.DataFrame([p for page in [text] + district_guides(city['name'], text) for p in listings(page)])
    if len(places) < 8:
        return None
    places = pd.concat([places, pd.DataFrame(coffee_shops(city['latitude'], city['longitude']))], ignore_index=True).drop_duplicates('name')
    places = places.reset_index(drop=True)
    weather = climate(city['latitude'], city['longitude'])
    if weather is None:
        return None
    for c in COLUMNS:
        if c not in places:
            places[c] = ''
    places['id'], places['source'] = dest, 'wikivoyage'
    add_fame(places)
    places['tags'] = [make_tags(k, n, t, s) for k, n, t, s in zip(places['kind'], places['name'], places['text'], places['section'])]
    places['indoor'] = [is_indoor(k, n, t) for k, n, t in zip(places['kind'], places['name'], places['text'])]
    places[['lat', 'lon']] = places[['lat', 'lon']].apply(pd.to_numeric)

    # the tastes come from the number of places of each type, compared with the size of the guide
    count = places['tags'].explode().value_counts()
    start, body = intro(text)
    row = {'page': city['name'], 'en': city['name'], 'fr': name, 'es': name, 'country': city.get('country_code', ''), 'country_name': city.get('country', ''),
           'region': 'other', 'lat': city['latitude'], 'lon': city['longitude'], 'iata': city['name'], 'cost': 110, 'photo': photo_of(city['name']),
           'place': city['name'], 'source': '', 'intro': start, 'text': body}
    row.update({t: int(np.clip(round(count.get(t, 0) / len(places) * 12), 0, 5)) for t in TASTES})

    # new tables for this visitor only, the shared ones are not changed
    rec = object.__new__(type(bot.rec))
    rec.__dict__.update(bot.rec.__dict__)
    rec.d = pd.concat([bot.rec.d, pd.DataFrame([row], index=[dest])])
    weather.index = pd.MultiIndex.from_product([[dest], range(1, 13)], names=['id', 'month'])
    rec.climate = pd.concat([bot.rec.climate, weather])
    rec.matrix = rec.d[TASTES].to_numpy(float) / 5
    from scipy.sparse import vstack
    rec.text = vstack([bot.rec.text, bot.rec.tfidf.transform([start + ' ' + body])]).tocsr()
    if rec.sbert is not None:
        new = meaning.guide_vectors(rec.sbert, start + ' ' + body)
        rec.passages = np.vstack([bot.rec.passages, new])
        rec.owner = np.concatenate([bot.rec.owner, np.full(len(new), len(bot.rec.d))])
    rec.fame = pd.concat([bot.rec.fame, pd.Series([0.5], index=[dest])])
    bot.rec = rec
    bot.spots = type(bot.spots)({**bot.spots.places, dest: places[COLUMNS]}, rec.d)
    return dest
