# The tests of the report and the notebook.
# We have no real users, so we test each part on its own:
# 1. the NLU on sentences that we wrote apart and never used for training (data/nlu_test.json)
# 2. the recommender with simulated users: does it respect what they asked?
# 3. the day by day plans: are the places of a day close, and are the museums on the rainy days?
# 4. the cities that are not in our list, added during the chat

import copy
import json
import os
import random
import time
from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from . import group as group_module
from .data import DATA
from .geo import distance
from .nlu import LANGS, SMALL_WORDS, TASTES, normalize
from .outside import add_city
from .recommender import WEIGHTS, Trip, flight_hours

TODAY = date(2026, 12, 16)          # the test sentences were written this day ("next weekend"...)
TABS = ('hotels', 'flights', 'activities', 'itinerary', 'weather', 'budget')


# ----------------------------------------------------------------------
# 1. NLU
# ----------------------------------------------------------------------
def load_test():
    with open(os.path.join(DATA, 'nlu_test.json'), encoding='utf-8') as f:
        return json.load(f)


def full_intent(p):
    # the dialogue manager does not only trust the classifier: the rules go first
    # (same order as in TravelBot.answer)
    if p.ask in TABS:
        return p.ask
    if p.position is not None:
        return 'choose'
    if p.critiques:
        return 'reject'
    return p.intent


def found_slots(p):
    # the details of the parse, in the same format as the test file
    out = {}
    d = p.dates
    if 'month' in d:
        out['month'] = d['month']
    if 'season' in d:
        out['season'] = d['season']
    if 'nights' in d:
        out['nights'] = d['nights']
    if 'start' in d:
        out['start'] = d['start'].strftime('%m-%d')
    if 'end' in d:
        out['end'] = d['end'].strftime('%m-%d')
    if p.budget:
        out['budget'] = [p.budget, p.budget_unit]
    for key in ('adults', 'children', 'level', 'climate', 'position'):
        if getattr(p, key) is not None:
            out[key] = getattr(p, key)
    out['likes'] = sorted(p.likes)
    out['dislikes'] = sorted(p.dislikes)
    out['dest'] = sorted(p.destinations)
    out['critiques'] = sorted(p.critiques)
    if p.origin:
        out['origin'] = p.origin[0]
    # refused places and the longest flight: the NLU found them, but they were never shown
    # ("I don't want to go to Spain, max 5h of flight" looked like a miss in the notebook)
    if p.refused or p.refused_zones:
        out['refused'] = sorted(p.refused + p.refused_zones)
    if p.max_hours:
        out['max_hours'] = p.max_hours
    return out


def same(key, expected, found):
    if key in ('likes', 'dislikes', 'dest', 'critiques'):
        return sorted(expected) == found.get(key, [])
    return found.get(key) == expected


def evaluate_nlu(nlu):
    """One row per test sentence: the language and intent found, and the slots that are wrong."""
    rows = []
    for t in load_test():
        p = nlu.parse(t['text'], 'en', today=TODAY)
        slots = found_slots(p)
        expected = t.get('slots', {})
        wrong = {k: (v, slots.get(k)) for k, v in expected.items() if not same(k, v, slots)}
        # a slot that is found but not expected is also a mistake (for the lists only, the other ones
        # are often right but not written in the test file)
        for k in ('likes', 'dislikes', 'dest', 'critiques'):
            if k not in expected and slots[k]:
                wrong[k] = ([], slots[k])
        rows.append({'text': t['text'], 'lang': t['lang'], 'found_lang': p.lang, 'intent': t['intent'],
                     'classifier': p.intent, 'full_nlu': full_intent(p), 'slots': len(expected), 'wrong_slots': wrong})
    return pd.DataFrame(rows)


