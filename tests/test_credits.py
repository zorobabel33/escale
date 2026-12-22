import pandas as pd

from escale.credits import DATA, Credits, commons_file

THUMB = ('https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6d/Pavilh%C3%A3o_Atl%C3%A2ntico_-_dynamosquito.jpg/'
         '500px-Pavilh%C3%A3o_Atl%C3%A2ntico_-_dynamosquito.jpg?utm_source=commons.wikimedia.org')


def test_file_name_from_every_kind_of_link():
    assert commons_file(THUMB) == 'Pavilhão Atlântico - dynamosquito.jpg'
    assert commons_file('https://upload.wikimedia.org/wikipedia/commons/a/ab/Some_photo.JPG') == 'Some photo.JPG'
    assert commons_file('https://commons.wikimedia.org/wiki/Special:FilePath/Oslo%20Opera.jpg?width=500') == 'Oslo Opera.jpg'
    assert commons_file('https://commons.wikimedia.org/wiki/File:Torre_Bel%C3%A9m_April_2009-4a.jpg') == 'Torre Belém April 2009-4a.jpg'
    assert commons_file('') == ''


def test_every_destination_photo_has_a_licence():
    credits = Credits()
    photos = pd.read_csv(f'{DATA}/photos.csv', keep_default_na=False)
    for url in photos['source']:
        author, license, page = credits.of(url)
        assert license and page.startswith('https://commons.wikimedia.org/wiki/File:'), url
        assert author or license in ('Public domain', 'CC0'), url


def test_unknown_photo_still_credits_commons():
    assert Credits().text('https://commons.wikimedia.org/wiki/Special:FilePath/Not_in_the_table.jpg') == 'Photo: Wikimedia Commons'
