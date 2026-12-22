# Author and licence of the photos. The photos stay on Wikimedia Commons; their licences (CC BY, CC BY-SA...)
# ask to name the author and the licence next to the photo. tools/get_photo_credits.py saved them once
# in data/photo_credits.csv; the cities added during the chat only get a link to their Commons page.
import os
import re
from urllib.parse import quote, unquote

import pandas as pd

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')


def commons_file(url):
    """The file name of a Commons photo, from the three kinds of links of our data:
    .../commons/thumb/a/ab/Name.jpg/500px-Name.jpg, .../commons/a/ab/Name.jpg, .../Special:FilePath/Name.jpg,
    or the page .../wiki/File:Name.jpg"""
    if not url:
        return ''
    path = url.split('?')[0]
    for pattern in (r'/commons/thumb/[0-9a-f]/[0-9a-f]{2}/([^/]+)/', r'/commons/[0-9a-f]/[0-9a-f]{2}/([^/]+)$',
                    r'Special:FilePath/([^/]+)$', r'/wiki/File:([^/]+)$'):
        m = re.search(pattern, path)
        if m:
            return unquote(m.group(1)).replace('_', ' ')
    return ''


def page_of(name):
    return 'https://commons.wikimedia.org/wiki/File:' + quote(name.replace(' ', '_')) if name else ''


class Credits:
    def __init__(self):
        path = os.path.join(DATA, 'photo_credits.csv')
        table = pd.read_csv(path, keep_default_na=False) if os.path.exists(path) else pd.DataFrame(columns=['file', 'author', 'license'])
        self.table = {r['file']: (r['author'], r['license']) for r in table.to_dict('records')}

    def of(self, url):
        """(author, licence, page on Commons) of a photo; author and licence are empty when unknown."""
        name = commons_file(url)
        author, license = self.table.get(name, ('', ''))
        return author, license, page_of(name)

    def text(self, url):
        # "Photo: author, licence (Wikimedia Commons)", or only the source when we do not know more
        author, license, _ = self.of(url)
        if len(author) > 60:            # some authors write a whole sentence
            author = author[:57].rsplit(' ', 1)[0] + '...'
        parts = [x for x in (author, license) if x]
        return 'Photo: ' + ', '.join(parts) + ' (Wikimedia Commons)' if parts else 'Photo: Wikimedia Commons'
