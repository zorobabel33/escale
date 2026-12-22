from datetime import date

import pytest

from escale.dates import read_dates
from escale.nlu import normalize

TODAY = date(2026, 12, 16)


@pytest.mark.parametrize('text', ['something warm for New Year', "new year's eve in Lisbon", 'for the new years',
                                  'Nouvel An à Lisbonne', 'nochevieja en la playa'])
def test_new_year_is_the_29_of_december(text):
    # "new year" at the end of a sentence was missed: the pattern needed a space after "year"
    assert read_dates(normalize(text), TODAY)['start'] == date(2026, 12, 29)


def test_a_word_that_starts_like_new_year_is_not_a_date():
    assert 'start' not in read_dates(normalize('my new yearly budget'), TODAY)
