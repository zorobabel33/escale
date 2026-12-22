# Content-based recommender of destinations (same idea as TP5, but for cities).
# Every destination has a vector of 14 tastes, a climate for each month and a travel guide text.
# The score mixes: the tastes, the weather at the dates of the user, the budget,
# the distance, and the similarity (TF-IDF) between the words of the user and the guide.

import zlib
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from . import group, meaning
from .dates import SEASON_MONTHS
from .geo import distance, in_zone
from .nlu import TASTES

WEIGHTS = {'taste': 0.42, 'weather': 0.28, 'budget': 0.12, 'distance': 0.12, 'text': 0.06}


@dataclass
class Trip:
    """Everything that I know about the trip of the user."""
    start: object = None
    end: object = None
    month: int = None
    season: str = None
    nights: int = None
    example_dates: bool = False      # the user gave a month, so I chose the days
    adults: int = 2
    people_known: bool = False
    children: int = 0
    budget: float = None             # euros for the whole group, or for one night/day (see unit)
    budget_unit: str = 'total'
    level: int = 2                   # 1 cheap, 2 normal, 3 luxury
    likes: list = field(default_factory=list)
    dislikes: list = field(default_factory=list)
    climate: str = None
    origin: tuple = ('Paris', 'PAR', 48.86, 2.35)
    origin_known: bool = False
    zones: list = field(default_factory=list)
    bad_zones: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    words: str = ''                  # free words of the user, compared with the travel guides (text part)
    # limits that come from the critiques ("cheaper", "warmer"...)
    max_cost: float = None
    max_total: float = None          # "cheaper": the whole trip (flights included) must cost less than what was shown
    min_temp: float = None
    max_temp: float = None
    max_km: float = None
    min_km: float = None
    max_fame: float = None
    min_fun: int = None
    # a group with different wishes: [{'name', 'likes', 'dislikes'}, ...] (group.py), empty for one profile
    members: list = field(default_factory=list)
    strategy: str = group.DEFAULT

    @property
    def people(self):
        return self.adults + self.children

    def months(self):
        if self.month:
            return [self.month]
        if self.season:
            return SEASON_MONTHS[self.season]
        return []

    def stay(self):
        return self.nights or 5

    def wants(self, taste):
        # beach and snow change the weather that is good and remove some places. In a group, only when at least
        # half of the members want it: one beach lover must not send three museum lovers to a beach in July
        if len(self.members) >= 2:
            return sum(taste in m['likes'] for m in self.members) * 2 >= len(self.members)
        return taste in self.likes


def tie_breaker(dest, salt=''):
    # the same number for a destination on every computer, between 0 and 1, unrelated to its features
    # (another salt gives another order of the ties, to measure how much a result depends on them)
    return zlib.crc32((salt + dest).encode()) / 2 ** 32


def flight_hours(km):
    return 0.7 + km / 780


def flight_price(km):
    # very rough price of a return ticket (Paris-Lisbon gives 154 euros, Google Flights said 133 to 184)
    return 45 + 0.075 * km if km < 4000 else 150 + 0.058 * km


