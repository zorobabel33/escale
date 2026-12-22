# Trips with several people who do not want the same thing ("I love the beach, Lea prefers museums
# and Sam wants to party"). Two parts:
# - find_members: who wants what, from one message (people found in each clause of the sentence)
# - aggregate: one score for the group from the score of each member (group recommender systems:
#   Masthoff 2015, Felfernig et al. 2018). The strategies are compared in experiments/group_strategies.py.
import re

import numpy as np

from .dates import MONTHS
from .geo import CITIES, COUNTRIES

# where one clause ends and the next one starts ("and" also cuts "museums and art": the second
# clause has nobody in it, so it goes to the same person as the clause before)
SPLIT = re.compile(r"\s*(?:[,;.!?]+|\b(?:and|et|y|but|mais|pero|while|whereas|tandis que|alors que|mientras(?: que)?)\b)\s*", re.I)

SELF = {'en': r"\b(?:i|i m|i d|me|myself)\b",
        'fr': r"\b(?:moi|je|j|perso|personnellement)\b",
        'es': r"\b(?:yo|a mi|me gusta|me gustan|me encanta|me encantan)\b"}
EVERYBODY = {'en': r"\b(?:we|us|everyone|all of us|both of us)\b",
             'fr': r"\b(?:nous|on|tout le monde|tous les deux|tous|toutes)\b",
             'es': r"\b(?:nosotros|nosotras|todos|todas|los dos|las dos)\b"}
RELATION = re.compile(r"\b(my|mon|ma|mes|mi|mis)\s+(\w+)", re.I)
RELATIONS = {'boyfriend', 'girlfriend', 'wife', 'husband', 'partner', 'sister', 'brother', 'friend', 'friends', 'mother',
             'mum', 'mom', 'father', 'dad', 'son', 'daughter', 'cousin', 'copain', 'copine', 'femme', 'mari', 'compagnon',
             'compagne', 'soeur', 'frere', 'ami', 'amie', 'amis', 'mere', 'pere', 'fils', 'fille', 'cherie', 'cheri',
             'novio', 'novia', 'esposa', 'esposo', 'marido', 'mujer', 'pareja', 'hermana', 'hermano', 'amigo', 'amiga',
             'madre', 'padre', 'hijo', 'hija', 'prima', 'primo'}
# "my sister" is "your sister" when the bot answers
YOUR = {'my': 'your', 'mon': 'ton', 'ma': 'ta', 'mes': 'tes', 'mi': 'tu', 'mis': 'tus'}
# capital words that are not first names
NOT_NAMES = {'i', 'moi', 'me', 'my', 'mon', 'ma', 'mes', 'je', 'j', 'nous', 'on', 'we', 'yo', 'mi', 'a', 'and', 'et', 'y', 'but',
             'mais', 'pero', 'the', 'le', 'la', 'les', 'el', 'los', 'las', 'for', 'pour', 'para', 'in', 'en', 'with', 'avec', 'con',
             'hello', 'hi', 'bonjour', 'salut', 'hola', 'ok', 'okay', 'oui', 'yes', 'si', 'no', 'non', 'also', 'aussi', 'tambien',
             'christmas', 'noel', 'navidad', 'easter', 'paques', 'europe', 'asia', 'africa', 'afrique'}

SHARED = 'all'
ME = 'me'


def find_members(nlu, p, minimum=2):
    """The members of the group and their tastes, or [] when fewer than minimum people want something.
    Each member: {'name': 'me', a first name or "your sister", 'likes': [...], 'dislikes': [...]}."""
    from .nlu import Parse, normalize       # here, nlu.py also imports this module
    lang = p.lang or 'en'
    people, current, waiting = {}, None, []
    for clause in SPLIT.split(p.text):
        if not clause.strip():
            continue
        q = Parse(text=clause, norm=normalize(clause), lang=lang)
        nlu.find_tastes(q)
        who = person(nlu, clause, q.norm, lang)
        if who:
            current = who
            people.setdefault(who, {'name': who, 'likes': [], 'dislikes': []})
            # what was said before the first person belongs to the one who writes ("quiero playa, Lea museos")
            if waiting and who != ME:
                people.setdefault(ME, {'name': ME, 'likes': [], 'dislikes': []})
                for likes, dislikes in waiting:
                    people[ME]['likes'] += likes
                    people[ME]['dislikes'] += dislikes
                waiting = []
        if not (q.likes or q.dislikes):
            continue
        if current is None:
            waiting.append((q.likes, q.dislikes))
            continue
        people[current]['likes'] += q.likes
        people[current]['dislikes'] += q.dislikes
    shared = people.pop(SHARED, None)
    members = [m for m in people.values() if m['likes']]
    if len(members) < minimum:
        return []
    for m in members:
        if shared:
            m['likes'] += shared['likes']
            m['dislikes'] += shared['dislikes']
        m['likes'] = list(dict.fromkeys(m['likes']))
        m['dislikes'] = [x for x in dict.fromkeys(m['dislikes']) if x not in m['likes']]
    return members


def person(nlu, clause, norm, lang):
    """Who this clause is about: ME, SHARED, "your sister", a first name, or None."""
    m = RELATION.search(clause)
    if m and re.sub(r'[^a-z]', '', normalize_word(m.group(2))) in RELATIONS:
        return f'{YOUR[m.group(1).lower()]} {m.group(2).lower()}'
    for word in re.findall(r"\b[A-ZÀ-Ý][\w'-]+", clause):
        if is_first_name(nlu, word):
            return word
    if re.search(EVERYBODY.get(lang, EVERYBODY['en']), norm):
        return SHARED
    if re.search(SELF.get(lang, SELF['en']), norm):
        return ME
    return None


def normalize_word(word):
    from .nlu import normalize
    return normalize(word).strip()


def is_first_name(nlu, word):
    w = normalize_word(word)
    if not w or w in NOT_NAMES or w in MONTHS or w in CITIES or w in COUNTRIES or w in nlu.names:
        return False
    # a taste word with a capital at the start of the sentence ("Beach for me") is not a name
    from .nlu import TASTE_PATTERNS
    return not any(pattern.fullmatch(w) for pattern in TASTE_PATTERNS.values())


# ----------------------------------------------------------------------
# one score for the group
# ----------------------------------------------------------------------
STRATEGIES = ('average', 'least misery', 'average without misery')
# experiments/group_strategies.py, 300 simulated groups: least misery serves best the least happy member
# (0.747 against 0.714 with all the tastes in one profile) and everyone gets a taste rated 4 or 5 in 68% of
# the ideas (58% before), with the same mean happiness (0.830 against 0.829)
DEFAULT = 'least misery'
MISERY = 0.4          # below this taste score, a member does not want to go (0 to 1, about 2/5 on the hand scores)


def aggregate(scores, strategy='average without misery'):
    """scores: one row per destination, one column per member (0 to 1). Returns one score per destination."""
    if strategy == 'average':
        return scores.mean(axis=1)
    if strategy == 'least misery':
        return scores.min(axis=1)
    # the mean, but a destination where one member is miserable goes down (Masthoff 2015)
    misery = np.clip(MISERY - scores, 0, None).sum(axis=1)
    return np.clip(scores.mean(axis=1) - misery, 0, 1)
