# Natural language understanding of the travel bot, for English, French and Spanish.
# 1. the language of the message (characters n-grams + small words)
# 2. the intent: TF-IDF + logistic regression trained on data/intents.json
# 3. the details of the trip with rules: dates, budget, travelers, tastes, places, critiques

import difflib
import json
import os
import re
import unicodedata
from dataclasses import dataclass, field

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from .dates import NUMBERS, read_dates, to_int
from .geo import CITIES, COUNTRIES, REGION_WORDS
from .group import find_members

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ('en', 'fr', 'es')

# words that people say, and their taste. The three languages are mixed, they almost never conflict.
# A star at the end means "and every word that starts like this".
TASTE_WORDS = {
    'beach': 'beach* plage* playa* sea seaside mer mar ocean* sunbath* bronz* tomar-el-sol baign* swim* nager snorkel* island* ile* isla* lagoon* lagon* bord-de-mer farniente-au-soleil',
    'culture': 'cultur* tradition* local-life vie-locale temple* templo* theatre* teatro* opera* festival* concert* music musique musica',
    'history': 'histor* histoire* ancient antique* antiguo* antigua* castle* chateau* castillo* ruin* ruine* monument* heritage patrimoine patrimonio medieval* medieva* archeolog* archaeolog* arqueolog* roman-empire old-town vieille-ville casco-antiguo cathedral* cathedrale* catedral* church* eglise* iglesia* palace* palais palacio*',
    'food': 'food* foodie* gastronom* restaurant* restaurante* eat eating manger bouffe cuisine* cocina comer comida* tapas street-food wine* vin vins vino* tasty degustation* sushi pizza pasta nourriture',
    'nightlife': 'nightlife night-life party partying parties club* clubbing bar bars fete* festif* festive* soiree* sortir boite* fiesta* discoteca* vida-nocturna vie-nocturne danc* danser bailar cocktail* biere* beer* cerveza*',
    'nature': 'nature naturaleza landscape* paysage* paisaje* forest* foret* bosque* lake* lac lacs lago* waterfall* cascade* cascada* wildlife animaux animales safari garden* jardin* volcan* mountain* montagne* montana* northern-light* aurora* aurore* fjord* fiord* outdoor* plein-air',
    'adventure': 'adventur* aventur* hik* trek* randonn* rando* senderismo surf* div* plong* bucear buceo climb* escalad* kayak* raft* sport* deport* sensation* adrenalin* bike velo* bici* quad parapent* paraglid* road-trip',
    'romance': 'romant* honeymoon lune-de-miel luna-de-miel couple pareja amoureux anniversary saint-valentin valentine*',
    'family': 'family famille familia* kid kids child children enfant* nino* ninos bebe* baby theme-park* parc-d-attraction* zoo* aquarium* acuario* disney*',
    'shopping': 'shopping shop shops boutique* compras tiendas market* marche* mercado* souk* souvenir* fashion mode vintage',
    'coffee': 'coffee* coffe cafe cafes coffee-shop* coffeeshop* cafeteria* salon-de-the brunch* patisserie* bakery latte espresso boulangerie*',
    'relax': 'relax* chill* calm* tranquil* quiet* rest repos* repose* detente detendre zen spa spas hammam* thermal* therme* massage* masaje* wellness bien-etre bienestar descans* se-poser yoga farniente',
    'snow': 'snow* neige* nieve* ski skis skiing skier esqui* esquiar snowboard* ski-resort sled* luge traineau* husky huskies raquettes noel-blanc',
    'art': 'art arts arte museum* musee* museo* galler* galerie* galeria* architect* arquitect* paint* peinture* pintura* street-art exposition* exhibition* expo expos design',
}
TASTES = list(TASTE_WORDS)

# the weather that the user wants
WARM = r"\b(warm|hot|heat|sun|sunny|chaud|chaleur|soleil|ensoleille|sol|calor|calido|caliente|soleado|tropical|tropiques)\b"
COOL = r"\b(cool|cooler|cold|fresh|fresco|frais|fraicheur|froid|frio|fria)\b"
NO_HEAT = r"(not too (?:hot|warm)|pas trop chaud|no (?:muy|demasiado) (?:calor|caliente)|sin mucho calor|hate the heat|(?:not|don t like|deteste|n aime pas|supporte pas) (?:the |la |trop )?(?:hot|heat|chaleur))"
NO_COLD = r"(not (?:too )?cold|pas (?:trop )?froid|no (?:muy |demasiado )?(?:frio)|hate the cold|(?:don t like|deteste|n aime pas|supporte pas) (?:the |le )?(?:cold|froid)|sin frio)"

