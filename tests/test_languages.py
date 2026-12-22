import numpy as np

from escale import meaning, recommender
from escale.data import load_climate, load_destinations

# the same wish in English, French and Spanish (a part of experiments/measure_languages.py)
WISHES = [
    ('history and food in May for two', 'histoire et gastronomie en mai, on est deux', 'historia y comida en mayo, somos dos'),
    ('museums and art in October', 'musées et art en octobre', 'museos y arte en octubre'),
    ('skiing in February for four', 'du ski en février pour quatre', 'esquí en febrero para cuatro'),
    ('a romantic weekend in April', 'un week-end romantique en avril', 'un fin de semana romántico en abril'),
    ('ancient ruins and temples in September', 'ruines antiques et temples en septembre', 'ruinas antiguas y templos en septiembre'),
]


def top3(bot, text):
    b = bot.new_conversation()
    b.answer(text)
    ranked = b.rec.rank(b.trip, top=3)
    return list(ranked['id']), float(ranked['text'].mean())


def test_the_language_does_not_change_the_ideas(bot):
    # before: the words were only used in English, the text part was about 0 in French and Spanish
    # and "ruines antiques" gave Prague, Krakow, Berlin instead of Rome, Granada, Istanbul
    assert bot.rec.sbert is not None, 'the multilingual model is not loaded'
    same = {'fr': [], 'es': []}
    for en, fr, es in WISHES:
        (top_en, text_en), (top_fr, text_fr), (top_es, text_es) = top3(bot, en), top3(bot, fr), top3(bot, es)
        same['fr'].append(len(set(top_en) & set(top_fr)) / 3)
        same['es'].append(len(set(top_en) & set(top_es)) / 3)
        assert min(text_fr, text_es) > 0.2, f'the text part is empty in French or Spanish for {en!r}'
    assert np.mean(same['fr']) >= 0.8 and np.mean(same['es']) >= 0.8


def test_tf_idf_is_the_fallback_without_the_model(monkeypatch):
    # without sentence-transformers (or without the vectors of the guides) the bot must still work
    monkeypatch.setattr(meaning, 'load_model', lambda: None)
    rec = recommender.Recommender(load_destinations(), load_climate())
    assert rec.sbert is None
    words = 'ancient ruins and temples'
    old = (rec.text @ rec.tfidf.transform([words]).T).toarray().ravel()
    assert np.allclose(rec.text_scores(words), old / old.max())      # exactly the TF-IDF part of the original code
