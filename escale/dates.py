# Reads the dates of the trip in a sentence, in English, French and Spanish:
# "from 10 to 17 February", "du 10 au 17 février", "in summer", "une semaine en mars", "next weekend"...

import re
from datetime import date, timedelta

MONTHS = {}
for number, words in enumerate([
        'january jan janvier janv enero', 'february feb fevrier fev febrero', 'march mar mars marzo',
        'april apr avril avr abril', 'may mai mayo', 'june jun juin junio', 'july jul juillet juil julio',
        'august aug aout agosto', 'september sept sep septembre septiembre', 'october oct octobre octubre',
        'november nov novembre noviembre', 'december dec decembre diciembre dic'], start=1):
    for w in words.split():
        MONTHS[w] = number
MONTH = '(' + '|'.join(sorted(MONTHS, key=len, reverse=True)) + ')'

SEASONS = {'winter': 'winter', 'hiver': 'winter', 'invierno': 'winter', 'spring': 'spring', 'printemps': 'spring',
           'primavera': 'spring', 'summer': 'summer', 'ete': 'summer', 'verano': 'summer', 'autumn': 'autumn',
           'fall': 'autumn', 'automne': 'autumn', 'otono': 'autumn'}
SEASON_MONTHS = {'winter': [12, 1, 2], 'spring': [3, 4, 5], 'summer': [6, 7, 8], 'autumn': [9, 10, 11]}

NUMBERS = {'a': 1, 'an': 1, 'one': 1, 'un': 1, 'une': 1, 'una': 1, 'two': 2, 'deux': 2, 'dos': 2, 'three': 3, 'trois': 3, 'tres': 3,
           'four': 4, 'quatre': 4, 'cuatro': 4, 'five': 5, 'cinq': 5, 'cinco': 5, 'six': 6, 'seis': 6, 'seven': 7, 'sept': 7,
           'siete': 7, 'eight': 8, 'huit': 8, 'ocho': 8, 'nine': 9, 'neuf': 9, 'nueve': 9, 'ten': 10, 'dix': 10, 'diez': 10,
           'twelve': 12, 'douze': 12, 'doce': 12, 'quinze': 15, 'fifteen': 15, 'quince': 15}
NUM = r'(\d{1,2}|' + '|'.join(sorted(NUMBERS, key=len, reverse=True)) + ')'
TH = r'(?:st|nd|rd|th|er)?'
TO = r'(?:to|until|till|through|and|au|jusqu au|et|al|hasta el|hasta|a|y|-|/)'


def to_int(word):
    return int(word) if word.isdigit() else NUMBERS[word]


def make_date(day, month, today, year=None):
    # without a year, it is the next time this date happens
    try:
        if year:
            return date(year + 2000 if year < 100 else year, month, day)
        d = date(today.year, month, day)
        return d if d >= today else date(today.year + 1, month, day)
    except ValueError:
        return None


def read_nights(t):
    m = re.search(rf'\b{NUM} (?:nights?|nuits?|noches?)\b', t)
    if m:
        return to_int(m.group(1))
    m = re.search(rf'\b{NUM} (?:full )?(?:days?|jours?|dias?)\b', t)
    if m and not re.search(rf'\b(?:in|dans|en|dentro de) {NUM} (?:days?|jours?|dias?)\b', t):
        return max(1, to_int(m.group(1)) - 1)
    # "in two weeks" is a date, "for two weeks" is a duration
    m = re.search(rf'(?<!\bin )(?<!\bdans )(?<!\bde )\b{NUM} (?:weeks?|semaines?|semanas?)\b(?! end)', t)
    if m:
        return 7 * to_int(m.group(1))
    if re.search(r'\b(?:long weekend|week ?end prolonge|puente)\b', t):
        return 3
    if re.search(r'\b(?:week ?ends?|fin de semana|finde)\b', t):
        return 2
    return None