NEGATION = re.compile(r"\b(no|not|don t|dont|doesn t|isn t|without|never|hate|hates|dislike|avoid|avoiding|except|pas|sans|deteste|detestons|aucun|aucune|eviter|evite|ni|"
                      r"sauf|odio|odiamos|sin|nada|evitar|nunca|excepto|tired of|fed up with|bored of|marre)\b")
WHY_NOT = r"\b(?:why not|why don t you (?:suggest|propose)|pourquoi pas|pourquoi (?:tu )?(?:ne )?(?:proposes?|conseilles?) pas|por que no)"
CLAUSE = re.compile(r"(?:[,;.!?]+|\bbut\b|\bmais\b|\bpero\b|\bhowever\b|\bpar contre\b|\bplutot\b|\brather\b|\binstead\b|\bsino\b|\bi (?:love|like|want|prefer)\b|\bj (?:aime|adore|veux|prefere)\b|\bme (?:gusta|encanta)\b)")

# critiques of the destination on screen: each one changes the next search
CRITIQUES = {
    'cheaper': r"\b(cheaper|less expensive|too expensive|too much money|over (?:my |our )?budget|moins chere?s?|trop chere?s?|trop couteux|mas baratos?|mas baratas?|demasiado caro|muy caro|mas economico)\b",
    'warmer': r"\b(warmer|hotter|more sun|sunnier|too cold|plus chaud|plus de soleil|plus ensoleille|trop froid|mas calor|mas calido|mas sol|demasiado frio|mucho frio)\b",
    'cooler': r"\b(cooler|less hot|too hot|colder|plus frais|moins chaud|trop chaud|plus froid|mas fresco|menos calor|demasiado calor|mucho calor)\b",
    'closer': r"\b(closer|nearer|less far|too far|not (?:too |so )?far|shorter flight|plus pres|plus proche|moins loin|trop loin|pas (?:trop )?loin|mas cerca|menos lejos|demasiado lejos|muy lejos|no (?:muy )?lejos|cerca de casa)\b",
    'farther': r"\b(farther|further|more exotic|exotic|far away|plus loin|plus exotique|exotique|depaysant|depaysement|mas lejos|exotico|mas exotico)\b",
    'quieter': r"\b(quieter|calmer|less touristy|less tourists|less crowded|too touristy|too crowded|off the beaten|away from (?:the )?(?:tourists|crowds?)|loin des? (?:la foule|touristes)|lejos de los turistas|hidden gem|plus calme|moins touristique|trop touristique|moins de monde|trop de monde|hors des sentiers|mas tranquilo|menos turistico|demasiado turistico|menos gente)\b",
    'livelier': r"\b(livelier|more lively|too quiet|too calm|more fun|plus anime|plus vivant|trop calme|mas animado|demasiado tranquilo|mas fiesta)\b",
}

BUDGET_LOW = r"\b(cheap|low cost|low budget|small budget|tight budget|not (?:too )?expensive|backpack\w*|pas (?:trop )?chere?s?|petit budget|pas beaucoup d argent|budget serre|economique|etudiants?|students?|barato|baratos|barata|poco dinero|economico|fauche|broke)\b"
BUDGET_HIGH = r"\b(luxur\w+|luxe|lujo|lujoso|high end|five stars?|5 stars?|5 etoiles|cinq etoiles|5 estrellas|no limit|sans limite|haut de gamme|splurge|money is not a problem)\b"

