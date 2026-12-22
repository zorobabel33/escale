# The places inside a destination: what is the type of each place, which ones match the tastes
# of the user, which hotels, and how to organize them in days.

import re

import numpy as np

from .geo import distance

# words in the name or the description, and the tags they give to the place. The order is not important.
TAG_WORDS = {
    'coffee': r'coffee|cafe\b|café|caffè|espresso|roaster|tea ?house|tea ?room|patisserie|pastr|bakery|brunch|pastel',
    'history': r'cathedral|church|basilica|castle|fort(ress)?\b|palace|ruin|ancient|medieval|roman\b|century|historic|monument|mosque|synagogue|temple|shrine|abbey|monastery|old town|old city|city wall|tomb|memorial|archaeolog|medina|kasbah|citadel|pyramid',
    'art': r'museum|museu|musée|museo|galler|\bart\b|painting|sculptur|architect|exhibition|modernis|street art|design',
    'nature': r'\bpark|garden|botanic|waterfall|forest|lake|mountain|nature|cliff|volcan|viewpoint|panoram|scenic|bird|whale|dolphin|national park|valley|gorge|aurora|northern light|fjord',
    'beach': r'\bbeach|\bplaya|\bpraia|\bplage|snorkel|lagoon|sunbath|cove\b|seaside',
    'adventure': r'hik(e|ing)|trek|\bsurf|diving|\bdive|climb|kayak|raft|zip ?line|paraglid|bike|cycling|quad|canyon|sailing|bungee|safari|trail|dog sled|husky|snowmobile|windsurf|kitesurf',
    'nightlife': r'\bbar\b|\bbars\b|\bpub\b|nightclub|\bclub\b|cocktail|\bdj\b|live music|beer|brewery|nightlife|dance floor|rooftop',
    'food': r'restaurant|food|cuisine|market hall|tapas|gastronom|tasting|winery|cooking|street food|dishes|seafood|menu',
    'shopping': r'market|\bsouk|shop|mall\b|boutique|bazaar|souvenir|flea|department store',
    'family': r'\bzoo\b|aquarium|theme park|amusement|playground|for children|for kids|\bkids\b|family|water ?park|planetarium|science',
    'relax': r'\bspa\b|hammam|thermal|\bbaths?\b|massage|yoga|onsen|sauna|wellness|hot spring|\bpark\b|garden',
    'snow': r'\bski|snowboard|sledding|\bsled|ice rink|cable car|snowmobile|glacier|snow',
    'culture': r'theat(re|er)|opera|concert|flamenco|fado|festival|traditional|temple|shrine|mosque|culture|cultural|performance|library|music',
    'romance': r'viewpoint|panoram|sunset|romantic|rooftop|gondola|cruise|garden|river',
}
TAG_WORDS = {k: re.compile(v, re.I) for k, v in TAG_WORDS.items()}
INDOOR = re.compile(r'museum|museu|musée|museo|galler|cathedral|church|basilica|aquarium|market hall|covered market|palace|opera|theat|library|\bspa\b|hammam|\bbaths?\b|mall\b|synagogue|coffee|café|cafe\b', re.I)

BORING = re.compile(r'stadium|\bSV\b|\bFC\b|football club|arena|\bcenter court|estadio|stade\b|stadion|kaseya|festival|\bbank\b|citibank|finanz|exchange|atm\b|marathon|supermarket|carrefour|post office|university|airport|hospital', re.I)

# kind of place: kinds of listings where I look for it
KIND_TAGS = {'eat': 'food', 'drink': 'nightlife', 'buy': 'shopping'}


def make_tags(kind, name, text, section=''):
    where = f'{name} {name} {text} {section}'
    tags = [t for t, pattern in TAG_WORDS.items() if pattern.search(where)]
    if kind in KIND_TAGS and KIND_TAGS[kind] not in tags:
        tags.append(KIND_TAGS[kind])
    if kind == 'drink' and ('coffee' in section or 'cafe' in section or 'coffee' in tags and not re.search(r'cocktail|\bpub\b|\bclub\b|beer|\bwine', where, re.I)):
        tags = ['coffee'] + [t for t in tags if t not in ('nightlife', 'coffee')]
    if kind == 'eat' and 'coffee' in tags and not TAG_WORDS['coffee'].search(name + ' ' + section):
        tags.remove('coffee')          # a restaurant that also serves coffee is not a coffee shop
    if kind in ('eat', 'drink', 'buy'):
        # "in a historic building near the beach" doesn't make a restaurant a monument
        tags = [t for t in tags if t in ('coffee', 'food', 'nightlife', 'shopping', 'romance', 'culture')]
    return list(dict.fromkeys(tags))


def is_indoor(kind, name, text):
    return kind in ('eat', 'drink', 'buy') or bool(INDOOR.search(name + ' ' + text[:160]))


# what I show first in each family of places
FAMILIES = {'see': ('see', 'do'), 'eat': ('eat',), 'coffee': ('drink', 'eat'), 'drink': ('drink',), 'buy': ('buy',)}


