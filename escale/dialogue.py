# Dialogue manager. It keeps the memory of the conversation (the trip, the ideas already shown,
# the question I just asked) and decides what to answer. The website reads bot.view, bot.tab,
# bot.ideas and bot.dest to draw the right side of the page.

import copy
import re
from datetime import date, timedelta

from . import online
from .data import load_climate, load_destinations, load_places
from .dates import default_start
from .geo import COUNTRY, in_zone
from .group import find_members
from .nlu import NLU, TASTES, normalize
from .outside import add_city
from .recommender import WEIGHTS, Recommender, Trip, flight_hours, flight_price
from .spots import Spots
from .text import (IN_SEASON, MONTH_NAMES, SEASON_NAMES, TASTE_NAMES, date_range, join, say, short_date)

YES = re.compile(r"^(yes|yeah|yep|sure|ok|okay|of course|why not|go|please|yes please|let s go|oui|ouais|ok oui|carrement|bien sur|vas y|d accord|volontiers|avec plaisir|pourquoi pas|allez|grave|si|claro|vale|por supuesto|dale|venga|porque no)( (please|s il te plait|stp|por favor|merci|thanks|gracias))?[ !.]*$")
NO = re.compile(r"^(no|nope|nah|not really|no thanks|non|non merci|pas vraiment|bof|no gracias|para nada)[ !.]*$")
SWITCH = {'en': r'\b(speak|talk|answer|switch|continue|parle|reponds|habla|responde)\b.*\b(english|anglais|ingles)\b|^(and )?(now )?(in )?english( please)?$|^(en )?anglais$|^ingles$',
          'fr': r'\b(speak|talk|answer|switch|continue|parle|reponds|habla|responde)\b.*\b(french|francais|frances)\b|^(en )?francais( stp| s il te plait)?$|^(now )?(in )?french( please)?$|^frances$',
          'es': r'\b(speak|talk|answer|switch|continue|parle|reponds|habla|responde)\b.*\b(spanish|espagnol|espanol)\b|^(en )?espanol( por favor)?$|^spanish( please)?$|^espagnol$'}


# the limits that the critiques add to the trip
LIMITS = ('max_cost', 'max_total', 'min_temp', 'max_temp', 'max_km', 'min_km', 'max_fame', 'min_fun')