class Recommender:
    def __init__(self, destinations, climate):
        self.d = destinations
        self.climate = climate
        self.matrix = destinations[TASTES].to_numpy(float) / 5
        self.tfidf = TfidfVectorizer(stop_words='english', sublinear_tf=True, min_df=2, max_df=0.7, ngram_range=(1, 2))
        self.text = self.tfidf.fit_transform(destinations['intro'] + ' ' + destinations['text'])
        # the text part compares the meaning (multilingual SBERT, see meaning.py); TF-IDF stays as a
        # fallback when the model or the vectors of the guides are missing
        found = meaning.load_vectors(list(destinations.index))
        self.passages, self.owner = found or (None, None)
        # loading the model takes about 10 s (torch): it is done in the background, so the bot starts at once
        self.loader = meaning.Loader() if found else None
        self.query_vectors = {}
        self.tie_salt = ''
        self.use_meaning = True       # False gives back the old TF-IDF on English words, to compare
        # a destination with a long guide is a famous one, I use it for "less touristy"
        self.fame = destinations['text'].str.len().rank(pct=True)

    @property
    def sbert(self):
        # the sentence model, waiting for the end of the loading if needed; None means TF-IDF
        return self.loader.model() if self.loader else None

    # ------------------------------------------------------------------
    def weather(self, dest, month):
        return self.climate.loc[(dest, month)]

    def km(self, dest, trip):
        return distance(trip.origin[2], trip.origin[3], self.d.at[dest, 'lat'], self.d.at[dest, 'lon'])

    def weather_score(self, dest, month, trip):
        # between 0 and 1: how good is this month here for what the user wants
        w = self.weather(dest, month)
        t = w['tmax']
        dry = 1 - min(1, w['rain_days'] / 22)
        sun = min(1, w['sun_hours'] / 10)
        if trip.wants('snow') and trip.climate != 'warm':
            # the weather station is in the valley, the ski slopes have snow all the winter
            slopes = 0.75 if month in (12, 1, 2, 3) and self.d.at[dest, 'snow'] >= 4 else 0
            snow = max(slopes, min(1, w['snow_cm'] / 35))
            return 0.75 * snow + 0.25 * (t < 6)
        if trip.wants('beach'):
            heat = np.interp(t, [17, 21, 25, 32, 37, 42], [0, 0.35, 0.95, 1, 0.65, 0.25])
        elif trip.climate == 'warm':
            heat = np.interp(t, [14, 19, 23, 31, 36, 42], [0, 0.5, 1, 1, 0.6, 0.2])
        elif trip.climate in ('cool', 'noheat'):
            heat = np.interp(t, [-8, 5, 12, 22, 26, 31], [0.4, 0.8, 1, 1, 0.5, 0])
        else:
            # to walk in a city
            heat = np.interp(t, [-6, 2, 9, 17, 26, 32, 38], [0.15, 0.35, 0.6, 1, 1, 0.6, 0.2])
        return 0.62 * heat + 0.23 * dry + 0.15 * sun

    def good_season(self, dest, month, trip):
        # rules of thumb from travel guides, written apart from the weather score above:
        # the bot uses them to warn the user, the evaluation uses them to check the ideas
        w = self.weather(dest, month)
        if trip.wants('snow'):
            return w['snow_cm'] >= 5 or (self.d.at[dest, 'snow'] >= 4 and month in (12, 1, 2, 3))
        if trip.wants('beach'):
            return w['tmax'] >= 24 and w['rain_days'] <= 10
        if trip.climate == 'warm':
            return w['tmax'] >= 22
        return 12 <= w['tmax'] <= 32 and w['rain_days'] <= 14

    def taste_scores(self, trip):
        if len(trip.members) >= 2:
            # a group: one score for each member, then one for the group (group.aggregate)
            return group.aggregate(self.member_scores(trip), trip.strategy)
        return self.taste_vector(trip.likes, trip.dislikes)

    def member_scores(self, trip):
        # one column per member of the group, between 0 and 1
        return np.column_stack([self.taste_vector(m['likes'], m['dislikes']) for m in trip.members])

    def taste_vector(self, likes, dislikes):
        if not likes:
            # I know nothing yet: a place with a bit of everything (see also open_tastes)
            base = np.sort(self.matrix, axis=1)[:, -5:].mean(axis=1)
        else:
            user = np.array([1.0 if t in likes else 0.0 for t in TASTES])
            # the mean says if it is strong everywhere, the minimum avoids a city that forgets one wish
            chosen = self.matrix[:, user > 0]
            base = 0.6 * chosen.mean(axis=1) + 0.4 * chosen.min(axis=1)
        if dislikes:
            bad = self.matrix[:, [TASTES.index(t) for t in dislikes]]
            base = base - 0.35 * bad.mean(axis=1)
        return np.clip(base, 0, 1)

    def open_tastes(self, dest, month):
        # what you can really do there this month: no beach at 15 degrees, no ski in July
        w, d = self.weather(dest, month), self.d.loc[dest]
        out = {t: d[t] for t in TASTES}
        if w['tmax'] < 21:
            out['beach'] = 0
        if not (month in (12, 1, 2, 3) and d['lat'] > 40 or w['snow_cm'] > 8):
            out['snow'] = 0
        return out

    def costs(self, dest, trip):
        # rough estimate in euros for the whole group
        factor = {1: 0.65, 2: 1.0, 3: 2.1}[trip.level]
        km = self.km(dest, trip)
        heads = trip.adults + 0.6 * trip.children
        flight = 0 if km < 60 else flight_price(km) * (trip.adults + 0.85 * trip.children)
        daily = self.d.at[dest, 'cost'] * factor
        rooms = daily * 0.5 * heads * trip.stay()
        life = daily * 0.5 * heads * (trip.stay() + 1)
        return {'flight': round(flight, -1), 'hotel': round(rooms, -1), 'life': round(life, -1),
                'total': round(flight + rooms + life, -1), 'night': round(daily * 0.5 * heads)}

    def total_budget(self, trip):
        # the budget for everything, or None
        if not trip.budget:
            return None
        if trip.budget_unit == 'person':
            return trip.budget * trip.people
        return trip.budget if trip.budget_unit == 'total' else None

    def night_budget(self, dest, trip):
        # the maximum price of one night, for the filters of Booking and the others
        rooms = max(1, -(-trip.adults // 2))
        if trip.budget and trip.budget_unit == 'night':
            return int(trip.budget)
        if trip.budget and trip.budget_unit == 'day':
            return max(30, int(trip.budget * 0.55))
        total = self.total_budget(trip)
        if total:
            left = total - self.costs(dest, trip)['flight']
            return int(max(35 * rooms, round(left * 0.5 / trip.stay(), -1)))
        if trip.level == 1:
            return int(max(45 * rooms, round(self.d.at[dest, 'cost'] * 0.75 * rooms, -1)))
        return None

    def budget_score(self, dest, trip):
        cost = self.d.at[dest, 'cost']
        total = self.total_budget(trip)
        if total:
            ratio = self.costs(dest, trip)['total'] / total
            return float(np.interp(ratio, [0.5, 0.95, 1.15, 1.6], [1, 0.9, 0.4, 0]))
        if trip.budget:
            need = cost * (0.5 if trip.budget_unit == 'night' else 1) * (trip.people if trip.budget_unit == 'night' else 1)
            return float(np.interp(need / trip.budget, [0.5, 1, 1.5], [1, 0.8, 0]))
        if trip.level == 1:
            return float(np.interp(cost, [45, 90, 160], [1, 0.6, 0]))
        if trip.level == 3:
            return 0.7
        return float(np.interp(cost, [50, 130, 230], [1, 0.75, 0.3]))

    def distance_score(self, dest, trip):
        # a long flight for a weekend is a bad idea
        hours = flight_hours(self.km(dest, trip))
        good = 1.2 + 0.75 * trip.stay()
        return float(np.interp(hours / good, [0.5, 1, 2], [1, 0.75, 0]))

    # ------------------------------------------------------------------
    def allowed(self, dest, trip, month=None):
        return not self.blockers(dest, trip, month, first_only=True)

    def blockers(self, dest, trip, month=None, first_only=False):
        """The hard rules that remove this destination, in this order (empty list: allowed).
        The ranking stops at the first one, "why not X?" (dialogue.py) needs all of them."""
        d, out = self.d.loc[dest], []

        def found(reason):
            out.append(reason)
            return first_only

        if (dest in trip.refused or any(in_zone(dest, d, z) for z in trip.bad_zones)) and found('refused'):
            return out
        if trip.zones and not any(in_zone(dest, d, z) for z in trip.zones) and found('zone'):
            return out
        km = self.km(dest, trip)
        if km < 60 and found('home'):              # the user lives there
            return out
        if (trip.max_cost and d['cost'] >= trip.max_cost or trip.max_total and self.costs(dest, trip)['total'] >= trip.max_total) \
                and found('cost'):
            return out
        if trip.max_km and km >= trip.max_km and found('far'):
            return out
        if trip.min_km and km <= trip.min_km and found('near'):
            return out
        if trip.max_fame and self.fame[dest] >= trip.max_fame and found('famous'):
            return out
        if trip.min_fun and d['nightlife'] < trip.min_fun and found('quiet'):
            return out
        if trip.wants('snow') and d['snow'] < 3 and found('no_snow'):
            return out
        if trip.wants('beach') and d['beach'] < 3 and found('no_beach'):
            return out
        if trip.stay() <= 4 and flight_hours(km) > 5.5 and not trip.zones and not trip.min_km and found('short_stay'):
            return out
        if month:
            t = self.weather(dest, month)['tmax']
            if (trip.min_temp is not None and t < trip.min_temp or trip.max_temp is not None and t > trip.max_temp) and found('temp'):
                return out
        return out

    def text_scores(self, words):
        # between 0 and 1 for each destination: the closest guide gets 1
        if self.use_meaning and self.sbert is not None:
            if words not in self.query_vectors:
                self.query_vectors[words] = meaning.encode(self.sbert, [words])[0]
            s = meaning.scores(self.query_vectors[words], self.passages, self.owner, len(self.d))
            # the similarities of meaning are all between about 0.3 and 0.7. Stretched from the minimum,
            # 40% of the guides were above 0.7 and the text part did not separate anything: only the guides
            # closer than the median get points, like TF-IDF where most guides share no word with the user
            # (experiments/measure_languages.py: the same top 3 as in English for 87% in French, 97% in Spanish)
            median = np.median(s)
            return np.clip((s - median) / (s.max() - median), 0, 1) if s.max() > median else np.zeros(len(self.d))
        s = (self.text @ self.tfidf.transform([words]).T).toarray().ravel()
        return s / s.max() if s.max() > 0 else s

    def rank(self, trip, month=None, top=8, variety=True, weights=None):
        # weights can be changed to test the model without one part (see evaluation.py)
        weights = weights or WEIGHTS
        months = [month] if month else trip.months()
        taste = self.taste_scores(trip)
        words = np.zeros(len(self.d))
        if trip.words:
            words = self.text_scores(trip.words)
        rows = []
        for k, dest in enumerate(self.d.index):
            best = max(months, key=lambda m: self.weather_score(dest, m, trip)) if months else None
            if not self.allowed(dest, trip, best):
                continue
            if months:
                weather = float(np.mean([self.weather_score(dest, m, trip) for m in months]))
            else:
                # no dates: the best month of the year, it is the bot that will say when to go
                best = max(range(1, 13), key=lambda m: self.weather_score(dest, m, trip))
                weather = self.weather_score(dest, best, trip)
            liked = taste[k]
            if not trip.likes and best:
                tastes = self.open_tastes(dest, best)
                liked = np.sort(list(tastes.values()))[-5:].mean() / 5
                if tastes['snow'] == 5 and trip.climate != 'warm':
                    weather = max(weather, 0.8)          # cold is not a problem in a ski resort
            parts = {'taste': liked, 'weather': weather, 'budget': self.budget_score(dest, trip),
                     'distance': self.distance_score(dest, trip), 'text': words[k]}
            score = sum(weights[p] * v for p, v in parts.items())
            # the penalties are kept apart, so "why not X?" can say which part costs the most
            penalty = {'weather': 0.0, 'budget': 0.0}
            if months and weather < 0.45 and weights['weather']:
                penalty['weather'] = 0.5 * (0.45 - weather)          # bad weather is a real problem
            total = self.total_budget(trip)
            if total and weights['budget']:
                # over the budget: the more it costs, the more it goes down in the list
                penalty['budget'] = 0.6 * np.clip(self.costs(dest, trip)['total'] / total - 1.1, 0, 1)
            score -= penalty['weather'] + penalty['budget']
            rows.append({'id': dest, 'score': score, 'month': best, **parts, 'tie': tie_breaker(dest, self.tie_salt),
                         'penalty_weather': penalty['weather'], 'penalty_budget': penalty['budget']})
        # equal scores are frequent when a part is removed (375 of the 400 users of "tastes only"). The default
        # sort of pandas is not stable, so the order of the ties changed with its version, and the order of
        # the file is not neutral either: a fixed pseudo-random order per destination
        df = pd.DataFrame(rows, columns=['id', 'score', 'month', *WEIGHTS, 'tie', 'penalty_weather', 'penalty_budget'])
        df = df.sort_values(['score', 'tie'], ascending=[False, True], kind='stable').drop(columns='tie')
        return (self.diversify(df, top) if variety else df.head(top)).reset_index(drop=True)

    def diversify(self, df, top):
        # not five Spanish cities: each country already in the list costs some points
        left, chosen, countries = df.copy(), [], {}
        while len(left) and len(chosen) < top:
            penalty = left['id'].map(lambda x: 0.05 * countries.get(self.d.at[x, 'country'], 0))
            k = (left['score'] - penalty).idxmax()
            chosen.append(k)
            country = self.d.at[left.at[k, 'id'], 'country']
            countries[country] = countries.get(country, 0) + 1
            left = left.drop(k)
        return df.loc[chosen]

    def by_season(self, trip, each=2):
        # the best places of each season, when the user doesn't know when to go
        out, used = {}, set()
        for season, months in SEASON_MONTHS.items():
            ranked = self.rank(trip, month=months[1], top=each + 6)
            fresh = [r for r in ranked.to_dict('records') if r['id'] not in used][:each]
            used |= {r['id'] for r in fresh}
            out[season] = fresh
        return out
