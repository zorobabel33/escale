# Collects the places of each destination from Wikivoyage (free travel guide, CC BY-SA):
# things to see and do, restaurants, cafes, bars and hotels, with their coordinates.
# The short descriptions in French and Spanish and some photos come from Wikidata.
# Run once from the project folder: venv/bin/python tools/get_places.py
# It writes data/places_all.csv and data/guides.csv, then run tools/build_places.py
import json
import os
import re
import sys
import time

import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from escale.wikivoyage import KINDS, intro, listings  # noqa: E402

CACHE = os.path.join(HERE, 'data', 'wiki_raw')
VOYAGE = 'https://en.wikivoyage.org/w/api.php'
WIKIDATA = 'https://www.wikidata.org/w/api.php'
SESSION = requests.Session()
SESSION.headers['User-Agent'] = 'escale-student-project/1.0 (python requests)'



def api(url, params):
    # small cache on disk, so I can run the script again without asking the same pages
    name = re.sub(r'\W+', '_', json.dumps(params, sort_keys=True))
    path = os.path.join(CACHE, f'{name[:90]}_{abs(hash_text(name)) % 10**9}.json')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    for attempt in range(8):
        wait = 15
        try:
            r = SESSION.get(url, params={**params, 'format': 'json', 'formatversion': 2}, timeout=60)
            if r.status_code == 200 and 'error' not in r.json():
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(r.text)
                time.sleep(1.5)
                return r.json()
            # Wikimedia tells me how long I have to wait when I ask too much
            wait = int(r.headers.get('retry-after', wait)) + 2
        except requests.RequestException:
            pass
        time.sleep(wait)
    print('gave up:', params, flush=True)
    return {}


def hash_text(text):
    # python changes hash() at each run, so I need my own
    h = 7
    for c in text:
        h = (h * 31 + ord(c)) % (2 ** 61)
    return h


PAGES = {}


def load_pages(titles):
    # 10 pages in each request, it is faster and nicer for their server
    titles = [t for t in dict.fromkeys(titles) if t not in PAGES]
    for k in range(0, len(titles), 10):
        part = titles[k:k + 10]
        query = api(VOYAGE, {'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main',
                             'redirects': 1, 'titles': '|'.join(part)}).get('query', {})
        text = {p['title']: p['revisions'][0]['slots']['main']['content'] for p in query.get('pages', []) if 'revisions' in p}
        real = {r['from']: r['to'] for r in query.get('normalized', []) + query.get('redirects', [])}
        for t in part:
            name = real.get(t, t)
            PAGES[t] = text.get(real.get(name, name), '')
        print('pages', k + len(part), '/', len(titles), flush=True)


def page_text(title):
    return PAGES.get(title, '')


def districts(title):
    # the guides of the big cities are cut in districts: "Lisbon/Alfama", "Lisbon/Baixa"...
    links = re.findall(r'\[\[(' + re.escape(title) + r'/[^|\]#]+)', page_text(title))
    return list(dict.fromkeys(x.strip().replace('_', ' ') for x in links))


def add_wikidata(df):
    ids = sorted(i for i in df['wikidata'].unique() if re.fullmatch(r'Q\d+', i))
    info = {}
    for k in range(0, len(ids), 50):
        data = api(WIKIDATA, {'action': 'wbgetentities', 'ids': '|'.join(ids[k:k + 50]),
                              'props': 'labels|descriptions|claims|sitelinks', 'languages': 'en|fr|es'})
        for q, e in data.get('entities', {}).items():
            row = {}
            for lang in ('fr', 'es'):
                row['name_' + lang] = e.get('labels', {}).get(lang, {}).get('value', '')
            for lang in ('en', 'fr', 'es'):
                row['desc_' + lang] = e.get('descriptions', {}).get(lang, {}).get('value', '')
            try:
                row['p18'] = e['claims']['P18'][0]['mainsnak']['datavalue']['value']
            except (KeyError, IndexError):
                row['p18'] = ''
            # number of Wikipedia languages about this place: a good measure of how famous it is
            row['fame'] = sum(1 for s in e.get('sitelinks', {}) if s.endswith('wiki'))
            info[q] = row
        print('wikidata', k, len(ids), flush=True)
    extra = pd.DataFrame([info.get(q, {}) for q in df['wikidata']], index=df.index)
    df = df.join(extra)
    df['fame'] = df['fame'].fillna(0).astype(int)
    df = df.fillna({c: '' for c in df.columns if c not in ('lat', 'lon')})
    df['image'] = [a or b for a, b in zip(df['image'], df['p18'])]
    return df.drop(columns='p18')


if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    destinations = pd.read_csv(os.path.join(HERE, 'data', 'destinations.csv'), sep='|', keep_default_na=False)
    rows, guides = [], []
    load_pages(destinations['page'])
    load_pages([x for page in destinations['page'] for x in districts(page)])
    for _, d in destinations.iterrows():
        start, body = intro(page_text(d['page']))
        pages = [d['page']] + districts(d['page'])
        found = [dict(p, id=d['id']) for page in pages for p in listings(page_text(page))]
        rows += found
        guides.append({'id': d['id'], 'intro': start, 'text': body + ' ' + ' '.join(p['text'] for p in found if p['kind'] != 'sleep')[:25000]})
        n = {k: sum(p['kind'] == k for p in found) for k in KINDS}
        print(d['id'], len(pages), n, len(start), flush=True)
    places = pd.DataFrame(rows).drop_duplicates(['id', 'kind', 'name'])
    places = add_wikidata(places)
    places.to_csv(os.path.join(HERE, 'data', 'places_all.csv'), index=False)
    pd.DataFrame(guides).to_csv(os.path.join(HERE, 'data', 'guides.csv'), index=False)
    print('done', len(places))