def read_dates(text, today=None):
    """text must be normalized (lower case, no accents).
    Returns a dict with some of: start, end, month, season, nights."""
    today = today or date.today()
    t = re.sub(r"['’,]", ' ', text)
    t = re.sub(r'\s+', ' ', t)
    out = {}
    nights = read_nights(t)
    start = end = None

    # 2027-02-10 ... 2027-02-17
    iso = re.findall(r'\b(20\d\d)-(\d\d)-(\d\d)\b', t)
    # 10/02 - 17/02, day first like in France
    slash = re.findall(r'\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b', t)
    if iso:
        found = [make_date(int(d), int(m), today, int(y)) for y, m, d in iso]
        start, end = found[0], found[1] if len(found) > 1 else None
    elif slash:
        found = [make_date(int(d), int(m), today, int(y) if y else None) for d, m, y in slash if 1 <= int(m) <= 12]
        if found:
            start, end = found[0], found[1] if len(found) > 1 else None
    if not start:
        # 10 to 17 february / du 10 au 17 fevrier / del 10 al 17 de febrero
        m = re.search(rf'\b(\d{{1,2}}){TH} ?{TO} ?(?:the |el |le )?(\d{{1,2}}){TH} (?:of |de )?{MONTH}\b(?: (?:de )?(20\d\d))?', t)
        if m:
            month, year = MONTHS[m.group(3)], int(m.group(4)) if m.group(4) else None
            end = make_date(int(m.group(2)), month, today, year)
            start = make_date(int(m.group(1)), month, today, year)
            if start and end and start > end:
                # 28 to 4 january: the first day is in the month before
                before = 12 if month == 1 else month - 1
                start = make_date(int(m.group(1)), before, today, end.year - (month == 1))
    if not start:
        # february 10 to 17 / february 10 to march 2
        m = re.search(rf'\b{MONTH} (\d{{1,2}}){TH} ?{TO} ?(?:{MONTH} )?(\d{{1,2}}){TH}\b(?! ?(?:people|persons|adults|euros|eur|€))', t)
        if m:
            start = make_date(int(m.group(2)), MONTHS[m.group(1)], today)
            end = make_date(int(m.group(4)), MONTHS[m.group(3) or m.group(1)], today)
    if not start:
        # 28 december to 4 january, or only one date
        found = re.findall(rf'\b(\d{{1,2}}){TH} (?:of |de )?{MONTH}\b(?: (?:de )?(20\d\d))?', t)
        dates = [make_date(int(d), MONTHS[m], today, int(y) if y else None) for d, m, y in found]
        if not dates:
            dates = [make_date(int(d), MONTHS[m], today) for m, d in re.findall(rf'\b{MONTH} (\d{{1,2}}){TH}\b(?! ?(?:days|nights|jours|nuits|people))', t)]
        dates = [d for d in dates if d]
        if dates:
            start, end = dates[0], dates[1] if len(dates) > 1 else None
    if not start:
        start, n = relative(t, today)
        nights = nights or n

    if start:
        if end and end < start:
            end = make_date(end.day, end.month, today, start.year + 1)
        if end and end > start:
            nights = (end - start).days
        out['start'] = start
        out['month'] = start.month
        if nights:
            out['end'] = start + timedelta(days=min(nights, 60))
    else:
        m = re.search(rf'\b{MONTH}\b', re.sub(r'\b(?:you|we|i|it) may\b|(?<!\bin )\bmay (?:i|we|be)\b|\bmar\b(?! \d)', ' ', t))
        if m:
            out['month'] = MONTHS[m.group(1)]
        for w, season in SEASONS.items():
            # "l ete" and "en ete" are the summer, "a ete" is the verb
            if re.search(rf'\b{w}\b', t) and not (w == 'ete' and re.search(r'\b(?:a|ai|as|ont|avons|avez) ete\b', t)) \
                    and not (w == 'fall' and 'fall in love' in t):
                out.setdefault('season', season)
    if nights:
        out['nights'] = min(nights, 60)
    return out


def relative(t, today):
    # words that depend on today: tomorrow, next week, in two weeks, christmas...
    saturday = today + timedelta(days=(5 - today.weekday()) % 7)
    friday = saturday - timedelta(days=1)
    if friday < today:
        friday += timedelta(days=7)
    if re.search(r'\b(?:day after tomorrow|apres demain|pasado manana)\b', t):
        return today + timedelta(days=2), None
    if re.search(r'\b(?:tomorrow|demain)\b', t) or re.search(r'(?<!la )(?<!por la )\bmanana\b', t):
        return today + timedelta(days=1), None
    if re.search(r'\b(?:next weekend|(?:le )?week ?end prochain|proximo (?:fin de semana|finde))\b', t):
        return friday + timedelta(days=7 if (friday - today).days < 5 else 0), 2
    if re.search(r'\b(?:this weekend|ce week ?end|este (?:fin de semana|finde))\b', t):
        return friday, 2
    if re.search(r'\b(?:next week|semaine prochaine|proxima semana|semana que viene)\b', t):
        return today + timedelta(days=7 - today.weekday()), None
    if re.search(r'\b(?:next month|mois prochain|proximo mes|mes que viene)\b', t):
        month = today.month % 12 + 1
        return default_start(month, today), None
    m = re.search(rf'\b(?:in|dans|dentro de|en) {NUM} (days?|jours?|dias?|weeks?|semaines?|semanas?|months?|mois|meses|mes)\b', t)
    if m:
        unit = 1 if m.group(2)[0] in 'dj' else 30 if m.group(2)[0] == 'm' else 7
        return today + timedelta(days=to_int(m.group(1)) * unit), None
    if re.search(r'\b(?:christmas|xmas|noel|navidad|navidades)\b', t):
        return make_date(23, 12, today), 5
    # "new year s" needed a space after "year": "something warm for new year" at the end of a sentence was missed
    if re.search(r"\b(?:new year(?: ?s)?(?: eve)?|nouvel an|reveillon|ano nuevo|nochevieja|fin d annee)\b", t):
        return make_date(29, 12, today), 4
    if re.search(r'\b(?:valentine s?(?: day)?|saint valentin|san valentin)\b', t):
        return make_date(12, 2, today), 3
    return None, None


def default_start(month, today):
    # the user only gave a month: I take the second Saturday as an example, the calendar can change it
    year = today.year
    while True:
        d = date(year, month, 8)
        d += timedelta(days=(5 - d.weekday()) % 7)
        if d > today:
            return d
        # in the current month I prefer the next Saturday, if there is one
        if month == today.month and year == today.year:
            d = today + timedelta(days=(5 - today.weekday()) % 7 or 7)
            if d.month == month:
                return d
        year += 1


def season_of(month, lat=45):
    name = next(s for s, months in SEASON_MONTHS.items() if month in months)
    if lat < 0:
        return {'winter': 'summer', 'summer': 'winter', 'spring': 'autumn', 'autumn': 'spring'}[name]
    return name
