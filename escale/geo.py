# Cities of departure, names of the countries and regions in the three languages.

import math

# normalized name: (airport code, latitude, longitude, name to show)
CITIES = {}
for line in '''paris|PAR|48.86|2.35|Paris
lyon|LYS|45.76|4.84|Lyon
marseille,marsella|MRS|43.30|5.37|Marseille
nice,niza|NCE|43.70|7.27|Nice
toulouse|TLS|43.60|1.44|Toulouse
bordeaux,burdeos|BOD|44.84|-0.58|Bordeaux
nantes|NTE|47.22|-1.55|Nantes
lille|LIL|50.63|3.06|Lille
strasbourg|SXB|48.58|7.75|Strasbourg
montpellier|MPL|43.61|3.88|Montpellier
rennes|RNS|48.11|-1.68|Rennes
brussels,bruxelles,bruselas|BRU|50.85|4.35|Brussels
geneva,geneve,ginebra|GVA|46.20|6.14|Geneva
zurich|ZRH|47.38|8.54|Zurich
luxembourg|LUX|49.61|6.13|Luxembourg
london,londres|LON|51.51|-0.13|London
manchester|MAN|53.48|-2.24|Manchester
dublin|DUB|53.35|-6.26|Dublin
amsterdam|AMS|52.37|4.90|Amsterdam
berlin|BER|52.52|13.40|Berlin
munich,munchen|MUC|48.14|11.58|Munich
frankfurt,francfort|FRA|50.11|8.68|Frankfurt
madrid|MAD|40.42|-3.70|Madrid
barcelona,barcelone|BCN|41.39|2.17|Barcelona
valencia|VLC|39.47|-0.38|Valencia
seville,sevilla|SVQ|37.39|-5.99|Seville
lisbon,lisbonne,lisboa|LIS|38.71|-9.14|Lisbon
rome,roma|ROM|41.90|12.49|Rome
milan|MIL|45.46|9.19|Milan
vienna,vienne,viena|VIE|48.21|16.37|Vienna
prague,praga|PRG|50.08|14.44|Prague
warsaw,varsovie,varsovia|WAW|52.23|21.01|Warsaw
copenhagen,copenhague|CPH|55.68|12.57|Copenhagen
stockholm,estocolmo|STO|59.33|18.07|Stockholm
athens,athenes,atenas|ATH|37.98|23.73|Athens
algiers,alger,argel|ALG|36.75|3.06|Algiers
oran|ORN|35.70|-0.63|Oran
tunis,tunez|TUN|36.81|10.18|Tunis
casablanca|CAS|33.57|-7.59|Casablanca
dakar|DKR|14.72|-17.47|Dakar
abidjan|ABJ|5.36|-4.01|Abidjan
cotonou|COO|6.37|2.39|Cotonou
new york,nueva york|NYC|40.71|-74.01|New York
montreal|YMQ|45.50|-73.57|Montreal
toronto|YTO|43.65|-79.38|Toronto
los angeles|LAX|34.05|-118.24|Los Angeles
chicago|CHI|41.88|-87.63|Chicago
mexico city,ciudad de mexico|MEX|19.43|-99.13|Mexico City
bogota|BOG|4.71|-74.07|Bogotá
buenos aires|BUE|-34.60|-58.38|Buenos Aires'''.splitlines():
    names, code, lat, lon, label = line.split('|')
    for n in names.split(','):
        CITIES[n] = (code, float(lat), float(lon), label)