# which tab of the trip the user asks about. It is stronger than the classifier.
ASKS = [
    ('itinerary', r"\b(itinerar\w+|day by day|jour par jour|dia a dia|dia por dia|programme|program|planning|schedule|plan (?:my|our|the|me) (?:trip|days|stay)|organise (?:mon|notre|le) (?:sejour|voyage)|plan de viaje|route)\b"),
    ('flights', r"\b(flights?|fly|plane|planes|airline\w*|vols?|avions?|vuelos?|avion|volar|billets?)\b"),
    ('hotels', r"\b(hotels?|hostels?|hostal\w*|airbnb|booking|trivago|where (?:to|can (?:i|we)) (?:sleep|stay)|accommodation|place to stay|rooms?|auberges?|logements?|hebergements?|dormir|ou loger|loger|alojamientos?|hospedaje|habitacion\w*)\b"),
    ('weather', r"\b(weather|forecast|temperature\w*|rain|raining|meteo|quel temps|temps qu il|fait il (?:beau|chaud|froid)|pleut|pluie|tiempo hace|que tiempo|clima|llueve|lluvia)\b"),
    ('budget', r"\b(how much|cost|costs|combien (?:ca|cela|coute|il|on)|coute|couter|cuanto|cuesta|prix total|total price|estimation)\b"),
    ('about', r"\b(tell me (?:more )?about|know (?:more )?about|history of|parle moi|raconte|en savoir plus|dis m en plus|histoire de (?:la ville|cette ville)|cuentame|hablame|saber mas|historia de la ciudad|describe)\b"),
    ('practical', r"\b(visa|visas|passport|passeport|pasaporte|currency|monnaie|devise|moneda|language do|langue|quelle langue|idioma|plug|prise|time difference|decalage|diferencia horaria|time zone|safe|dangerous|securite|dangereux|seguro|peligroso)\b"),
    ('activities', r"\b(things to do|what (?:to|can (?:i|we)) (?:do|see|visit)|activit\w+|actividad\w*|spots?|sights?|sightseeing|places to (?:visit|see|go|eat)|to visit|quoi (?:faire|voir|visiter)|que (?:faire|voir|visiter|hacer|ver|visitar)|a (?:faire|voir|visiter)|lieux|endroits?|sitios|lugares|bons plans|where (?:to|can (?:i|we)) (?:eat|drink|go out)|ou (?:manger|boire|sortir)|donde (?:comer|beber|salir))\b"),
]


def normalize(text):
    text = unicodedata.normalize('NFD', text.lower()).encode('ascii', 'ignore').decode()
    text = re.sub(r'week[- ]end', 'weekend', text)
    text = re.sub(r"[^a-z0-9/.,;!?\-]+", ' ', text.replace("'", ' '))
    text = re.sub(r'(?<=[a-z])-(?=[a-z])', ' ', text)       # "pouvez-vous" becomes "pouvez vous"
    return re.sub(r'\s+', ' ', text).strip()


def make_pattern(words):
    parts = []
    for w in words.split():
        w = w.replace('-', ' ')
        parts.append(re.escape(w[:-1]) + r'\w*' if w.endswith('*') else re.escape(w))
    return re.compile(r'\b(?:' + '|'.join(sorted(parts, key=len, reverse=True)) + r')\b')


TASTE_PATTERNS = {k: make_pattern(v) for k, v in TASTE_WORDS.items()}

# small words that only exist in one language, they are the best clue in a short message
SMALL_WORDS = {
    'en': 'the i you we my our is are what where when how to for with and want would like love please hello hi hey thanks thank yes in of it this that can could show me give find go going something cheap budget from next week day days people about',
    'fr': 'le la les je tu on nous vous mon ma mes notre est sont quoi ou quand comment pour avec et veux voudrais aimerais aime adore bonjour salut coucou merci oui dans du des un une c ca ce cette qui que moi donne montre trouve partir aller pas cher semaine jour jours personnes au aux vers en plutot envie je j ai d l s il te plait',
    'es': 'el los las yo tu nosotros mi mis nuestro es son que donde cuando como para con y quiero quisiera gustaria gusta encanta hola buenas gracias si en del de una un este esta me dame muestra busca ir viajar barato semana dia dias personas al por favor somos vamos algo quiere playa sol',
    'it': 'il gli sono che dove quando come per con vorrei voglio ciao grazie di della una mare viaggio andare siamo settimana giorni persone mi piace',
    'de': 'der die das ich du wir mein ist sind was wo wann wie fur mit und mochte will hallo danke ja nein im ein eine nach reisen strand woche tage personen gerne',
    'pt': 'eu nos meu minha sao onde quando como para com quero gostaria ola obrigado obrigada sim em uma praia viajar semana dias pessoas voce nao',
}
SMALL_WORDS = {k: set(v.split()) for k, v in SMALL_WORDS.items()}