def language_ablation(nlu):
    # the language with only the small words, only the character model, and both (our method)
    rows = []
    for t in load_test():
        norm = normalize(t['text'])
        words = set(norm.split())
        scores = {k: len(words & SMALL_WORDS[k]) for k in LANGS}
        small = max(LANGS, key=scores.get) if max(scores.values()) > 0 else None
        model = nlu.lang_model.predict([norm])[0]
        both, _ = nlu.find_language(t['text'], norm)
        rows.append({'lang': t['lang'], 'small words only': small, 'char n-grams only': model, 'both (ours)': both})
    df = pd.DataFrame(rows)
    out = {}
    for c in df.columns[1:]:
        out[c] = {'accuracy': (df[c] == df['lang']).mean(),
                  'wrong language': ((df[c] != df['lang']) & df[c].notna()).mean(),
                  'not sure (keeps the language of the chat)': df[c].isna().mean()}
    return pd.DataFrame(out).T


# ----------------------------------------------------------------------
# 2. recommender
# ----------------------------------------------------------------------
TASTE_CHOICES = ['beach', 'culture', 'history', 'food', 'nightlife', 'nature', 'adventure', 'romance', 'family',
                 'shopping', 'coffee', 'relax', 'snow', 'art']


def random_users(n=400, seed=0):
    """Fake requests, like the ones we saw in our tests: a month, one or two tastes, sometimes a budget."""
    rng = random.Random(seed)
    users = []
    for _ in range(n):
        likes = rng.sample(TASTE_CHOICES, rng.choice([1, 1, 2]))
        if 'snow' in likes and 'beach' in likes:
            likes.remove('beach')
        t = Trip(month=rng.randint(1, 12), likes=likes, nights=rng.choice([2, 3, 4, 5, 7, 7, 10, 14]),
                 adults=rng.choice([1, 2, 2, 2, 3, 4]), children=rng.choice([0, 0, 0, 1, 2]))
        if 'snow' in likes:
            t.month = rng.choice([12, 1, 2, 3])          # nobody asks for ski in July
        if rng.random() < 0.6:
            t.budget = rng.choice([400, 600, 800, 1000, 1500, 2000]) * t.people
        if rng.random() < 0.15:
            t.climate = 'warm'
        users.append(t)
    return users


def good_weather(rec, dest, trip):
    # rules of thumb from travel guides, written apart from the weather score of the model
    # (Recommender.good_season, the bot uses the same rules to warn the user)
    return rec.good_season(dest, trip.month, trip)


def check(rec, dest, trip):
    """Is this destination a good answer for this user? One column per wish."""
    cost = rec.costs(dest, trip)['total']
    hours = flight_hours(rec.km(dest, trip))
    out = {'tastes': min(rec.d.at[dest, t] for t in trip.likes) >= 4,
           'weather': bool(good_weather(rec, dest, trip)),
           'budget': cost <= trip.budget if trip.budget else np.nan,
           'flight': not (trip.stay() <= 4 and hours > 4)}
    values = [v for v in out.values() if pd.notna(v)]          # NaN: no budget given
    out['all'] = all(values)
    return out


def variants(rec):
    """The models that we compare. random and popular use the same hard filters as our model."""
    def weights(**changes):
        w = dict(WEIGHTS)
        w.update(changes)
        return w

    def by_filter(order):
        def f(trip, top):
            ok = [d for d in rec.d.index if rec.allowed(d, trip, trip.month)]
            return order(ok, trip)[:top]
        return f
    rng = random.Random(1)
    return {
        'random': by_filter(lambda ok, t: rng.sample(ok, len(ok))),
        'most popular': by_filter(lambda ok, t: sorted(ok, key=lambda d: -rec.fame[d])),
        'tastes only': lambda t, top: list(rec.rank(t, top=top, weights=weights(weather=0, budget=0, distance=0, text=0))['id']),
        'no weather': lambda t, top: list(rec.rank(t, top=top, weights=weights(weather=0))['id']),
        'no budget, no distance': lambda t, top: list(rec.rank(t, top=top, weights=weights(budget=0, distance=0))['id']),
        'our model': lambda t, top: list(rec.rank(t, top=top)['id']),
    }


