# Some guides of Wikivoyage are short or put the places in other pages (New York has one page per
# borough, Santorini and Phuket one page per village). For these destinations the day by day plan
# was empty, so this script adds famous places around the center with the Wikipedia "geosearch"
# (articles that have coordinates near a point) and Wikidata (how famous, names in French and Spanish).
# It also gives coordinates to the places of the guide that have a Wikidata id but no coordinates.
# Run once after get_places.py: venv/bin/python tools/get_more_places.py  (writes data/places_more.csv)
# then run tools/build_places.py again.
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
from get_places import WIKIDATA, api  # noqa: E402  (same cache and same waiting rules)

WIKIPEDIA = 'https://en.wikipedia.org/w/api.php'
ENOUGH = 20          # under this number of places to see with coordinates, I add more

# words in the short description of the article: is it a place for a visitor or not?
GOOD = re.compile(r'museum|church|cathedral|basilica|castle|palace|park|beach|monument|memorial|temple|shrine|mosque|synagogue|fort|tower|bridge|'
                  r'square|market|garden|archaeolog|ruin|lighthouse|monastery|abbey|gallery|zoo|aquarium|island|lake|waterfall|mountain|volcano|'
                  r'viewpoint|theatre|theater|opera|landmark|statue|old town|harbou?r|bay|lagoon|cave|canyon|gorge|historic|heritage|skyscraper|'
                  r'observation|walls?\b|gate\b|medina|souk|citadel|fountain|promenade|pier', re.I)
BAD = re.compile(r'station|school|universit|college|company|hospital|airport|street|road|avenue|neighbo|district|municipal|village|electoral|'
                 r'football|stadium|arena|hotel|bank|consulat|embass|band\b|film|novel|song|album|person|politician|actor|singer|'
                 r'shopping (mall|centre|center)|office|headquarters|apartment|residential|condominium|ship|disaster|attack|battle|riot|'
                 r'cemetery|prison|parliament constituency|census|suburb|ward\b|county|province|region|river\b|road|highway|metro|subway|bombing|protest|movement|'
                 r'commission|insurance|financial|demolished|destroyed|former|defunct|proposed|planned|event|volcanic arc|submarine|underwater|photograph|commercial', re.I)
BAD_TITLE = re.compile(r'volcanic arc|hotel|bank|insurance|occupy|explosion|archives|^\d+ |building$|district, ', re.I)


# Manhattan is too dense: 300 articles only cover the south of the island, so I add Midtown and Central Park
EXTRA_CENTERS = {'newyork': [(40.758, -73.985), (40.779, -73.963)]}


def near(lat, lon, extra=()):
    # the search gives the closest articles first, so in a big city one point only sees the center:
    # I also look 5 km to the north, south, east and west
    out = {}
    for dlat, dlon in ((0, 0), (0.045, 0), (-0.045, 0), (0, 0.06), (0, -0.06)):
        data = api(WIKIPEDIA, {'action': 'query', 'list': 'geosearch', 'gscoord': f'{lat + dlat:.4f}|{lon + dlon:.4f}', 'gsradius': 10000, 'gslimit': 300})
        for g in data.get('query', {}).get('geosearch', []):
            out.setdefault(g['title'], (g['lat'], g['lon']))
    for a, b in extra:
        data = api(WIKIPEDIA, {'action': 'query', 'list': 'geosearch', 'gscoord': f'{a}|{b}', 'gsradius': 3000, 'gslimit': 300})
        for g in data.get('query', {}).get('geosearch', []):
            out.setdefault(g['title'], (g['lat'], g['lon']))
    return out


def describe(titles):
    # short description and Wikidata id of each article, 50 at a time
    out = {}
    for k in range(0, len(titles), 50):
        data = api(WIKIPEDIA, {'action': 'query', 'prop': 'description|pageprops', 'ppprop': 'wikibase_item', 'titles': '|'.join(titles[k:k + 50])})
        for p in data.get('query', {}).get('pages', []):
            out[p['title']] = (p.get('description', ''), p.get('pageprops', {}).get('wikibase_item', ''))
    return out


