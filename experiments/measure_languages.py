"""Does the language change the recommendation? The same 10 wishes written in English, French and
Spanish: mean text score (s_text) of the top 3, and how many of the 3 ideas are the same as in English.
Run from the root:  venv\Scripts\python experiments\measure_languages.py"""
import os
import sys

import numpy as np
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def no_network(*args, **kwargs):
    raise requests.ConnectionError('no network: the result must not depend on the live forecast')


requests.get = no_network
requests.Session.request = no_network
from escale.dialogue import TravelBot  # noqa: E402

REQUESTS = [
    ('history and food in May for two', "histoire et gastronomie en mai, on est deux", 'historia y comida en mayo, somos dos'),
    ('a beach holiday in July with the kids', 'des vacances à la plage en juillet avec les enfants', 'vacaciones de playa en julio con los niños'),
    ('museums and art in October', 'musées et art en octobre', 'museos y arte en octubre'),
    ('hiking and nature in June', 'randonnée et nature en juin', 'senderismo y naturaleza en junio'),
    ('nightlife and party in August', 'vie nocturne et fête en août', 'vida nocturna y fiesta en agosto'),
    ('skiing in February for four', 'du ski en février pour quatre', 'esquí en febrero para cuatro'),
    ('a romantic weekend in April', 'un week-end romantique en avril', 'un fin de semana romántico en abril'),
    ('coffee shops and shopping in March', 'coffee shops et shopping en mars', 'cafeterías y compras en marzo'),
    ('relax and spa in November', 'détente et spa en novembre', 'relax y spa en noviembre'),
    ('ancient ruins and temples in September', 'ruines antiques et temples en septembre', 'ruinas antiguas y templos en septiembre'),
]

bot = TravelBot(internet=False)
print('text part:', 'multilingual SBERT' if bot.rec.sbert is not None else 'TF-IDF (English guides)')
rows = []
for triple in REQUESTS:
    tops, texts = [], []
    for text in triple:
        b = bot.new_conversation()
        b.answer(text)
        ranked = b.rec.rank(b.trip, top=3)
        tops.append(list(ranked['id']))
        texts.append(float(ranked['text'].mean()) if len(ranked) else 0.0)
    rows.append((triple[0], texts, tops))
    print(f'{triple[0]:<40} s_text en/fr/es = {texts[0]:.2f}/{texts[1]:.2f}/{texts[2]:.2f}  '
          f'same as English: fr {len(set(tops[0]) & set(tops[1]))}/3, es {len(set(tops[0]) & set(tops[2]))}/3  '
          f'en={tops[0]} fr={tops[1]} es={tops[2]}')

print('\nmean s_text of the top 3 (en, fr, es):', [round(float(np.mean([r[1][k] for r in rows])), 3) for k in range(3)])
print('mean share of the top 3 that is the same as in English: fr',
      round(np.mean([len(set(r[2][0]) & set(r[2][1])) for r in rows]) / 3, 2),
      'es', round(np.mean([len(set(r[2][0]) & set(r[2][2])) for r in rows]) / 3, 2))