def evaluate_recommender(rec, users, top=3):
    rows, shown = [], {}
    for name, model in variants(rec).items():
        shown[name] = []
        for k, trip in enumerate(users):
            for rank, dest in enumerate(model(trip, top)):
                rows.append({'model': name, 'user': k, 'rank': rank, 'dest': dest, **check(rec, dest, trip)})
                shown[name].append(dest)
    df = pd.DataFrame(rows)
    table = df.groupby('model', sort=False)[['tastes', 'weather', 'budget', 'flight', 'all']].mean()
    table['different destinations'] = [len(set(shown[m])) for m in table.index]
    table['fame (0 to 1)'] = [np.mean([rec.fame[d] for d in shown[m]]) for m in table.index]
    return table, df


# ----------------------------------------------------------------------
# 2b. groups: several people who do not want the same thing
# ----------------------------------------------------------------------
GROUP_TASTES = [t for t in TASTE_CHOICES if t not in ('snow', 'family')]     # family and snow are for the whole group


def random_groups(n=300, seed=0):
    """Fake groups of 2 to 4 friends: a month, one or two tastes for each member, sometimes a budget."""
    rng = random.Random(seed)
    groups = []
    while len(groups) < n:
        size = rng.choice([2, 3, 3, 4])
        members = [{'name': f'm{k}', 'likes': rng.sample(GROUP_TASTES, rng.choice([1, 1, 2])), 'dislikes': []} for k in range(size)]
        if len({tuple(sorted(m['likes'])) for m in members}) < 2:
            continue                       # everybody wants the same: not a group problem
        t = Trip(month=rng.randint(1, 12), nights=rng.choice([3, 4, 5, 7, 7, 10]), adults=size, members=members,
                 likes=list(dict.fromkeys(x for m in members for x in m['likes'])))
        if rng.random() < 0.6:
            t.budget = rng.choice([600, 800, 1000, 1500]) * size
        groups.append(t)
    return groups


def member_happiness(rec, dest, member):
    # with the hand scores (0 to 5) of the tastes of this member: mean of his tastes, and "served" if one is 4 or 5
    scores = [rec.d.at[dest, t] for t in member['likes']]
    return np.mean(scores) / 5, max(scores) >= 4


def evaluate_groups(rec, groups, top=3):
    """Each strategy against the old behaviour (all the tastes of the group in one profile)."""
    rows = []
    for name in ('one merged profile', *group_module.STRATEGIES):
        for k, g in enumerate(groups):
            if name == 'one merged profile':
                trip = copy.copy(g)
                trip.members = []
            else:
                trip = copy.copy(g)
                trip.strategy = name
            for rank, dest in enumerate(rec.rank(trip, top=top)['id']):
                happy = [member_happiness(rec, dest, m) for m in g.members]
                cost = rec.costs(dest, g)['total']
                rows.append({'strategy': name, 'group': k, 'rank': rank, 'dest': dest,
                             'mean happiness': np.mean([h for h, _ in happy]), 'least happy member': min(h for h, _ in happy),
                             'everyone served': all(s for _, s in happy), 'weather': bool(rec.good_season(dest, g.month, g)),
                             'budget': cost <= g.budget if g.budget else np.nan})
    df = pd.DataFrame(rows)
    table = df.groupby('strategy', sort=False)[['mean happiness', 'least happy member', 'everyone served', 'weather', 'budget']].mean()
    table['different destinations'] = df.groupby('strategy', sort=False)['dest'].nunique()
    return table, df


