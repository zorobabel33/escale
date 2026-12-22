# Asks Wikimedia Commons for the author and the licence of every photo of the data (the 75 destinations
# and the places), and saves them in data/photo_credits.csv. The site shows them next to the photos.
# Run once from the project folder (after get_photos.py and build_places.py):
#     venv\Scripts\python tools\get_photo_credits.py
import os
import re
import sys
import time
from html import unescape

import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from escale.credits import commons_file  # noqa: E402

HEADERS = {'User-Agent': 'escale-student-project/1.0 (python requests)'}


def api(params):
    for _ in range(8):
        r = requests.get('https://commons.wikimedia.org/w/api.php', headers=HEADERS, timeout=40,
                         params={**params, 'action': 'query', 'format': 'json', 'formatversion': 2})
        if r.status_code == 200:
            time.sleep(1.0)            # one request per second, Wikimedia asks to be gentle
            return r.json()['query']
        time.sleep(int(r.headers.get('retry-after', 15)) + 2)
    raise SystemExit('Wikimedia does not answer, try later')


def plain(text):
    # the author is HTML (a link to a user page, sometimes a table): only the visible words
    text = unescape(re.sub(r'<[^>]+>', ' ', text or ''))
    return re.sub(r'\s+', ' ', text).strip()[:120]


def credits(files):
    rows = []
    for k in range(0, len(files), 50):
        batch = files[k:k + 50]
        q = api({'prop': 'imageinfo', 'iiprop': 'extmetadata', 'iiextmetadatafilter': 'Artist|LicenseShortName',
                 'titles': '|'.join('File:' + f for f in batch), 'redirects': 1})
        back = {n['to']: n['from'] for n in q.get('normalized', [])}
        back.update({r['to']: back.get(r['from'], r['from']) for r in q.get('redirects', [])})
        for p in q['pages']:
            meta = p.get('imageinfo', [{}])[0].get('extmetadata', {})
            name = back.get(p['title'], p['title'])[len('File:'):]
            rows.append({'file': name, 'author': plain(meta.get('Artist', {}).get('value')),
                         'license': plain(meta.get('LicenseShortName', {}).get('value'))})
        print(f'{min(k + 50, len(files))} / {len(files)}', end='\r')
    return pd.DataFrame(rows)


def write_list(photos):
    # docs/PHOTO_CREDITS.md: the photo of each destination with its author, licence and Commons page
    table = pd.read_csv(os.path.join(HERE, 'data', 'photo_credits.csv'), keep_default_na=False).set_index('file')
    names = pd.read_csv(os.path.join(HERE, 'data', 'destinations.csv'), sep='|', keep_default_na=False).set_index('id')['en']
    lines = ['# Photo credits', '',
             'The photos of the destinations come from Wikimedia Commons and stay there (the site only links them).',
             'The photos of the places show their author and licence in a tooltip; `data/photo_credits.csv` has all of them.', '',
             '| Destination | Photo | Author | Licence |', '|---|---|---|---|']
    for r in photos.to_dict('records'):
        name = commons_file(r['source'])
        author, license = table.loc[name, ['author', 'license']] if name in table.index else ('', '')
        lines.append(f"| {names.get(r['id'], r['id'])} | [{r['place']}]({r['source']}) | {author.replace('|', '/') or 'unknown'} | {license} |")
    with open(os.path.join(HERE, 'docs', 'PHOTO_CREDITS.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    photos = pd.read_csv(os.path.join(HERE, 'data', 'photos.csv'), keep_default_na=False)
    if '--list' not in sys.argv:            # --list: only write docs/PHOTO_CREDITS.md again, without asking Commons
        places = pd.read_csv(os.path.join(HERE, 'data', 'places.csv'), keep_default_na=False)
        urls = list(photos['source']) + list(places['photo'])
        files = list(dict.fromkeys(f for f in map(commons_file, urls) if f))
        table = credits(files)
        table.to_csv(os.path.join(HERE, 'data', 'photo_credits.csv'), index=False)
        print(f'\n{len(table)} files, {(table["author"] != "").sum()} with an author, {(table["license"] != "").sum()} with a licence')
    write_list(photos)
