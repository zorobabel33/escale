# Finds one nice photo for each destination: the main photo of the Wikipedia article of a famous
# place there. The photos stay on Wikimedia Commons, I only save the links in data/photos.csv.
# Run once from the project folder: venv/bin/python tools/get_photos.py
import os
import time

import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADERS = {'User-Agent': 'escale-student-project/1.0 (python requests)'}

PLACES = {
    'lisbon': 'Belém Tower', 'porto': 'Dom Luís I Bridge', 'madeira': 'Pico do Arieiro', 'algarve': 'Ponta da Piedade',
    'barcelona': 'Park Güell', 'madrid': 'Palacio de Cibeles', 'seville': 'Plaza de España, Seville',
    'valencia': 'Palau de les Arts Reina Sofía', 'granada': 'Alhambra', 'tenerife': 'Teide', 'laspalmas': 'Maspalomas Dunes',
    'palma': 'Palma Cathedral', 'paris': 'Eiffel Tower', 'nice': 'Promenade des Anglais', 'marseille': 'Calanques National Park',
    'chamonix': 'Aiguille du Midi', 'rome': 'Colosseum', 'florence': 'Florence Cathedral', 'venice': 'Grand Canal (Venice)',
    'naples': 'Mount Vesuvius', 'palermo': 'Palermo Cathedral', 'athens': 'Parthenon', 'santorini': 'Oia, Greece',
    'crete': 'Elafonissi', 'dubrovnik': 'Walls of Dubrovnik', 'split': "Diocletian's Palace", 'kotor': 'Bay of Kotor',
    'malta': 'Valletta', 'london': 'Tower Bridge', 'edinburgh': 'Edinburgh Castle', 'dublin': "Ha'penny Bridge",
    'amsterdam': 'Canals of Amsterdam', 'bruges': 'Bruges', 'berlin': 'Brandenburg Gate', 'munich': 'Marienplatz',
    'vienna': 'Schönbrunn Palace', 'innsbruck': 'Nordkette', 'salzburg': 'Hohensalzburg Fortress', 'prague': 'Charles Bridge',
    'budapest': 'Hungarian Parliament Building', 'krakow': 'Wawel Castle', 'zakopane': 'Morskie Oko', 'copenhagen': 'Nyhavn',
    'stockholm': 'Gamla stan', 'tromso': 'Tromsø', 'reykjavik': 'Kirkjufell', 'rovaniemi': 'Aurora',
    'istanbul': 'Hagia Sophia', 'antalya': 'Düden Waterfalls', 'marrakech': 'Jemaa el-Fnaa', 'essaouira': 'Essaouira',
    'djerba': 'Houmt El Souk', 'cairo': 'Giza pyramid complex', 'hurghada': 'Hurghada', 'capetown': 'Table Mountain',
    'zanzibar': 'Nungwi', 'mauritius': 'Le Morne Brabant', 'dubai': 'Burj Khalifa', 'tokyo': 'Sensō-ji', 'kyoto': 'Kinkaku-ji',
    'seoul': 'Gyeongbokgung', 'bangkok': 'Wat Arun', 'phuket': 'Phi Phi Islands', 'chiangmai': 'Wat Phra That Doi Suthep',
    'hanoi': 'Hạ Long Bay', 'bali': 'Tanah Lot', 'singapore': 'Marina Bay Sands', 'newyork': 'Manhattan',
    'miami': 'Miami Beach, Florida', 'montreal': 'Old Montreal', 'cancun': 'Cancún', 'mexicocity': 'Palacio de Bellas Artes',
    'rio': 'Sugarloaf Mountain', 'cartagena': 'Castillo San Felipe de Barajas', 'buenosaires': 'Caminito'}


def api(site, params):
    for _ in range(8):
        r = requests.get(f'https://{site}/w/api.php', headers=HEADERS, timeout=40,
                         params={**params, 'action': 'query', 'format': 'json', 'formatversion': 2})
        if r.status_code == 200:
            time.sleep(1.5)
            return r.json()['query']
        time.sleep(int(r.headers.get('retry-after', 15)) + 2)
    raise SystemExit('Wikimedia does not answer, try later')


def file_links(files, width):
    # file name -> (link of the photo at the good size, width / height, author)
    out = {}
    files = list(dict.fromkeys(files))
    for k in range(0, len(files), 50):
        q = api('commons.wikimedia.org', {'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata', 'iiurlwidth': width,
                                          'iiextmetadatafilter': 'LicenseShortName', 'titles': '|'.join('File:' + f for f in files[k:k + 50])})
        back = {n['to']: n['from'] for n in q.get('normalized', [])}
        for p in q['pages']:
            if 'imageinfo' in p:
                i = p['imageinfo'][0]
                name = back.get(p['title'], p['title'])[5:]
                out[name] = (i.get('thumburl') or i['url'], i['width'] / max(1, i['height']), i.get('descriptionurl', ''))
    return out


if __name__ == '__main__':
    names = list(PLACES.values())
    images = {}
    for k in range(0, len(names), 50):
        q = api('en.wikipedia.org', {'prop': 'pageimages', 'piprop': 'name', 'pilimit': 50, 'redirects': 1, 'titles': '|'.join(names[k:k + 50])})
        page = {p['title']: p.get('pageimage', '') for p in q['pages']}
        real = {r['from']: r['to'] for r in q.get('normalized', []) + q.get('redirects', [])}
        for n in names[k:k + 50]:
            images[n] = page.get(real.get(real.get(n, n), real.get(n, n)), '')
    links = file_links([i.replace('_', ' ') for i in images.values() if i], 1280)
    rows = []
    for dest, place in PLACES.items():
        url, shape, source = links.get(images[place].replace('_', ' '), ('', 0, ''))
        rows.append({'id': dest, 'place': place, 'photo': url, 'shape': round(shape, 2), 'source': source})
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, 'data', 'photos.csv'), index=False)
    print(df[(df['photo'] == '') | (df['shape'] < 1.2)][['id', 'place', 'shape']].to_string())
