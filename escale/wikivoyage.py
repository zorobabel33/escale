# Reads the pages of Wikivoyage, the free travel guide. Each place is written in a block like
# {{see | name=... | lat=... | long=... | content=...}}, so I can get a clean table from it.

import re

KINDS = ('see', 'do', 'eat', 'drink', 'sleep', 'buy')
LEVELS = {'budget': 1, 'mid-range': 2, 'splurge': 3}


def clean(text):
    text = re.sub(r'<!--.*?-{2}>', '', text, flags=re.S)
    text = re.sub(r'<ref.*?(/>|</ref>)', '', text, flags=re.S)
    text = re.sub(r'\[\[(?:File|Image):[^\]]*\]\]', '', text)
    text = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', text)
    text = re.sub(r'\[https?://\S+ ([^\]]*)\]', r'\1', text)
    text = re.sub(r'\[https?://\S+\]', '', text)
    text = re.sub(r'\{\{[^{}]*\}\}', '', text)
    text = re.sub(r"'{2,}", '', text)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = text.replace('&nbsp;', ' ').replace('&mdash;', ', ').replace('&ndash;', '-').replace('\u2014', ', ').replace('\u2013', '-')
    return re.sub(r'\s+', ' ', text).replace(' ,', ',').strip()


def templates(text):
    # finds every {{see|...}} {{eat|...}} block, with the title of the section where it is
    section = ''
    for m in re.finditer(r'^=+\s*([^=\n]+?)\s*=+\s*$|\{\{\s*(see|do|eat|drink|sleep|buy|listing)\s*(?=[|\n])', text, flags=re.M | re.I):
        if m.group(1):
            section = m.group(1).lower()
            continue
        depth, i = 0, m.start()
        while i < len(text):
            if text.startswith('{{', i):
                depth, i = depth + 1, i + 2
            elif text.startswith('}}', i):
                depth, i = depth - 1, i + 2
                if depth == 0:
                    break
            else:
                i += 1
        yield m.group(2).lower(), section, text[m.end():i - 2]


def fields(block):
    # a | inside a link or an inner template doesn't separate two fields
    block = re.sub(r'\[\[[^\]]*\]\]|\{\{[^{}]*\}\}', lambda m: m.group(0).replace('|', '\x00'), block)
    out = {}
    for part in block.split('|'):
        key, eq, value = part.partition('=')
        if eq:
            out[key.strip().lower()] = value.replace('\x00', '|').strip()
    return out


def listings(page):
    for kind, section, block in templates(page):
        f = fields(block)
        kind = f.get('type', '').lower() if kind == 'listing' else kind
        name = clean(f.get('name', ''))
        if kind not in KINDS or not name:
            continue
        try:
            lat, lon = float(f.get('lat', '')), float(f.get('long', ''))
        except ValueError:
            lat = lon = None
        image = clean(f.get('image', '')).replace('File:', '')
        yield {'kind': kind, 'name': name, 'section': section, 'lat': lat, 'lon': lon, 'level': LEVELS.get(section, 0),
               'address': clean(f.get('address', '')), 'hours': clean(f.get('hours', ''))[:90], 'price': clean(f.get('price', ''))[:60],
               'url': f.get('url', '') if f.get('url', '').startswith('http') else '',
               'image': image, 'wikidata': clean(f.get('wikidata', '')), 'text': clean(f.get('content', f.get('description', '')))[:600]}


def intro(text):
    # text of the guide without the listings: I use it to compare the destinations (TF-IDF)
    text = re.sub(r'\{\{[^{}]*\}\}', '', text)
    text = re.sub(r'\{\{[^{}]*\}\}', '', text)
    start = clean(re.split(r'^==[^=]', text, maxsplit=1, flags=re.M)[0])
    parts = re.split(r'^==\s*([^=]+?)\s*==\s*$', text, flags=re.M)
    useful = [parts[i + 1] for i in range(1, len(parts) - 1, 2) if parts[i].lower() in ('understand', 'see', 'do', 'eat', 'drink', 'buy')]
    return start[:900], clean(' '.join(useful))[:15000]
