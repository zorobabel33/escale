"""Are the answers to "why not X?" faithful? For 300 simulated users and a random destination X that is not
in the 2 ideas shown:
- X removed by a hard rule: the bot cites at most 2 rules; it is complete if removing them makes X allowed.
- X only lower in the ranking: the bot cites the 2 parts of the score where it loses the most. Faithful if
  giving X the values of the first idea on these 2 parts puts X at least level with it (counterfactual).
Run from the root:  venv\Scripts\python experiments\why_not.py"""
import os
import random
import sys

import numpy as np
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def no_network(*args, **kwargs):
    raise requests.ConnectionError('no network')


requests.get = no_network
requests.Session.request = no_network
from escale import evaluation  # noqa: E402
from escale.dialogue import TravelBot  # noqa: E402
from escale.recommender import WEIGHTS  # noqa: E402

bot = TravelBot(internet=False)
rec, rng = bot.rec, random.Random(0)
blocked, complete, lower, flipped, explained, left = 0, 0, 0, 0, [], []
for trip in evaluation.random_users(300, seed=0):
    ranked = rec.rank(trip, top=len(rec.d), variety=False)
    if len(ranked) < 3:
        continue
    first = ranked.iloc[0]
    x = rng.choice([d for d in rec.d.index if d not in set(ranked['id'][:2])])
    rules = rec.blockers(x, trip, trip.month)
    if rules:
        blocked += 1
        complete += len(rules) <= 2          # the bot cites 2 rules at most
        continue
    lower += 1
    row = ranked[ranked['id'] == x].iloc[0]
    bot.trip = trip
    cited = bot.gaps(row, first)[:2]
    lost = {p: WEIGHTS[p] * (first[p] - row[p]) for p in WEIGHTS}
    lost['weather'] += row['penalty_weather'] - first['penalty_weather']
    lost['budget'] += row['penalty_budget'] - first['penalty_budget']
    gap = first['score'] - row['score']
    gain = sum(lost[p] for p in cited)
    flipped += gain >= gap - 1e-9
    explained.append(min(1, gain / gap) if gap > 0 else 1)
    left.append(max(0, gap - gain))

print(f'X removed by a rule: {blocked}, the 2 cited rules are all the rules: {complete / blocked:.2f}')
print(f'X lower in the ranking: {lower}, the 2 cited parts are enough to catch up the first idea: {flipped / lower:.2f}, '
      f'share of the gap they explain: {np.mean(explained):.2f}, gap left (score points): median {np.median(left):.3f}')