# code: names in English, French and Spanish, then currency and language
COUNTRY = {}
for line in '''PT|Portugal|Portugal|Portugal|EUR|Portuguese,portugais,portugués
ES|Spain|Espagne|España|EUR|Spanish,espagnol,español
FR|France|France|Francia|EUR|French,français,francés
IT|Italy|Italie|Italia|EUR|Italian,italien,italiano
GR|Greece|Grèce|Grecia|EUR|Greek,grec,griego
HR|Croatia|Croatie|Croacia|EUR|Croatian,croate,croata
ME|Montenegro|Monténégro|Montenegro|EUR|Montenegrin,monténégrin,montenegrino
MT|Malta|Malte|Malta|EUR|Maltese and English,maltais et anglais,maltés e inglés
GB|United Kingdom|Royaume-Uni|Reino Unido|GBP|English,anglais,inglés
IE|Ireland|Irlande|Irlanda|EUR|English,anglais,inglés
NL|Netherlands|Pays-Bas|Países Bajos|EUR|Dutch,néerlandais,neerlandés
BE|Belgium|Belgique|Bélgica|EUR|Dutch,néerlandais,neerlandés
DE|Germany|Allemagne|Alemania|EUR|German,allemand,alemán
AT|Austria|Autriche|Austria|EUR|German,allemand,alemán
CZ|Czechia|Tchéquie|Chequia|CZK|Czech,tchèque,checo
HU|Hungary|Hongrie|Hungría|HUF|Hungarian,hongrois,húngaro
PL|Poland|Pologne|Polonia|PLN|Polish,polonais,polaco
DK|Denmark|Danemark|Dinamarca|DKK|Danish,danois,danés
SE|Sweden|Suède|Suecia|SEK|Swedish,suédois,sueco
NO|Norway|Norvège|Noruega|NOK|Norwegian,norvégien,noruego
IS|Iceland|Islande|Islandia|ISK|Icelandic,islandais,islandés
FI|Finland|Finlande|Finlandia|EUR|Finnish,finnois,finés
TR|Turkey|Turquie|Turquía|TRY|Turkish,turc,turco
MA|Morocco|Maroc|Marruecos|MAD|Arabic and French,arabe et français,árabe y francés
TN|Tunisia|Tunisie|Túnez|TND|Arabic and French,arabe et français,árabe y francés
EG|Egypt|Égypte|Egipto|EGP|Arabic,arabe,árabe
ZA|South Africa|Afrique du Sud|Sudáfrica|ZAR|English and Afrikaans,anglais et afrikaans,inglés y afrikáans
TZ|Tanzania|Tanzanie|Tanzania|TZS|Swahili and English,swahili et anglais,suajili e inglés
MU|Mauritius|Maurice|Mauricio|MUR|Creole French and English,créole français et anglais,criollo francés e inglés
AE|United Arab Emirates|Émirats arabes unis|Emiratos Árabes Unidos|AED|Arabic and English,arabe et anglais,árabe e inglés
JP|Japan|Japon|Japón|JPY|Japanese,japonais,japonés
KR|South Korea|Corée du Sud|Corea del Sur|KRW|Korean,coréen,coreano
TH|Thailand|Thaïlande|Tailandia|THB|Thai,thaï,tailandés
VN|Vietnam|Vietnam|Vietnam|VND|Vietnamese,vietnamien,vietnamita
ID|Indonesia|Indonésie|Indonesia|IDR|Indonesian,indonésien,indonesio
SG|Singapore|Singapour|Singapur|SGD|English and Mandarin,anglais et mandarin,inglés y mandarín
US|United States|États-Unis|Estados Unidos|USD|English,anglais,inglés
CA|Canada|Canada|Canadá|CAD|French and English,français et anglais,francés e inglés
MX|Mexico|Mexique|México|MXN|Spanish,espagnol,español
BR|Brazil|Brésil|Brasil|BRL|Portuguese,portugais,portugués
CO|Colombia|Colombie|Colombia|COP|Spanish,espagnol,español
AR|Argentina|Argentine|Argentina|ARS|Spanish,espagnol,español'''.splitlines():
    code, en, fr, es, money, speak = line.split('|')
    COUNTRY[code] = {'en': en, 'fr': fr, 'es': es, 'money': money, 'speak': dict(zip(('en', 'fr', 'es'), speak.split(',')))}


def simple(name):
    import unicodedata
    name = unicodedata.normalize('NFD', name.lower()).encode('ascii', 'ignore').decode()
    return name.replace('-', ' ')


# every way to say a country, and its code
COUNTRIES = {simple(c[k]): code for code, c in COUNTRY.items() for k in ('en', 'fr', 'es')}
for word in ('maurice', 'mauritius', 'mauricio', 'malta', 'malte', 'singapore', 'singapour', 'singapur'):
    COUNTRIES.pop(word, None)         # they are destinations in my list
COUNTRIES.update({'uk': 'GB', 'england': 'GB', 'angleterre': 'GB', 'inglaterra': 'GB', 'scotland': 'GB', 'ecosse': 'GB', 'escocia': 'GB',
                  'usa': 'US', 'america': 'US', 'holland': 'NL', 'hollande': 'NL', 'holanda': 'NL', 'czech republic': 'CZ',
                  'republique tcheque': 'CZ', 'korea': 'KR', 'coree': 'KR', 'corea': 'KR', 'emirates': 'AE', 'emirats': 'AE',
                  'etats unis': 'US', 'eeuu': 'US'})

# regions: a continent or a list of destinations
REGION_WORDS = {}
for region, words in {
        'europe': 'europe,europa,european,europeenne,europeen,europea,europeo',
        'asia': 'asia,asie,asian,asiatique,asiatico',
        'africa': 'africa,afrique,african',
        'america': 'amerique,americas,north america,south america,amerique du sud,amerique latine,latin america,sudamerica,latinoamerica',
        'canaries': 'canary islands,canaries,canarias,islas canarias,iles canaries,canary',
        'balkans': 'balkans,balcanes',
        'scandinavia': 'scandinavia,scandinavie,escandinavia,nordic,nordique,pays nordiques',
        'alps': 'alps,alpes',
        'mediterranean': 'mediterranean,mediterranee,mediterraneo',
        'maghreb': 'maghreb,magreb,north africa,afrique du nord,norte de africa',
        'overseas': 'other continent,another continent,outside europe,hors europe,hors d europe,autre continent,fuera de europa,otro continente'}.items():
    for w in words.split(','):
        REGION_WORDS[w] = region

GROUPS = {
    'canaries': ['tenerife', 'laspalmas'],
    'balkans': ['split', 'dubrovnik', 'kotor', 'athens', 'santorini', 'crete'],
    'scandinavia': ['copenhagen', 'stockholm', 'tromso', 'reykjavik', 'rovaniemi'],
    'alps': ['chamonix', 'innsbruck', 'salzburg'],
    'mediterranean': ['barcelona', 'valencia', 'palma', 'nice', 'marseille', 'naples', 'palermo', 'athens', 'santorini', 'crete', 'dubrovnik',
                      'split', 'kotor', 'malta', 'antalya', 'djerba'],
    'maghreb': ['marrakech', 'essaouira', 'djerba']}


def distance(lat1, lon1, lat2, lon2):
    # kilometers between two points of the globe (haversine formula)
    a, b = math.radians(lat1), math.radians(lat2)
    h = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def in_zone(dest, d, zone):
    if zone in COUNTRY:
        return d['country'] == zone
    if zone in GROUPS:
        return dest in GROUPS[zone]
    if zone == 'overseas':
        return d['region'] != 'europe'
    return d['region'] == zone