def wikidata(ids):
    out = {}
    for k in range(0, len(ids), 50):
        data = api(WIKIDATA, {'action': 'wbgetentities', 'ids': '|'.join(ids[k:k + 50]),
                              'props': 'labels|descriptions|claims|sitelinks', 'languages': 'en|fr|es'})
        for q, e in data.get('entities', {}).items():
            claims = e.get('claims', {})

            def value(p, claims=claims):
                try:
                    return claims[p][0]['mainsnak']['datavalue']['value']
                except (KeyError, IndexError):
                    return None
            row = {'fame': sum(1 for s in e.get('sitelinks', {}) if s.endswith('wiki')), 'image': value('P18') or ''}
            where = value('P625')
            if where:
                row['lat'], row['lon'] = where['latitude'], where['longitude']
            for lang in ('fr', 'es'):
                row['name_' + lang] = e.get('labels', {}).get(lang, {}).get('value', '')
            for lang in ('en', 'fr', 'es'):
                row['desc_' + lang] = e.get('descriptions', {}).get(lang, {}).get('value', '')
            out[q] = row
    return out


def main():
    destinations = pd.read_csv(os.path.join(HERE, 'data', 'destinations.csv'), sep='|', keep_default_na=False)
    places = pd.read_csv(os.path.join(HERE, 'data', 'places_all.csv'), keep_default_na=False, low_memory=False)
    for c in ('lat', 'lon'):
        places[c] = pd.to_numeric(places[c], errors='coerce')

    # 1. coordinates from Wikidata for the places of the guide that have none
    missing = places[places['lat'].isna() & places['wikidata'].str.match(r'Q\d+$')]
    info = wikidata(sorted(missing['wikidata'].unique()))
    fixed = []
    for i, q in zip(missing.index, missing['wikidata']):
        if 'lat' in info.get(q, {}):
            fixed.append({'row': i, 'lat': info[q]['lat'], 'lon': info[q]['lon']})
    print('coordinates found for', len(fixed), 'places of the guides', flush=True)

    # 2. more places for the destinations with a poor guide
    rows = []
    for _, d in destinations.iterrows():
        mine = places[places['id'] == d['id']]
        mine = mine.drop(index=[f['row'] for f in fixed if f['row'] in mine.index])
        count = (mine['kind'].isin(['see', 'do']) & mine['lat'].notna()).sum() + sum(1 for f in fixed if places.at[f['row'], 'id'] == d['id']
                                                                                    and places.at[f['row'], 'kind'] in ('see', 'do'))
        if count >= ENOUGH:
            continue
        found = near(d['lat'], d['lon'], EXTRA_CENTERS.get(d['id'], ()))
        text = describe(list(found))
        keep = [(t, desc, q) for t, (desc, q) in text.items() if q and GOOD.search(desc + ' ' + t) and not BAD.search(desc) and not BAD_TITLE.search(t)
                and t not in (d['page'], d['en'])]
        extra = wikidata([q for _, _, q in keep])
        new = []
        for title, desc, q in keep:
            e = extra.get(q, {})
            if title in set(places['name']) or e.get('fame', 0) < 3:
                continue
            lat, lon = found[title]
            new.append({'id': d['id'], 'kind': 'see', 'name': re.sub(r' \(.*\)$', '', title), 'section': 'see', 'lat': lat, 'lon': lon, 'level': 0,
                        'address': '', 'hours': '', 'price': '', 'url': '', 'wikidata': q, 'text': desc[:1].upper() + desc[1:] + '.' if desc else '',
                        **{k: v for k, v in e.items() if k not in ('lat', 'lon')}})
        new = sorted(new, key=lambda x: -x['fame'])[:40 + 20 * (d['id'] in EXTRA_CENTERS)]
        rows += new
        print(d['id'], 'had', count, 'places to see, added', len(new), flush=True)

    pd.DataFrame(fixed).to_csv(os.path.join(HERE, 'data', 'places_coords.csv'), index=False)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'data', 'places_more.csv'), index=False)
    print('done', len(rows))


if __name__ == '__main__':
    main()