class TravelBot:
    def __init__(self, internet=True, screen=True):
        self.destinations = load_destinations()
        self.nlu = NLU(self.destinations)
        self.rec = Recommender(self.destinations, load_climate())
        self.spots = Spots(load_places(), self.destinations)
        self.internet = internet
        self.screen = screen          # False in the terminal: there is no board on the right to click
        self.lang = 'en'
        self.lang_chosen = False
        self.reset()

    def new_conversation(self):
        # same data and models, but an empty memory (one for each visitor of the website)
        bot = copy.copy(self)
        bot.lang = 'en'
        bot.lang_chosen = False
        bot.reset()
        return bot

    def reset(self):
        self.trip = Trip()
        self.view = 'welcome'         # welcome, ideas, seasons or trip
        self.tab = 'hotels'
        self.spot_tag = None          # filter of the activities ("coffee")
        self.ideas = []
        self.seasons = {}
        self.dest = None
        self.seen = []                # ideas already shown, for "something else"
        self.question = None          # what I just asked: dates, tastes, budget, people
        self.asked = set()
        self.offer = None             # what "yes" means now
        self.last = None
        self.turns = 0

    # ------------------------------------------------------------------
    # small helpers
    # ------------------------------------------------------------------
    @property
    def d(self):
        return self.rec.d

    def say(self, key, **values):
        text = say(key, self.lang, **values)
        # "1 days" becomes "1 day"
        return re.sub(r'(?<![\d.,])1 (day|jour|día|hour|heure|hora|night|nuit|noche)s\b', r'1 \1', text)

    def city(self, dest=None):
        name = self.d.at[dest or self.dest, self.lang]
        return name

    def short_city(self, dest=None):
        # "Iceland (Reykjavik)" becomes "Iceland"
        return self.city(dest).split(' (')[0]

    def search_name(self, dest=None):
        # name for the hotel websites: the town, then the country in English
        d = self.d.loc[dest or self.dest]
        special = {'madeira': 'Funchal', 'tenerife': 'Tenerife', 'palma': 'Palma de Mallorca', 'zanzibar': 'Zanzibar', 'mauritius': 'Mauritius',
                   'bali': 'Ubud', 'cartagena': 'Cartagena de Indias', 'newyork': 'New York City', 'singapore': 'Singapore', 'malta': 'Valletta'}
        dest = dest or self.dest
        town = special.get(dest) or (re.search(r'\((.*)\)', d['en']) or [None, d['en']])[1]
        country = COUNTRY.get(d['country'], {}).get('en', d.get('country_name', ''))
        return town if country in ('', town) else f'{town}, {country}'

    def month_name(self, m):
        return MONTH_NAMES[self.lang][m - 1]

    def tastes(self, names):
        return join([TASTE_NAMES[self.lang][t] for t in names], self.lang)

    def people(self):
        t = self.trip
        if t.children:
            return self.say('kids', a=t.adults, c=t.children)
        return self.say('people_1') if t.adults == 1 else self.say('people_n', n=t.adults)

    def dates_text(self):
        return date_range(self.trip.start, self.trip.end, self.lang)

    def costs(self, dest=None):
        return self.rec.costs(dest or self.dest, self.trip)

    def night_price(self, dest=None):
        return self.rec.night_budget(dest or self.dest, self.trip)

    def weather_days(self):
        d = self.d.loc[self.dest]
        days = online.trip_weather(float(d['lat']), float(d['lon']), self.trip.start, self.trip.end, lambda m: self.rec.weather(self.dest, m)) \
            if self.internet else None
        return days or []

    def plan(self):
        days = self.trip.stay() + 1
        return self.spots.plan(self.dest, self.trip, days, self.weather_days())

    # ------------------------------------------------------------------
    # main entry
    # ------------------------------------------------------------------
    def answer(self, text):
        text = text.strip()
        if not text:
            return self.say('fallback')
        p = self.nlu.parse(text, self.lang)
        if p.destinations and len(p.norm.split()) <= 2 and not p.ask:
            # only the name of a city: "Lisbonne" is French, but "Porto" is the same in several languages
            same = [x for x in ('en', 'fr', 'es') if normalize(self.d.at[p.destinations[0], x]).strip() == p.norm.strip()]
            p.lang = same[0] if len(same) == 1 and not self.lang_chosen else None
        self.last = p
        self.turns += 1
        for lang, pattern in SWITCH.items():
            if re.search(pattern, p.norm) and len(p.norm.split()) < 9:
                self.lang = lang
                self.lang_chosen = True       # the user asked for this language, a city name alone won't change it
                return self.say('language_ok')
        if p.unknown_lang:
            return self.say('only_languages')
        if p.lang:
            self.lang = p.lang
        self.read_short_answer(p)
        question, self.question = self.question, None
        offer, self.offer = self.offer, None

        if p.intent == 'reset' and p.confidence > 0.35 and not p.has_details():
            self.reset()
            return self.say('reset')
        if YES.match(p.norm) and (offer or self.ideas):
            return self.on_yes(offer)
        if NO.match(p.norm):
            return self.say('ok_no')

        if p.why_not and (p.destinations or p.countries) and (self.ideas or self.dest):
            # "why not Rome?": a question about the ranking, nothing changes in the trip
            return self.why_not(p)
        changed = self.remember(p)
        if p.members and not p.destinations and not p.critiques:
            # I say what I understood for each one, so a mistake can be corrected at once
            return self.say('group_ok', who=self.members_text()) + ' ' + self.suggest()

        # 1. the user talks about one or several precise destinations
        if p.refused:
            self.trip.refused += p.refused
            names = join([self.short_city(x) for x in p.refused], self.lang)
            if not p.destinations:
                return self.say('refused', x=names) + ' ' + self.suggest()
        wanted = [x for x in p.destinations if self.rec.km(x, self.trip) >= 60 or self.trip.origin_known is False]
        if p.destinations and not wanted:
            return self.say('you_live')
        if len(wanted) > 1 and not (p.ask and len(wanted) == 1):
            return self.compare(wanted)
        if wanted:
            if wanted[0] != self.dest or not p.ask:
                intro = self.choose(wanted[0])
                return self.open_tab(p, intro) if p.ask else intro
            return self.open_tab(p)
        if p.unknown_city and not (p.ask and self.dest):
            new = add_city(self, p.unknown_city) if self.internet else None
            if new:
                return self.say('city_added', x=self.city(new)) + ' ' + self.choose(new)
            if not p.has_details():
                return self.say('city_unknown', x=p.unknown_city, ideas=self.suggest())

        # 2. "the second one", "let's go there"
        if self.ideas and self.view in ('ideas', 'seasons') and p.position is not None and not p.dates and p.position < len(self.ideas):
            return self.choose(self.ideas[p.position]['id'])
        if p.intent == 'choose' and p.confidence > 0.4 and self.ideas and not p.has_details() and not p.ask and self.view != 'trip':
            return self.choose(self.ideas[0]['id'])

        # 3. critiques of what is on the screen
        if p.critiques and (self.ideas or self.dest):
            return self.criticize(p.critiques)

        # 4. hotels, flights, coffee shops...
        if p.ask and self.dest and self.view == 'trip':
            return self.open_tab(p)
        if p.intent == 'reject' and p.confidence > 0.4 and not p.has_details() and (self.ideas or self.dest):
            return self.others()
        if p.ask and not p.has_details() and not p.critiques:
            if self.ideas:
                return self.say('choose_first', ideas=self.ideas_text())
            return self.say('choose_first', ideas=self.suggest())

        # 5. new information about the trip
        if changed or p.has_details():
            if self.dest and self.view == 'trip' and not (p.countries or p.regions or p.refused_zones or p.max_hours):
                return self.update_trip(p, changed)
            return self.suggest()
        if p.critiques:
            # "not too far" in the first message
            return self.criticize(p.critiques)

        # 6. the rest is small talk, I trust the classifier if it is sure enough
        if self.dest and self.view == 'trip' and p.confidence > 0.4 and p.intent in ('hotels', 'flights', 'activities', 'itinerary', 'weather', 'budget'):
            p.ask = p.intent
            return self.open_tab(p)
        handler = getattr(self, 'on_' + p.intent, None)
        if handler and p.confidence > 0.33:
            return handler(p)
        if question:
            return self.say('fallback') + ' ' + self.ask_next(force=question)
        return self.say('fallback')

    def read_short_answer(self, p):
        # after "How many of you are going?" the user can just write "2"
        m = re.fullmatch(r'(?:about |environ |unos |max(?:imum)? )?(\d{1,6})', p.norm)
        if not m:
            return
        n = int(m.group(1))
        if self.question == 'people' and 1 <= n <= 12:
            p.adults = n
        elif self.question == 'budget' and n >= 50 or n >= 300:
            p.budget = n
        elif self.ideas and 1 <= n <= len(self.ideas):
            p.position = n - 1

    # ------------------------------------------------------------------
    # memory
    # ------------------------------------------------------------------
    def remember(self, p):
        """Copies the details of the message in the trip. Returns the words to say what changed."""
        t, changed = self.trip, []
        dt = p.dates
        if dt.get('nights'):
            t.nights = dt['nights']
            if not dt.get('start') and t.start:
                t.end = t.start + timedelta(days=t.nights)
            changed.append(self.say('nights', n=t.nights))
        if dt.get('start'):
            t.start, t.month, t.season, t.example_dates = dt['start'], dt['month'], None, False
            t.end = dt.get('end') or t.start + timedelta(days=t.stay())
            t.nights = (t.end - t.start).days
            changed = [x for x in changed if x != self.say('nights', n=t.nights)] + [self.dates_text()]
        elif dt.get('month'):
            t.month, t.season, t.start, t.end = dt['month'], None, None, None
            changed.append(self.month_name(t.month))
        elif dt.get('season'):
            t.season, t.month, t.start, t.end = dt['season'], None, None, None
            changed.append(IN_SEASON[self.lang][t.season])
        for x in p.likes:
            if x not in t.likes:
                t.likes.append(x)
                changed.append(TASTE_NAMES[self.lang][x])
            t.dislikes = [y for y in t.dislikes if y != x]
        for x in p.dislikes:
            if x not in t.dislikes:
                t.dislikes.append(x)
                changed.append(self.say('no_x', x=TASTE_NAMES[self.lang][x]))
            t.likes = [y for y in t.likes if y != x]
        if p.climate and p.climate != t.climate:
            t.climate = p.climate
            t.min_temp = t.max_temp = None
            changed.append(self.say('c_' + p.climate))
        if len(t.members) >= 2 and p.likes and not p.members:
            one = find_members(self.nlu, p, minimum=1)
            for m in t.members:
                for x in one:
                    if x['name'] == m['name']:
                        m['likes'] = list(dict.fromkeys(m['likes'] + x['likes']))
                if not one:
                    # nobody named: the whole group
                    m['likes'] = list(dict.fromkeys(m['likes'] + p.likes))
        if p.members:
            # a group with different wishes: the same name again replaces its tastes, a new name is added
            known = {m['name']: m for m in t.members}
            known.update({m['name']: m for m in p.members})
            t.members = list(known.values())
            if not t.people_known and not p.adults:
                t.adults, t.people_known = len(t.members), True
        if p.adults or p.children:
            t.adults = p.adults or t.adults
            t.children = p.children or (0 if p.adults else t.children)
            t.people_known = True
            changed.append(self.people())
        if p.budget:
            t.budget, t.budget_unit, t.max_cost, t.max_total = p.budget, p.budget_unit, None, None
            changed.append(self.say('u_' + t.budget_unit, x=t.budget))
        if p.level and not p.critiques and p.level != t.level:
            t.level = p.level
            changed.append(self.say(f'l_{t.level}'))
        if p.origin:
            t.origin, t.origin_known = p.origin, True
            changed.append(self.say('from_city', x=p.origin[0]))
        if p.max_hours:
            t.max_km, t.min_km = max(300, (p.max_hours - 0.7) * 780), None
            changed.append(self.say('max_flight', h=round(p.max_hours)))
        zones = p.countries + p.regions
        if zones:
            t.zones, t.bad_zones = zones, [z for z in t.bad_zones if z not in zones]
            t.max_km = t.min_km = None
            changed.append(join([self.zone_name(z) for z in zones], self.lang))
        if p.refused_zones:
            t.bad_zones += p.refused_zones
            t.zones = [z for z in t.zones if z not in p.refused_zones]
            changed.append(self.say('no_x', x=join([self.zone_name(z) for z in p.refused_zones], self.lang)))
        # the words of the user, for the comparison with the travel guides. Before, only in English
        # (the guides are in English and TF-IDF needs the same words): the same wish gave other
        # cities in French. The multilingual model compares the meaning, so every language counts.
        if (p.likes or p.intent == 'wish') and not p.dislikes:
            t.words = (t.words + ' ' + p.text)[-300:]
        return changed

    def zone_name(self, zone):
        if zone in COUNTRY:
            return COUNTRY[zone][self.lang]
        names = {'europe': ('Europe', 'Europe', 'Europa'), 'asia': ('Asia', 'Asie', 'Asia'), 'africa': ('Africa', 'Afrique', 'África'),
                 'america': ('the Americas', 'Amérique', 'América'), 'canaries': ('the Canary Islands', 'Canaries', 'Canarias'),
                 'balkans': ('the Balkans', 'Balkans', 'Balcanes'), 'scandinavia': ('Scandinavia', 'Scandinavie', 'Escandinavia'),
                 'alps': ('the Alps', 'Alpes', 'Alpes'), 'mediterranean': ('the Mediterranean', 'Méditerranée', 'Mediterráneo'),
                 'maghreb': ('North Africa', 'Maghreb', 'Magreb'), 'overseas': ('outside Europe', 'hors Europe', 'fuera de Europa')}
        return names[zone][('en', 'fr', 'es').index(self.lang)]

    def summary(self):
        # everything I know, in short pieces (for "recap" and for the top of the page)
        t = self.trip
        out = []
        if t.start:
            out.append(self.dates_text())
        elif t.month:
            out.append(self.month_name(t.month))
        elif t.season:
            out.append(IN_SEASON[self.lang][t.season])
        if t.nights and not t.start:
            out.append(self.say('nights', n=t.nights))
        if t.people_known:
            out.append(self.people())
        if t.budget:
            out.append(self.say('u_' + t.budget_unit, x=round(t.budget)))
        if t.level != 2:
            out.append(self.say(f'l_{t.level}'))
        if t.origin_known:
            out.append(self.say('from_city', x=t.origin[0]))
        if len(t.members) >= 2:
            colon = ' : ' if self.lang == 'fr' else ': '
            out += [f"{self.member_name(m)}{colon}{self.tastes(m['likes'][:2])}" for m in t.members]
        else:
            out += [TASTE_NAMES[self.lang][x] for x in t.likes]
        out += [self.say('no_x', x=TASTE_NAMES[self.lang][x]) for x in t.dislikes]
        if t.climate:
            out.append(self.say('c_' + t.climate))
        out += [self.zone_name(z) for z in t.zones]
        out += [self.say('no_x', x=self.zone_name(z)) for z in t.bad_zones]
        return out

    # ------------------------------------------------------------------
    # suggestions of destinations
    # ------------------------------------------------------------------
    def suggest(self, skip=(), fresh=()):
        """Fills the board with ideas and returns the sentence that presents them.
        fresh: the limits that the critique of this message just set (see criticize)."""
        t = self.trip
        self.dest = None
        intro = ''
        if not t.months():
            # no date: I show the best places of each season
            self.seasons = self.rec.by_season(t)
            if any(self.seasons.values()):
                self.view = 'seasons'
                self.ideas = [r for rows in self.seasons.values() for r in rows]
                return self.seasons_text() + '\n\n' + self.ask_next()
        ranked = self.rank(skip)
        if t.max_total and not ranked.empty:
            # a cheaper idea must still fit the wishes: "history and food" then "too expensive" gave
            # Djerba alone, cheaper but good for neither
            ranked = ranked[[self.still_fits(r) for r in ranked.to_dict('records')]]
        if ranked.empty and t.max_total and 'max_total' in fresh:
            # nothing cheaper fits the other wishes: I say it and keep the same ideas,
            # instead of removing every limit and showing something more expensive
            t.max_total = None
            ranked = self.rank(())
            intro = self.say('no_cheaper') + ' '
        elif ranked.empty and fresh:
            # the new critique does not fit with the older ones ("cheaper" then "less touristy"):
            # the last message wins, the older limits go
            for limit in LIMITS:
                if limit not in fresh:
                    setattr(t, limit, None)
            ranked = self.rank(skip)
            if not ranked.empty:
                intro = self.say('kept_new') + ' '
        if ranked.empty:
            # the limits of the critiques are too strict together, I remove them
            t.max_cost = t.max_total = t.min_temp = t.max_temp = t.max_km = t.min_km = t.max_fame = t.min_fun = None
            self.seen = []
            ranked = self.rank(())
            if ranked.empty:
                self.view, self.ideas = 'welcome', []
                return self.say('nothing')
            intro = self.say('no_result') + ' '
        self.ideas = ranked.to_dict('records')
        self.view = 'ideas'
        return intro + self.ideas_text() + '\n\n' + self.ask_next()

    def rank(self, skip):
        self.trip.refused, saved = self.trip.refused + list(skip), self.trip.refused
        ranked = self.rec.rank(self.trip)
        self.trip.refused = saved
        return ranked

    def when_text(self):
        t = self.trip
        if t.month:
            return self.say('in_month', m=self.month_name(t.month)) + ','
        if t.season:
            s = IN_SEASON[self.lang][t.season]
            return s[0].upper() + s[1:] + ','
        return ''

    def ideas_text(self):
        first = self.ideas[:2]
        wishes = [TASTE_NAMES[self.lang][x] for x in self.trip.likes[:3]] + ([self.say('c_' + self.trip.climate)] if self.trip.climate else [])
        wish = self.say('with_wish', wish=join(wishes, self.lang)) if wishes else ''
        values = {'when': self.when_text(), 'wish': ' ' + wish if wish else '', 'a': self.city(first[0]['id'])}
        text = self.say('ideas', b=self.city(first[1]['id']), **values) if len(first) > 1 else self.say('idea_one', **values)
        text = text.strip()
        text = text[0].upper() + text[1:]
        lines = [f"- **{self.short_city(r['id'])}**: {self.reasons(r)}" for r in first]
        if self.lang == 'fr':
            lines = [x.replace('**: ', '** : ') for x in lines]
        return text + '\n' + '\n'.join(lines) + self.season_warning() + self.look_right()

    def season_warning(self):
        # before the fix, a beach in February got 21 degrees without a word: now the bot says when the first
        # idea fails the rule of thumb of the travel guides, and what would be better. Only for the trips where
        # the weather is the point (beach, snow, warm), a city in winter is still a normal trip
        t, first = self.trip, self.ideas[0]
        kind = 'snow' if t.wants('snow') else 'beach' if t.wants('beach') else 'warm' if t.climate == 'warm' else None
        month = int(first['month'])
        if not kind or not t.months() or self.rec.good_season(first['id'], month, t):
            return ''
        w = self.rec.weather(first['id'], month)
        # the answer shows rounded degrees: no warning when the gap is a few tenths ("not warm: 22°" would sound wrong)
        if kind == 'warm' and round(w['tmax']) >= 22:
            return ''
        if kind == 'beach' and round(w['tmax']) >= 24:
            if w['rain_days'] <= 10:
                return ''
            kind = 'rain'            # warm enough, but the rainy season
        out = self.say('weak_' + kind, month=self.month_name(month), city=self.short_city(first['id']),
                       t=round(w['tmax']), n=round(w['rain_days']))
        # a better idea on the board, or else the good months for the first one
        better = [r for r in self.ideas[1:] if self.rec.good_season(r['id'], int(r['month']), t)]
        if better:
            r = better[0]
            out += ' ' + self.say('better_idea', city=self.short_city(r['id']), t=round(self.rec.weather(r['id'], int(r['month']))['tmax']))
        else:
            good = [m for m in range(1, 13) if self.rec.good_season(first['id'], m, t)]
            if good:
                best = max(good, key=lambda m: self.rec.weather_score(first['id'], m, t))
                out += ' ' + self.say('better_month', month=self.month_name(best))
        return '\n\n' + out

    def look_right(self):
        # I only say one time that the other ideas are on the right
        if len(self.ideas) < 3 or 'board' in self.asked:
            return ''
        self.asked.add('board')
        if not self.screen:
            # in the terminal the other ideas are not visible, I name them
            others = join([self.short_city(r['id']) for r in self.ideas[2:5]], self.lang)
            return '\n\n' + self.say('more_in_terminal', x=others)
        return '\n\n' + self.say('more_on_board')

    def seasons_text(self):
        wish = self.say('for_wish', wish=self.tastes(self.trip.likes[:3])) if self.trip.likes else ''
        lines = [self.say('seasons', wish=wish)]
        for season, rows in self.seasons.items():
            names = [self.short_city(r['id']) for r in rows]
            if len(names) > 1:
                lines.append(self.say('season_line', season=SEASON_NAMES[self.lang][season], a=names[0], b=names[1]))
            elif names:
                lines.append(self.say('season_one', season=SEASON_NAMES[self.lang][season], a=names[0]))
        return '\n'.join(lines)

    # ------------------------------------------------------------------
    # "why not X?": the hard rule that removes it, or the parts of the score where it loses
    # ------------------------------------------------------------------
    def why_not(self, p):
        t = self.trip
        if p.destinations:
            dest = p.destinations[0]
        else:
            # a country: its best destination for this trip, or the first one if none is allowed
            ranked = self.rec.rank(t, top=len(self.d), variety=False)
            inside = [x for x in self.d.index if any(in_zone(x, self.d.loc[x], z) for z in p.countries)]
            if not inside:
                return self.say('city_unknown', x=p.text, ideas=self.ideas_text())
            ranked_inside = [x for x in ranked['id'] if x in inside]
            dest = ranked_inside[0] if ranked_inside else inside[0]
        shown = [r['id'] for r in self.ideas]
        if dest in shown[:2]:
            return self.say('wn_shown', city=self.short_city(dest), k=shown.index(dest) + 1)
        months = t.months()
        month = max(months, key=lambda m: self.rec.weather_score(dest, m, t)) if months else None
        blocked = self.rec.blockers(dest, t, month)
        if blocked:
            why = join([self.blocker_text(x, dest, month) for x in blocked[:2]], self.lang)
            answer = self.say('wn_blocked', city=self.short_city(dest), why=why)
        else:
            ranked = self.rec.rank(t, top=len(self.d), variety=False)
            row = ranked[ranked['id'] == dest].iloc[0]
            first = self.ideas[0] if self.ideas else ranked.iloc[0]
            why = join([self.gap_text(part, row, first) for part in self.gaps(row, first)[:2]], self.lang)
            answer = self.say('wn_lower', city=self.short_city(dest), k=int(ranked.index[ranked['id'] == dest][0]) + 1,
                              n=len(ranked), first=self.short_city(first['id']), why=why)
        self.offer = 'show:' + dest
        return answer + ' ' + self.say('wn_offer')

    def gaps(self, row, first):
        # where the first idea wins, in points of score (weights of the recommender and the penalties)
        lost = {part: WEIGHTS[part] * (first[part] - row[part]) for part in WEIGHTS}
        lost['weather'] += row['penalty_weather'] - first['penalty_weather']
        lost['budget'] += row['penalty_budget'] - first['penalty_budget']
        return [part for part, v in sorted(lost.items(), key=lambda x: -x[1]) if v > 0.005] or ['taste']

    def gap_text(self, part, row, first):
        a, b, t = row['id'], first['id'], self.trip
        other = self.short_city(b)
        if part == 'weather':
            if t.wants('snow'):
                return self.say('g_snow', first=other)
            ma, mb = int(row['month']), int(first['month'])
            return self.say('g_weather', t=round(self.rec.weather(a, ma)['tmax']), month=self.month_name(ma),
                            t1=round(self.rec.weather(b, mb)['tmax']), first=other)
        if part == 'budget':
            return self.say('g_budget', c=f"{self.rec.costs(a, t)['total']:.0f}", c1=f"{self.rec.costs(b, t)['total']:.0f}", first=other)
        if part == 'distance':
            return self.say('g_distance', h=round(flight_hours(self.rec.km(a, t))), h1=round(flight_hours(self.rec.km(b, t))), first=other)
        if part == 'text':
            return self.say('g_text')
        # tastes: the wish (and the member, in a group) where the difference is the biggest
        people = t.members if len(t.members) >= 2 else [{'name': None, 'likes': t.likes or list(TASTES)}]
        drop, taste, who = max((self.d.at[b, x] - self.d.at[a, x], x, m) for m in people for x in m['likes'])
        values = {'taste': TASTE_NAMES[self.lang][taste], 'n': int(self.d.at[a, taste]), 'n1': int(self.d.at[b, taste]), 'first': other}
        if who['name']:
            return self.say('g_taste_who', who=self.member_name(who, after=True), **values)
        return self.say('g_taste', **values)

    def blocker_text(self, reason, dest, month):
        t, d = self.trip, self.d.loc[dest]
        km = self.rec.km(dest, t)
        values = {'cost': f"{self.rec.costs(dest, t)['total']:.0f}", 'h': round(flight_hours(km)), 'n': t.stay(),
                  'snow': int(d['snow']), 'beach': int(d['beach']), 'fun': int(d['nightlife'])}
        if month:
            values.update(t_=round(self.rec.weather(dest, month)['tmax']), month=self.month_name(month))
        return self.say('b_' + reason, **values)

    def member_name(self, m, after=False):
        if m['name'] != 'me':
            return m['name']
        return self.say('me_after' if after else 'me_subject')

    def members_text(self):
        colon = ' : ' if self.lang == 'fr' else ': '
        return '; '.join(f"{self.member_name(m)}{colon}{self.tastes(m['likes'][:2])}" for m in self.trip.members)

    def member_reason(self, d, m):
        # what this member gets there: the best of his tastes, with the score of the guide (0 to 5)
        best = max(m['likes'], key=lambda x: d[x])
        return self.say('r_member', taste=TASTE_NAMES[self.lang][best], n=int(d[best]), who=self.member_name(m, after=True))

    def reasons(self, row, short=False):
        # why this destination: weather, tastes, distance and price
        dest, t = row['id'], self.trip
        d, w = self.d.loc[dest], self.rec.weather(dest, int(row['month']))
        month = self.month_name(int(row['month']))
        out = []
        if 'snow' in t.likes:
            out.append(self.say('r_snow', month=month))
        else:
            out.append(self.say('r_weather', t=round(w['tmax']), month=month))
        mine = [x for x in t.likes if d[x] >= 4]
        if not t.likes:
            possible = self.rec.open_tastes(dest, int(row['month']))
            mine = sorted([x for x in TASTES if possible[x] >= 4], key=lambda x: -possible[x])[:2]
        if len(t.members) >= 2:
            out.append(join([self.member_reason(d, m) for m in t.members], self.lang))
        elif mine:
            out.append(self.say('r_taste', x=self.tastes(mine[:3])))
        if short:
            return out
        km = self.rec.km(dest, t)
        if km < 450:
            out.append(self.say('r_near', km=int(round(km, -1)), city=t.origin[0]))
        else:
            out.append(self.say('r_flight', h=round(flight_hours(km)), city=t.origin[0]))
        if t.nights or t.budget:
            out.append(self.say('r_cost', x=f"{self.costs(dest)['total']:.0f}"))
        return ', '.join(out)

    def ask_next(self, force=None):
        # only one question at a time, and never two times the same
        t = self.trip
        missing = []
        if not t.months():
            missing.append('dates')
        if not t.likes:
            missing.append('tastes')
        if not t.budget and t.level == 2:
            missing.append('budget')
        if not t.people_known:
            missing.append('people')
        for q in ([force] if force else [m for m in missing if m not in self.asked]):
            self.question = q
            self.asked.add(q)
            return self.say('q_' + q)
        return ''

    def still_fits(self, row):
        # strong (4 or 5) for one of the tastes, and a good season when the weather is the point of the trip
        t, dest = self.trip, row['id']
        if t.likes and max(self.d.at[dest, x] for x in t.likes) < 4:
            return False
        if (t.wants('beach') or t.wants('snow') or t.climate == 'warm') and t.months():
            return bool(self.rec.good_season(dest, int(row['month']), t))
        return True

    def criticize(self, critiques):
        t = self.trip
        focus = self.dest or (self.ideas[0]['id'] if self.ideas else None)
        before = [r['id'] for r in self.ideas[:2]] if not self.dest else [self.dest]
        month = t.month or (int(self.ideas[0]['month']) if self.ideas else date.today().month)
        before_limits = {limit: getattr(t, limit) for limit in LIMITS}
        for c in critiques:
            if c == 'cheaper':
                if focus:
                    # cheaper than the cheapest TOTAL on screen (flights included), not than the daily cost of the first idea
                    t.max_total = min(self.rec.costs(x, t)['total'] for x in before)
                else:
                    t.max_cost = 90
                t.level = min(t.level, 2)
            elif c == 'warmer':
                t.climate = 'warm'
                t.min_temp = self.rec.weather(focus, month)['tmax'] + 2 if focus else 22
            elif c == 'cooler':
                t.climate = 'cool'
                t.max_temp = self.rec.weather(focus, month)['tmax'] - 2 if focus else 22
            elif c == 'closer':
                t.min_km = None
                # 4500 km is about 6 hours of flight, after that nobody says "not too far"
                t.max_km = min(4500, max(500, self.rec.km(focus, t) * 0.85)) if focus else 2600
            elif c == 'farther':
                t.max_km, t.zones = None, []
                t.min_km = max(2500, self.rec.km(focus, t) * 1.1) if focus else 3500
            elif c == 'quieter':
                t.max_fame = max(0.35, self.rec.fame.get(focus, 0.6) * 0.8) if focus else 0.6
            elif c == 'livelier' and 'nightlife' not in t.likes:
                t.likes.append('nightlife')
                t.min_fun = 4
        fresh = {limit for limit in LIMITS if getattr(t, limit) is not None and getattr(t, limit) != before_limits[limit]}
        return self.say('crit_' + critiques[0]) + ' ' + self.suggest(skip=before if focus else (), fresh=fresh)

    def others(self):
        shown = [self.dest] if self.dest else [r['id'] for r in self.ideas[:8 if self.view == 'seasons' else 3]]
        self.seen += shown
        self.trip.refused += shown
        return self.say('others') + ' ' + self.suggest()

    def compare(self, options):
        t = self.trip
        rows = self.rec.rank(t, top=len(self.d), variety=False)
        rows = rows[rows['id'].isin(options)].to_dict('records')
        if len(rows) < 2:
            return self.choose(rows[0]['id'] if rows else options[0])
        self.ideas, self.view, self.dest = rows, 'ideas', None
        pick = self.say('pick', x=self.city(rows[0]['id']), why=self.reasons(rows[0]))
        return self.say('compare', a=self.city(options[0]), b=self.city(options[1]), pick=pick) + ' ' + self.ask_next()

    # ------------------------------------------------------------------
    # one destination
    # ------------------------------------------------------------------
    def choose(self, dest):
        self.dest, self.view, self.tab, self.spot_tag = dest, 'trip', 'hotels', None
        t = self.trip
        note = ''
        if not t.start:
            known = bool(t.months())
            best = max(t.months() or range(1, 13), key=lambda m: self.rec.weather_score(dest, m, t))
            t.start = default_start(best, date.today())
            t.end = t.start + timedelta(days=t.stay())
            t.example_dates = True
            note = self.say('example_dates' if known else 'no_dates', dates=self.dates_text())
        month = t.start.month
        w = self.rec.weather(dest, month)
        days = self.weather_days()
        if any(x['real'] for x in days):
            weather = self.say('w_real', t=max(x['tmax'] for x in days if x['real']))
        else:
            weather = self.say('w_usual', t=round(w['tmax']), r=round(w['rain_days']))
        cost = self.costs()
        when = self.dates_text()
        text = [self.say('chosen', city=self.city(), dates=when[0].upper() + when[1:], weather=weather)]
        scores = {m: self.rec.weather_score(dest, m, t) for m in range(1, 13)}
        if scores[month] < 0.5 and max(scores.values()) > scores[month] + 0.25:
            text.append(self.say('bad_season', month=self.month_name(max(scores, key=scores.get))))
        text.append(self.say('chosen_cost', total=f"{cost['total']:.0f}", people=self.people()))
        total = self.rec.total_budget(t)
        if total and cost['total'] > total * 1.1:
            text.append(self.say('over', x=round(total)))
        out = ' '.join(text)
        if note:
            out += '\n\n' + note
        self.offer = 'activities'
        return out + '\n\n' + self.say('next_steps')

    def set_dates(self, start, end):
        # the user changed the calendar of the website
        t = self.trip
        t.start, t.end, t.month, t.season = start, end, start.month, None
        t.nights, t.example_dates = max(1, (end - start).days), False

    def open_tab(self, p, intro=None):
        # "show me the hotels", "where can we eat", "will it rain"
        self.view = 'trip'
        text = getattr(self, 'tab_' + p.ask)(p)
        return (intro.split('\n\n')[0] + '\n\n' if intro else '') + text

    def update_trip(self, p, changed):
        # the destination is chosen and the user gives another detail: dates, budget, a new taste
        t = self.trip
        if not t.start:
            month = t.months() and max(t.months(), key=lambda m: self.rec.weather_score(self.dest, m, t))
            if month:
                t.start, t.example_dates = default_start(month, date.today()), True
                t.end = t.start + timedelta(days=t.stay())
        if p.likes and not (p.dates or p.budget or p.adults or p.origin):
            # "I love coffee shops" while we look at Lisbon: I show them
            p.ask = 'activities'
            return self.open_tab(p)
        text = self.say('updated', city=self.city(), x=', '.join(changed)) if changed else self.say('recap', x=', '.join(self.summary()))
        if p.origin:
            self.tab = 'flights'
            return text + ' ' + self.tab_flights(p)
        if p.budget or p.adults or p.dates:
            c = self.costs()
            text += ' ' + self.say('chosen_cost', total=f"{c['total']:.0f}", people=self.people())
        self.offer = 'activities'
        return text

    def tab_hotels(self, p=None):
        self.tab = 'hotels'
        price = self.night_price()
        text = self.say('hotels', city=self.city(), dates=self.dates_text(), people=self.people(), price=self.say('max_price', x=price) if price else '')
        names = [h['name'] for h in self.spots.hotels(self.dest, self.trip, 2)]
        if names:
            text += ' ' + self.say('hotel_names', x=join(names, self.lang))
        self.offer = 'flights'
        return text

    def tab_flights(self, p=None):
        self.tab = 'flights'
        t = self.trip
        km = self.rec.km(self.dest, t)
        self.offer = 'activities'
        if km < 350:
            return self.say('no_flight', city=self.city(), km=int(round(km, -1)), origin=t.origin[0])
        text = self.say('flights', origin=t.origin[0], h=round(flight_hours(km)), x=int(round(flight_price(km), -1)))
        return text if t.origin_known else text + ' ' + self.say('origin_guess')

    def tab_activities(self, p=None):
        self.tab = 'activities'
        wish = [x for x in (p.likes if p else []) if x in TASTES]
        self.spot_tag = wish[0] if wish else None
        found = self.spots.best(self.dest, self.trip, self.spot_tag, 3)
        self.offer = 'itinerary'
        if not found:
            self.spot_tag = None
            return self.say('no_spots', wish=self.tastes(wish))
        names = join([f"**{self.place_name(x)}**" for x in found], self.lang)
        text = self.say('spots', wish=self.tastes(wish[:1]), city=self.city(), x=names) if self.spot_tag else self.say('spots_all', city=self.city(), x=names)
        return text + ' ' + self.say('spots_end')

    def tab_itinerary(self, p=None):
        self.tab = 'itinerary'
        plan = self.plan()
        if not plan:
            return self.tab_activities(p)
        text = self.say('plan', n=len(plan), city=self.city(), x=f"**{self.place_name(plan[0][0][1])}**")
        days = self.weather_days()
        wet = [short_date(x['date'], self.lang) for x in days[:len(plan)] if x['real'] and x['rain'] >= 1]
        if wet and len(wet) < len(plan):
            when = join(wet[:3], self.lang)
            text += ' ' + self.say('plan_rain', x=('le ' + when) if self.lang == 'fr' else when)
        self.offer = 'hotels'
        return text

    def tab_weather(self, p=None):
        self.tab = 'weather'
        w = self.rec.weather(self.dest, self.trip.start.month)
        text = self.say('weather', month=self.month_name(self.trip.start.month), city=self.city(), a=round(w['tmax']), b=round(w['tmin']),
                        r=round(w['rain_days']), s=round(w['sun_hours']))
        real = [x for x in self.weather_days() if x['real']]
        if real:
            text += ' ' + self.say('weather_real', a=min(x['tmin'] for x in real), b=max(x['tmax'] for x in real), r=sum(x['rain'] >= 1 for x in real))
        elif (self.trip.start - date.today()).days >= 16:
            text += ' ' + self.say('weather_far')
        self.offer = 'activities'
        return text

    def tab_budget(self, p=None):
        c = self.costs()
        self.offer = 'hotels'
        return self.say('budget', people=self.people(), n=self.trip.stay(), city=self.city(), total=f"{c['total']:.0f}", f=f"{c['flight']:.0f}",
                        h=f"{c['hotel']:.0f}", l=f"{c['life']:.0f}")

    def tab_about(self, p=None):
        # the story of the city: Wikipedia in the language of the user, or the intro of the guide
        self.tab = 'activities'
        self.spot_tag = 'history' if re.search(r'histor|histoire', self.last.norm) else None
        d = self.d.loc[self.dest]
        name = {'hurghada': 'Hurghada', 'palermo': {'en': 'Palermo', 'fr': 'Palerme', 'es': 'Palermo'}}.get(self.dest) or self.short_city()
        name = name[self.lang] if isinstance(name, dict) else name
        fixes = {('cartagena', 'en'): 'Cartagena, Colombia', ('cartagena', 'fr'): 'Carthagène des Indes', ('mexicocity', 'fr'): 'Mexico', ('granada', 'es'): 'Granada',
                 ('nice', 'es'): 'Niza', ('newyork', 'en'): 'New York City', ('valencia', 'fr'): 'Valence (Espagne)', ('split', 'fr'): 'Split (Croatie)',
                 ('valencia', 'es'): 'Valencia', ('cancun', 'en'): 'Cancún', ('crete', 'en'): 'Crete', ('newyork', 'es'): 'Nueva York', ('split', 'es'): 'Split',
                 ('granada', 'fr'): 'Grenade (Espagne)', ('palma', 'fr'): 'Majorque', ('palma', 'en'): 'Mallorca', ('kyoto', 'fr'): 'Kyoto'}
        story = online.city_story(fixes.get((self.dest, self.lang), name), self.lang) if self.internet else None
        self.offer = 'activities'
        if story and len(story['text']) > 80:
            text = story['text']
            if len(text) > 520:
                text = text[:520].rsplit('. ', 1)[0] + '.'
            return text.replace('\u2014', ',') + ' ' + self.say('about_more', url=story['url'])
        # the guide can start with a note like ": Not to be confused with Alanya..."
        intro = re.sub(r'^\s*:[^.]*\.\s*', '', d['intro'])
        intro = intro[:500].rsplit('. ', 1)[0] + '.'
        # no Wikipedia page in French or Spanish (no internet, or the request failed): the guide is in English,
        # I say it instead of switching to English without a word
        if self.lang == 'en':
            return intro
        return self.say('story_not_loaded' if self.internet else 'guide_in_english') + '\n\n' + intro

    def tab_practical(self, p=None):
        c = COUNTRY.get(self.d.at[self.dest, 'country'])
        if not c:
            return self.tab_about(p)
        self.offer = 'activities'
        return self.say('practical', country=c[self.lang], speak=c['speak'][self.lang], money=c['money'])

    def place_name(self, place):
        name = place.get('name_' + self.lang) or place['name']
        return name[0].upper() + name[1:]

    # ------------------------------------------------------------------
    # small talk
    # ------------------------------------------------------------------
    def on_yes(self, offer):
        if offer and offer.startswith('show:'):
            return self.choose(offer[5:])          # after "why not X?": "yes, show it"
        if self.view != 'trip' and self.ideas:
            return self.choose(self.ideas[0]['id'])
        return getattr(self, 'tab_' + (offer or 'activities'))(None)

    def on_greet(self, p):
        return self.say('hello' if self.turns < 3 else 'hello_again')

    def on_how_are_you(self, p):
        return self.say('how_are_you')

    def on_bot_info(self, p):
        return self.say('bot_info', n=len(self.d))

    def on_help(self, p):
        return self.say('help')

    def on_thanks(self, p):
        return self.say('thanks_trip', city=self.short_city()) if self.dest else self.say('thanks')

    def on_goodbye(self, p):
        return self.say('bye')

    def on_compliment(self, p):
        if self.dest:
            return self.say('compliment') + ' ' + self.say('next_steps').split('. ', 1)[-1]
        return self.say('compliment') + ' ' + self.ask_next()

    def on_insult(self, p):
        return self.say('insult')

    def on_why(self, p):
        if self.dest:
            return self.say('why', city=self.city(), why=self.reasons({'id': self.dest, 'month': self.trip.start.month}))
        if self.ideas:
            return self.say('why', city=self.city(self.ideas[0]['id']), why=self.reasons(self.ideas[0]))
        return self.say('fallback')

    def on_recap(self, p):
        known = ([f'**{self.city()}**'] if self.dest else []) + self.summary()
        return self.say('recap', x=', '.join(known)) if known else self.say('recap_empty')

    def on_recommend(self, p):
        return self.suggest()

    def on_wish(self, p):
        return self.say('fallback')

    def on_reject(self, p):
        return self.others() if self.ideas or self.dest else self.suggest()

    def chips(self):
        # short answers that the user can click instead of typing
        if self.view == 'trip':
            order = ['hotels', 'flights', 'activities', 'coffee', 'itinerary', 'about']
            return ['b_' + x for x in order if x != self.tab][:4]
        if self.view == 'ideas':
            return ['b_cheaper', 'b_warmer', 'b_closer', 'b_other']
        if self.view == 'seasons':
            return ['b_winter', 'b_summer', 'b_cheaper', 'b_other']
        return []