@dataclass
class Parse:
    text: str = ''
    norm: str = ''
    lang: str = None                 # None if I can't be sure (for example only "Lisbon")
    unknown_lang: bool = False       # Italian, German... I can recognize them but not speak them
    intent: str = 'fallback'
    confidence: float = 0.0
    ask: str = None                  # tab of the trip: hotels, flights, activities...
    dates: dict = field(default_factory=dict)
    likes: list = field(default_factory=list)
    dislikes: list = field(default_factory=list)
    climate: str = None              # warm, cool, nofreeze, noheat
    budget: float = None             # euros
    budget_unit: str = 'total'       # total, person, night, day
    level: int = None                # 1 cheap, 3 luxury
    adults: int = None
    children: int = None
    destinations: list = field(default_factory=list)
    refused: list = field(default_factory=list)      # destinations that the user doesn't want
    unknown_city: str = None
    origin: tuple = None             # (name, code, lat, lon)
    countries: list = field(default_factory=list)
    regions: list = field(default_factory=list)
    refused_zones: list = field(default_factory=list)
    critiques: list = field(default_factory=list)
    max_hours: float = None          # "5 hours of flight maximum"
    position: int = None             # "the second one"
    members: list = field(default_factory=list)   # a group: who wants what (group.py)
    why_not: bool = False            # "why not Rome?": a question about a place, not a refusal

    def has_details(self):
        return bool(self.dates or self.likes or self.dislikes or self.climate or self.budget or self.level or self.adults
                    or self.countries or self.regions or self.refused_zones or self.origin or self.max_hours)