def tie_orders(rec, users, salts=('1', '2', '3', '4', '5')):
    """The 'all' column of each model with other orders of the equal scores: mean, min and max."""
    runs = []
    for salt in salts:
        rec.tie_salt = salt
        runs.append(evaluate_recommender(rec, users)[0]['all'])
    rec.tie_salt = ''
    runs = pd.DataFrame(runs)
    return pd.DataFrame({'mean': runs.mean(), 'min': runs.min(), 'max': runs.max()})


# ----------------------------------------------------------------------
# 2c. the same wish in three languages
# ----------------------------------------------------------------------
LANGUAGE_WISHES = [
    ('history and food in May for two', 'histoire et gastronomie en mai, on est deux', 'historia y comida en mayo, somos dos'),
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


def season_check(bot, users):
    """For the trips where the weather is the point (beach, snow, warm): does the first idea fail the rule
    of thumb, and does the bot say it? (TravelBot.season_warning)"""
    rows = []
    for trip in users:
        kind = 'snow' if trip.wants('snow') else 'beach' if trip.wants('beach') else 'warm' if trip.climate == 'warm' else None
        if not kind or not trip.months():
            continue
        ranked = bot.rec.rank(trip)
        if len(ranked) == 0:
            continue
        first = ranked.iloc[0]
        bot.trip, bot.ideas = trip, ranked.to_dict('records')
        rows.append({'kind': kind, 'fails the rule': not bot.rec.good_season(first['id'], int(first['month']), trip),
                     'bot warns': bool(bot.season_warning())})
    bot.reset()
    return pd.DataFrame(rows)


def compare_languages(bot, wishes=LANGUAGE_WISHES):
    """For each wish written in English, French and Spanish: the top 3, the text part, and the ideas in common."""
    rows = []
    for triple in wishes:
        tops, texts = [], []
        for sentence in triple:
            b = bot.new_conversation()
            b.answer(sentence)
            ranked = b.rec.rank(b.trip, top=3)
            tops.append(list(ranked['id']))
            texts.append(float(ranked['text'].mean()) if len(ranked) else 0.0)
        rows.append({'wish': triple[0], 'top 3 (en)': ', '.join(tops[0]), 'top 3 (fr)': ', '.join(tops[1]), 'top 3 (es)': ', '.join(tops[2]),
                     'text part en': texts[0], 'text part fr': texts[1], 'text part es': texts[2],
                     'same as en (fr)': len(set(tops[0]) & set(tops[1])) / 3, 'same as en (es)': len(set(tops[0]) & set(tops[2])) / 3})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------
# 2d. are the answers to "why not X?" faithful?
# ----------------------------------------------------------------------
def why_not_fidelity(bot, users, seed=0):
    """For each user, a random destination X that is not in the 2 ideas shown. Removed by a rule: are the
    (at most 2) cited rules all the rules? Lower: do the 2 cited parts close the gap with the first idea?"""
    rec, rng, rows = bot.rec, random.Random(seed), []
    for trip in users:
        ranked = rec.rank(trip, top=len(rec.d), variety=False)
        if len(ranked) < 3:
            continue
        first = ranked.iloc[0]
        x = rng.choice([d for d in rec.d.index if d not in set(ranked['id'][:2])])
        rules = rec.blockers(x, trip, trip.month)
        if rules:
            rows.append({'case': 'removed by a rule', 'complete': len(rules) <= 2})
            continue
        row = ranked[ranked['id'] == x].iloc[0]
        bot.trip = trip
        cited = bot.gaps(row, first)[:2]
        lost = {p: WEIGHTS[p] * (first[p] - row[p]) for p in WEIGHTS}
        lost['weather'] += row['penalty_weather'] - first['penalty_weather']
        lost['budget'] += row['penalty_budget'] - first['penalty_budget']
        gap, gain = first['score'] - row['score'], sum(lost[p] for p in cited)
        rows.append({'case': 'lower in the ranking', 'complete': gain >= gap - 1e-9,
                     'share of the gap explained': min(1, gain / gap) if gap > 0 else 1, 'gap left': max(0, gap - gain)})
    bot.reset()
    return pd.DataFrame(rows)


def best_by_month(rec, likes, climate=None):
    # the first idea of the bot for each month, for one kind of user
    out = {}
    for month in range(1, 13):
        r = rec.rank(Trip(month=month, likes=likes, climate=climate), top=1)
        out[month] = rec.d.at[r['id'][0], 'en'] if len(r) else ''
    return out


def check_hand_scores(destinations, places):
    """We gave each destination a score from 0 to 5 for each taste. We compare it with the share of
    places of the guide that have this tag (computed by the program, not by us)."""
    rows = []
    for taste in TASTES:
        share = []
        for dest in destinations.index:
            df = places[dest]
            df = df[df['kind'] != 'sleep']
            share.append(np.mean([taste in tags for tags in df['tags']]))
        rho, pvalue = spearmanr(destinations[taste], share)
        rows.append({'taste': taste, 'spearman': round(rho, 2), 'p-value': pvalue})
    return pd.DataFrame(rows).sort_values('spearman', ascending=False).reset_index(drop=True)


# ----------------------------------------------------------------------
# 3. day by day plans
# ----------------------------------------------------------------------
def day_length(day):
    # km between two places that follow each other, in a straight line
    points = [(p['lat'], p['lon']) for _, p in day]
    return sum(distance(*a, *b) for a, b in zip(points, points[1:]))


def evaluate_plans(spots, destinations, days=4, seed=0):
    """For each destination: km walked in a day with our plan, and with the same places in a random order."""
    rng = random.Random(seed)
    rows = []
    for dest in destinations.index:
        plan = spots.plan(dest, Trip(nights=days), days)
        if len(plan) < days:
            continue
        places = [x for day in plan for x in day]
        rng.shuffle(places)
        sizes = [len(day) for day in plan]
        mixed, k = [], 0
        for n in sizes:
            mixed.append(places[k:k + n])
            k += n
        rows.append({'dest': dest, 'our plan (km per day)': np.mean([day_length(d) for d in plan]),
                     'random order (km per day)': np.mean([day_length(d) for d in mixed])})
    return pd.DataFrame(rows)


def evaluate_rain(spots, destinations, days=4):
    """Rain on day 2 and day 4 of the forecast. Share of indoor visits on the rainy and on the dry days."""
    weather = [{'rain': 0}, {'rain': 8}, {'rain': 0}, {'rain': 12}]
    rows = []
    for dest in destinations.index:
        for name, w in (('without the forecast', None), ('with the forecast', weather)):
            plan = spots.plan(dest, Trip(nights=days), days, w)
            if len(plan) < days:
                continue
            for k, day in enumerate(plan):
                visits = [p['indoor'] for m, p in day if m in ('morning', 'afternoon')]
                rows.append({'plan': name, 'dest': dest, 'rainy day': weather[k]['rain'] > 0, 'indoor': np.mean(visits)})
    df = pd.DataFrame(rows)
    return df.pivot_table(index='plan', columns='rainy day', values='indoor').rename(columns={False: 'dry days', True: 'rainy days'})


# ----------------------------------------------------------------------
# 4. cities that are not in our list
# ----------------------------------------------------------------------
def try_new_cities(bot, names):
    rows = []
    for name in names:
        b = bot.new_conversation()
        start = time.time()
        dest = add_city(b, name)
        row = {'city': name, 'added': dest is not None, 'seconds': round(time.time() - start, 1)}
        if dest:
            df = b.spots.of(dest)
            row.update({'places': len(df), 'to see': int(df['kind'].isin(['see', 'do']).sum()),
                        'coffee shops': int(df['tags'].map(lambda t: 'coffee' in t).sum()),
                        'with photo': int((df['photo'] != '').sum()),
                        'first idea': b.spots.best(dest, b.trip, n=1)[0]['name']})
        rows.append(row)
    return pd.DataFrame(rows)