class Spots:
    def __init__(self, places, destinations):
        self.places = places
        self.d = destinations

    def of(self, dest):
        return self.places[dest]

    def score(self, df, likes, dislikes=()):
        # tastes of the user + how famous the place is + a small bonus for a nice card
        wanted = set(likes)
        match = df['tags'].map(lambda tags: len(wanted & set(tags)) / (1 + 0.25 * len(wanted)))
        bad = df['tags'].map(lambda tags: len(set(dislikes) & set(tags)))
        fame = np.log1p(df['fame']) / np.log(180)
        # a stadium is famous but nobody visits it, and a festival is only a few days in the year
        boring = df['name'].str.contains(BORING) + 0.5 * (df['tags'].str.len() == 0)
        return -1.0 * boring + 0.9 * match + 1.1 * fame + 0.12 * (df['photo'] != '') + 0.25 * np.minimum(1, df['text'].str.len() / 200) - 1.2 * bad

    def best(self, dest, trip, tag=None, n=12):
        """The best places for the user. With a tag ("coffee") only the places of this type."""
        df = self.of(dest)
        df = df[df['kind'] != 'sleep']
        if tag:
            df = df[df['tags'].map(lambda tags: tag in tags)]
            if tag == 'coffee':
                df = df[df['kind'].isin(['drink', 'eat'])]
            elif tag in ('food', 'nightlife', 'shopping'):
                first = {'food': 'eat', 'nightlife': 'drink', 'shopping': 'buy'}[tag]
                if (df['kind'] == first).sum() >= 3:
                    df = df[df['kind'] == first]
            elif tag:
                df = df[df['kind'].isin(['see', 'do'])]
            score = self.score(df, [tag], [])
        else:
            df = df[df['kind'].isin(['see', 'do'])]
            score = self.score(df, trip.likes, trip.dislikes)
        return df.assign(score=score).sort_values('score', ascending=False, kind='stable').head(n).to_dict('records')

    def available_tags(self, dest, least=3):
        df = self.of(dest)
        count = df[df['kind'] != 'sleep']['tags'].explode().value_counts()
        return [t for t in count.index if count[t] >= least]

    def hotels(self, dest, trip, n=6):
        # the guide sorts the hotels in budget / mid-range / splurge, I start with the level of the user
        df = self.of(dest)
        df = df[df['kind'] == 'sleep']
        if df.empty:
            return []
        gap = (df['level'].replace(0, 2) - trip.level).abs()
        known = df['level'] > 0
        quality = 0.5 * known + 0.3 * (df['url'] != '') + 0.3 * (df['text'].str.len() > 60) + 0.2 * (df['photo'] != '')
        return df.assign(score=quality - gap).sort_values('score', ascending=False, kind='stable').head(n).to_dict('records')

    # ------------------------------------------------------------------
    # day by day plan
    # ------------------------------------------------------------------
    def plan(self, dest, trip, days, weather=None):
        """Returns a list of days, each day is a list of (moment, place).
        Places of the same day are close to each other, and the days with
        a lot of indoor places go on the rainy dates."""
        days = min(days, 10)
        center = self.d.at[dest, 'lat'], self.d.at[dest, 'lon']
        df = self.of(dest).dropna(subset=['lat', 'lon'])
        df = df[[distance(*center, a, b) < 45 for a, b in zip(df['lat'], df['lon'])]]
        df = df.assign(score=self.score(df, trip.likes, trip.dislikes))
        pools = {
            'see': df[df['kind'].isin(['see', 'do'])].nlargest(days * 3 + 4, 'score').to_dict('records'),
            'eat': df[(df['kind'] == 'eat') & ~df['tags'].map(lambda t: 'coffee' in t)].nlargest(60, 'score').to_dict('records'),
            'coffee': df[df['tags'].map(lambda t: 'coffee' in t) & df['kind'].isin(['drink', 'eat'])].nlargest(40, 'score').to_dict('records'),
            'drink': df[(df['kind'] == 'drink') & ~df['tags'].map(lambda t: 'coffee' in t)].nlargest(40, 'score').to_dict('records')}

        def take(pool, near, weight=0.12):
            # good score and not far from the place before
            if not pools[pool]:
                return None
            best = max(pools[pool], key=lambda p: p['score'] - weight * min(20, distance(near[0], near[1], p['lat'], p['lon'])))
            pools[pool].remove(best)
            return best

        wants_coffee = 'coffee' in trip.likes
        wants_night = 'nightlife' in trip.likes
        plan = []
        for _ in range(days):
            if not pools['see']:
                break
            first = max(pools['see'], key=lambda p: p['score'])
            pools['see'].remove(first)
            here = (first['lat'], first['lon'])
            day = [('morning', first)]
            second = take('see', here, 0.3)
            if second and distance(*here, second['lat'], second['lon']) < 3 and len(pools['see']) > days - len(plan):
                day.append(('morning', second))
                here = (second['lat'], second['lon'])
            elif second:
                pools['see'].append(second)
            lunch = take('eat', here, 0.5)
            if lunch and distance(*here, lunch['lat'], lunch['lon']) < 12:
                day.append(('lunch', lunch))
            third = take('see', here, 0.3)
            if third:
                day.append(('afternoon', third))
                here = (third['lat'], third['lon'])
            if wants_coffee or len(plan) % 2 == 0:
                coffee = take('coffee', here, 0.5)
                if coffee and distance(*here, coffee['lat'], coffee['lon']) < 12:
                    day.append(('coffee', coffee))
            evening = take('drink' if wants_night else 'eat', here, 0.4)
            if evening:
                day.append(('evening', evening))
            plan.append(day)

        if weather and plan and len(weather) >= len(plan):
            # the rainiest dates get the days with the most indoor visits
            inside = [np.mean([p['indoor'] for m, p in day if m in ('morning', 'afternoon')]) for day in plan]
            rain = [w['rain'] for w in weather[:len(plan)]]
            if max(rain) >= 1:
                order_days = sorted(range(len(plan)), key=lambda k: -inside[k])
                order_rain = sorted(range(len(plan)), key=lambda k: -rain[k])
                moved = [None] * len(plan)
                for day, date in zip(order_days, order_rain):
                    moved[date] = plan[day]
                plan = moved
        return plan