class NLU:
    def __init__(self, destinations):
        with open(os.path.join(ROOT, 'data', 'intents.json'), encoding='utf-8') as f:
            data = json.load(f)
        x, y, langs = [], [], []
        for intent, by_lang in data.items():
            for lang, sentences in by_lang.items():
                for s in sentences:
                    x.append(normalize(s))
                    y.append(intent)
                    langs.append(lang)
        self.intent_model = Pipeline([
            ('tfidf', FeatureUnion([('words', TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=r'\b\w+\b')),
                                    ('chars', TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), sublinear_tf=True))])),
            ('lr', LogisticRegression(C=12, max_iter=3000, class_weight='balanced'))]).fit(x, y)
        self.lang_model = Pipeline([
            ('tfidf', TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 4), sublinear_tf=True)),
            ('lr', LogisticRegression(C=10, max_iter=3000, class_weight='balanced'))]).fit(x, langs)
        self.classes = list(self.intent_model.classes_)
        self.load_names(destinations)

    # ------------------------------------------------------------------
    # names of places
    # ------------------------------------------------------------------
    def load_names(self, destinations):
        self.names = {}
        for dest, d in destinations.iterrows():
            for col in ('en', 'fr', 'es'):
                name = normalize(d[col])
                # "madeira", "algarve (lagos)" give both "algarve" and "lagos"
                for part in re.split(r'[()]', str(d[col])):
                    part = normalize(part)
                    if part and part not in ('espagne', 'colombie'):
                        self.names[part] = dest
                self.names[name] = dest
        self.names.update({k: v for k, v in {
            'lisbonne': 'lisbon', 'nyc': 'newyork', 'new york city': 'newyork', 'big apple': 'newyork', 'marrakesh': 'marrakech', 'marakech': 'marrakech',
            'phi phi': 'phuket', 'lanzarote': 'laspalmas', 'grande canarie': 'laspalmas', 'iceland': 'reykjavik', 'islande': 'reykjavik', 'islandia': 'reykjavik',
            'lapland': 'rovaniemi', 'laponie': 'rovaniemi', 'laponia': 'rovaniemi', 'sicily': 'palermo', 'sicile': 'palermo', 'sicilia': 'palermo',
            'majorque': 'palma', 'majorca': 'palma', 'crete': 'crete', 'creta': 'crete', 'malte': 'malta', 'la valette': 'malta', 'mexico df': 'mexicocity',
            'cdmx': 'mexicocity', 'mont blanc': 'chamonix', 'red sea': 'hurghada', 'mer rouge': 'hurghada', 'mar rojo': 'hurghada', 'le cap': 'capetown',
            'ile maurice': 'mauritius', 'maurice': 'mauritius', 'singapore': 'singapore', 'estanbul': 'istanbul', 'stambul': 'istanbul'}.items()
            if v in destinations.index})
        # these names are also normal words or countries in one of the languages, they need a capital letter or "to ..."
        self.risky = {'nice', 'seul', 'split', 'porto', 'valence', 'maurice', 'grenade', 'granada', 'le cap', 'lagos', 'cancun', 'mexico', 'palma', 'ubud'} & set(self.names)
        self.name_list = sorted(self.names, key=len, reverse=True)

    def find_places(self, p):
        t = ' ' + re.sub(r'[,.;!?]', ' , ', p.norm) + ' '
        t = re.sub(r'\s+', ' ', t)
        raw_words = set(re.findall(r"[A-ZÉÈÎÀÂÔ][\w\-']+", p.text[1:] if p.text[:1].isupper() else p.text))
        capitals = {normalize(w) for w in raw_words}

        # departure city first, so "from Paris to Rome" doesn't propose Paris
        go = (r"(?:from|leaving(?: from)?|departing(?: from)?|departure|depart (?:de|from)|au depart d[eu]?|depuis|partant de|(?:je|on|nous) (?:pars|part|partons|partirai|partirait|partirons) (?:de|d)|"
              r"(?:habite|habitons|vis) (?:a|en)|live in|based in|desde|salgo de|salimos de|salida (?:de|desde)|saliendo de|vivo en|vivimos en|de(?= \w+ (?:a|vers|pour) ))")
        for name in sorted(CITIES, key=len, reverse=True):
            m = re.search(rf' {go} (?:the )?({re.escape(name)})\b', t)
            if m:
                code, lat, lon, label = CITIES[name]
                p.origin = (label, code, lat, lon)
                t = t[:m.start()] + ' , ' + t[m.end():]
                break

        def negative(start):
            before = re.split(r' , | but | mais | pero ', t[:start])[-1]
            # "why not Rome?" was read as a refusal: the bot answered "Okay, I forget Rome"
            if re.search(WHY_NOT + r'(?: (?:the|la|le|les|el|los|las|l))? *$', before):
                p.why_not = True
                return False
            before = re.sub(r'\b(pas|not|no) (trop |too |muy )?(chere?s?|expensive|caro|loin|far|lejos)\b', ' ', before)     # "hotel pas cher a Prague"
            return bool(NEGATION.search(' '.join(before.split()[-7:])))

        for name in self.name_list:
            for m in re.finditer(rf' {re.escape(name)}(?= )', t):
                if name in self.risky:
                    to = re.search(r'(?: to| in| pour| vers| para| of' + ('' if p.lang == 'en' else '| a| en') + r'| choose| choisis| elijo| about| visiter| visit| visitar| ou| or| o| hotels?)$', t[:m.start()])
                    alone = t.replace(',', '').strip() == name
                    if not (to or alone or any(w in capitals for w in name.split())):
                        continue
                    if name == 'mexico' and p.lang != 'fr':
                        continue               # in English and Spanish it is the country
                (p.refused if negative(m.start()) else p.destinations).append((m.start(), self.names[name]))
                t = t[:m.start()] + ' ' + '#' * (len(name)) + t[m.end():]
        p.destinations = list(dict.fromkeys(d for _, d in sorted(p.destinations)))
        p.refused = list(dict.fromkeys(d for _, d in p.refused if d not in p.destinations))

        for table, good in ((COUNTRIES, p.countries), (REGION_WORDS, p.regions)):
            for name in sorted(table, key=len, reverse=True):
                for m in re.finditer(rf' {re.escape(name)}(?= )', t):
                    (p.refused_zones if negative(m.start()) else good).append(table[name])
                    t = t[:m.start()] + ' ' + '#' * len(name) + t[m.end():]

        # typos: "barcelonne", "marakesh"
        if not p.destinations and not p.refused and not p.countries:
            for w in re.findall(r'[a-z]{5,}', t):
                close = difflib.get_close_matches(w, [n for n in self.names if len(n) > 4 and ' ' not in n and n not in self.risky], n=1, cutoff=0.84)
                if close and not self.common_word(w):
                    p.destinations.append(self.names[close[0]])
                    break
        if not (p.destinations or p.countries or p.regions or p.refused or p.refused_zones):
            p.unknown_city = self.unknown_place(p)

    def common_word(self, w):
        if any(pattern.search(w) for pattern in TASTE_PATTERNS.values()):
            return True
        return w in self.intent_model.named_steps['tfidf'].transformer_list[0][1].vocabulary_

    def unknown_place(self, p):
        # "I want to go to Oslo": Oslo is not in my list, but it is a name after "to"
        m = re.search(r"\b(?:to|in|visit|about|à|a|en|au|aux|vers|visiter|pour|para|visitar)\s+((?:[A-ZÉÈÎÀÂÔÖÜÅÁÍ][\w'\-]+)(?:\s+(?:de|del|di|of|la|sur)?\s*[A-ZÉÈÎÀÂÔÅ][\w'\-]+)*)", p.text)
        if not m:
            return None
        name = m.group(1).strip()
        n = normalize(name)
        if re.match(r"(english|french|spanish|italian|german|anglais|francais|espagnol|ingles|frances|espanol)\b", n):
            return None                        # "in English please" is a language, not a city
        if read_dates(n) or n in CITIES and p.origin or n not in CITIES and self.common_word(n.split()[0]):
            return None
        return name

    # ------------------------------------------------------------------
    # other details
    # ------------------------------------------------------------------
    def find_tastes(self, p):
        # the sentence is cut in clauses, so "I love beaches but no museums" gives one like and one dislike
        # the "shops" of "coffee shops" are not shopping
        t = re.sub(r'\bcoff?ee? shops?\b', 'coffeeshop', p.norm)
        # "no nightlife, no museums" and "sans plage ni musee" need the negation close to the word
        pos = 0
        clauses = []
        for m in CLAUSE.finditer(t):
            clauses.append(t[pos:m.start()])
            pos = m.start() if m.group(0)[0].isalpha() else m.end()
        clauses.append(t[pos:])
        for clause in clauses:
            for taste, pattern in TASTE_PATTERNS.items():
                for m in pattern.finditer(clause):
                    if taste == 'family' and re.search(r'(no|without|sans|sin) (kids|children|enfants|ninos)', clause):
                        continue
                    if m.group(0) == 'mar' and p.lang != 'es':        # "mar" is the sea only in Spanish
                        continue
                    before = clause[:m.start()]
                    # "je ne veux pas de plage", "not only beach" is not a refusal
                    refused = NEGATION.search(before) and not re.search(r'\b(not only|pas (?:que|seulement)|no solo|pas (?:trop )?chere?s?|not (?:too )?expensive|why not|pourquoi pas|no problem|not (?:too )?far|pas (?:trop )?loin)\b', before)
                    (p.dislikes if refused else p.likes).append(taste)
        if re.search(NO_HEAT, t):
            p.climate = 'noheat'
        elif re.search(NO_COLD, t):
            p.climate = 'warm'
        elif re.search(WARM, t) and not re.search(r'\b(hot|thermal) (spring|bath)', t):
            p.climate = 'warm'
        elif re.search(COOL, t) and not re.search(r'\b(cool|super cool|c est cool|that s cool)[ !.]*$', t):
            p.climate = 'cool'
        p.likes = list(dict.fromkeys(p.likes))
        p.dislikes = [x for x in dict.fromkeys(p.dislikes) if x not in p.likes]

    def find_budget(self, p):
        t = re.sub(r'(\d)[ .,](?=\d{3}\b)', r'\1', self.money_text)
        m = re.search(r'(\d+(?:[.,]\d+)?)\s?(k)?\s?(€|euros?|eur\b|\$|dollars?|usd|£|pounds?|gbp|livres|dolares|balles)', t) \
            or re.search(r'(€|\$|£)\s?(\d+(?:[.,]\d+)?)\s?(k)?', t) \
            or re.search(r'\bbudget\D{0,18}?(\d{3,6}|\d+(?=k\b))\s?(k)?\b', t) or re.search(r'\b(\d{3,6})\D{0,8}(budget|presupuesto)', t) \
            or re.search(r'\bpresupuesto\D{0,14}?(\d{3,6})\b()', t)
        if m:
            groups = [g for g in m.groups() if g]
            value = float(next(g for g in groups if re.match(r'\d', g)).replace(',', '.'))
            if 'k' in groups:
                value *= 1000
            # rough rates, it is only to understand the size of the budget
            money = ' '.join(groups)
            if re.search(r'£|pound|gbp|livres', money):
                value *= 1.15
            elif re.search(r'\$|dollar|usd|dolares', money):
                value *= 0.9
            p.budget = round(value)
            after = normalize(t[m.start():m.end() + 30])
            if re.search(r'(a|per|par|la|each|the) (night|nuit|nuitee)|por noche|la noche|/ ?(night|nuit|noche)', after):
                p.budget_unit = 'night'
            elif re.search(r'(a|per|par) (day|jour)|al dia|por dia|/ ?(day|jour|dia)', after):
                p.budget_unit = 'day'
            elif re.search(r'(per|each|par|a|por|/) ?(person|personne|pers|persona|tete|head)|\beach\b|\bchacun|cada uno', after):
                p.budget_unit = 'person'
        if re.search(BUDGET_LOW, p.norm):
            p.level = 1
        elif re.search(BUDGET_HIGH, p.norm):
            p.level = 3

    def find_people(self, p):
        t = p.norm
        n = r'(\d{1,2}|' + '|'.join(k for k in NUMBERS if k not in ('a', 'an')) + ')'
        kids = re.search(rf'\b{n} (?:(?:small|young|jeunes|petits|little) )?(?:kids?|child|children|enfants?|ninos?|hijos?|bebes?|baby|babies)\b', t)
        if kids:
            p.children = min(6, to_int(kids.group(1)))
        elif re.search(r'\b(?:with|avec|con) (?:my|our|the|mes|nos|les|mis|nuestros|los|des)? ?(?:kids|children|enfants|ninos|hijos)\b', t):
            p.children = 2
        m = re.search(rf'\b(?:we are|we re|there are|there will be|on est|on sera|nous sommes|nous serons|somos|seremos|for|pour|para|a|of|de)(?: a group of| un groupe de)? {n}(?: (people|persons?|adults?|friends|travelers|personnes?|pers|adultes?|amis|potes|personas?|adultos?|amigos))?\b(?! ?(?:nights?|days?|weeks?|euros?|eur|months?|nuits?|jours?|semaines?|mois|noches|dias|semanas?|meses|kids|children|enfants|ninos|th|er|k\b|\d|hour|heure|hora|/|(?:january|february|march|april|may|june|july|august|september|october|november|december|janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|de |au |to |al )))', t)
        strong = m and (m.group(2) or re.search(r'we|on |nous|somos|seremos|there', m.group(0)) or re.match(rf'(?:for|pour|para) {n}$', m.group(0)) and to_int(m.group(1)) > 1)
        if not strong and p.lang == 'fr':
            # "une semaine a deux", "on part a 4"
            together = re.search(r'\b(?:part|partons|partir|voyage|serait|etre|semaine|jours|sejour|vacances|\w+) a (deux|trois|quatre|cinq|six|[2-9])()\b(?! ?(?:\w*h\b|heures?|jours|semaines|mois|nuits|km|euros|\d))', t)
            if together:
                p.adults = to_int(together.group(1))
        if strong:
            p.adults = to_int(m.group(1))
            if 'friends' in m.group(0) and 'with' in t:
                p.adults += 1
        elif not p.adults:
            m = re.search(rf'\b{n} (people|persons|adults?|travelers|personnes|pers|adultes?|personas|adultos)\b', t)
            f = re.search(rf'\b(?:with|avec|con) {n} (?:friends?|amis?|amies?|potes?|copains|copines|amigos?|amigas?)\b', t)
            if m:
                p.adults = to_int(m.group(1))
            elif f:
                p.adults = to_int(f.group(1)) + 1
            elif re.search(r'\b(alone|solo|by myself|on my own|just me|seule?|tout seul|toute seule|sola)\b', t):
                p.adults = 1
            elif re.search(r'\b(couple|my (?:girlfriend|boyfriend|wife|husband|partner)|ma (?:copine|femme|cherie|compagne|meuf)|mon (?:copain|mari|cheri|mec|compagnon)|en amoureux|mi (?:novia|novio|mujer|marido|pareja)|en pareja|honeymoon|lune de miel|luna de miel)\b', t):
                p.adults = 2
                if 'romance' not in p.likes and 'romance' not in p.dislikes:
                    p.likes.append('romance')
            elif re.search(r'\b(?:en|in|as a) (?:famille|family|familia)\b|\bwith my family\b|\bavec ma famille\b|\bcon mi familia\b', t):
                # "a family of 5" is 2 adults and 3 children
                size = re.search(rf'\b(?:famille|family|familia) (?:de|of) {n}\b', t)
                p.adults, p.children = 2, p.children or (max(1, to_int(size.group(1)) - 2) if size else 2)
        if p.children:
            # "we are 4 with 2 kids" means 2 adults
            if p.adults and p.adults > p.children and re.search(r'\b(we are|on est|on part|nous sommes|nous partons|somos)\b', t) and re.search(r'\b(with|dont|including|avec|incluyendo|con)\b', t) \
                    and not re.search(r'\badult', t):
                p.adults -= p.children
            if 'family' not in p.likes:
                p.likes.append('family')

    def find_language(self, text, norm):
        words = re.findall(r'[a-z]+', norm)
        if not words:
            return None, False
        scores = {k: sum(w in s for w in words) for k, s in SMALL_WORDS.items()}
        if re.search(r'[¿¡ñ]', text):
            scores['es'] += 3
        if re.search(r"[êèàçùûœ]|\b[jdlcnsqm]'", text.lower()):
            scores['fr'] += 2
        if 'ß' in text or 'ä' in text:
            scores['de'] += 3
        if re.search(r'ã|õ', text):
            scores['pt'] += 3
        best = max(scores, key=scores.get)
        ours = max(LANGS, key=lambda k: scores[k])
        if best not in LANGS and scores[best] >= scores[ours] + 2:
            return None, True
        proba = dict(zip(self.lang_model.classes_, self.lang_model.predict_proba([norm])[0]))
        total = {k: proba[k] + 0.5 * scores[k] for k in LANGS}
        order = sorted(LANGS, key=lambda k: -total[k])
        # a short message can be the same in every language ("Lisbon", "ok"): I keep the language of the chat
        if total[order[0]] - total[order[1]] < (0.45 if len(words) > 1 else 0.55):
            return None, False
        return order[0], False

    # ------------------------------------------------------------------
    def parse(self, text, current_lang='en', today=None):
        p = Parse(text=text.strip(), norm=normalize(text))
        self.money_text = text.lower().replace(' ', ' ').replace('\xa0', ' ')
        p.lang, p.unknown_lang = self.find_language(text, p.norm)
        guess = p.lang or current_lang
        known = p.lang
        p.lang = guess
        self.find_places(p)
        p.dates = read_dates(p.norm, today)
        self.find_tastes(p)
        self.find_budget(p)
        self.find_people(p)
        p.members = find_members(self, p)
        p.critiques = [k for k, pattern in CRITIQUES.items() if re.search(pattern, p.norm)]
        for intent, pattern in ASKS:
            if re.search(pattern, p.norm):
                p.ask = intent
                break
        p.position = self.find_position(p.norm)
        m = re.search(r'(\d{1,2}) ?h(?:ours?|eures?|oras?)? (?:of |de |d )?(?:flights?|fly\w*|vols?|avion|vuelo|plane)|(?:flights?|vols?|vuelos?)\D{0,30}?(\d{1,2}) ?h(?:ours?|eures?|oras?)?\b', p.norm)
        if m:
            p.max_hours = float(m.group(1) or m.group(2))
            p.ask = None

        proba = self.intent_model.predict_proba([p.norm])[0]
        k = int(np.argmax(proba))
        p.intent, p.confidence = self.classes[k], float(proba[k])
        p.lang = known
        return p

    @staticmethod
    def find_position(t):
        for k, pattern in enumerate([r'\b(the )?(first|1st)( one)?\b|\b(le |la )?(premiere?|1er|1ere)\b|\b(el |la )?primer[oa]?\b',
                                     r'\b(second|2nd)\b|\b(deuxieme|seconde?|2e|2eme)\b|\bsegund[oa]\b',
                                     r'\b(third|3rd)\b|\b(troisieme|3e|3eme)\b|\btercer[oa]?\b',
                                     r'\b(fourth|4th)\b|\b(quatrieme|4e|4eme)\b|\bcuart[oa]\b']):
            if re.search(pattern, t):
                return k
        return None
