import numpy as np
import pytest

from escale import group, text


@pytest.mark.parametrize('sentence, lang', [
    ("moi j'adore la plage, Léa préfère les musées et Sam veut faire la fête", 'fr'),
    ('I love the beach, Lea prefers museums and art and Sam wants to party', 'en'),
    ('a mí me encanta la playa, Lea prefiere los museos y Sam quiere fiesta', 'es'),
])
def test_who_wants_what(bot, sentence, lang):
    members = {m['name'].replace('é', 'e'): m['likes'] for m in bot.nlu.parse(sentence, lang).members}
    assert members == {'me': ['beach'], 'Lea': ['art'], 'Sam': ['nightlife']}


def test_relations_and_shared_wishes(bot):
    members = bot.nlu.parse('my sister loves hiking but I prefer food and wine, we all love history', 'en').members
    assert {m['name']: sorted(m['likes']) for m in members} == {'your sister': ['adventure', 'history'], 'me': ['food', 'history']}


@pytest.mark.parametrize('sentence', ['I love the beach and museums in May', 'We love history and food, 2 of us in Lisbon',
                                      'une semaine en août avec Paul, on adore la plage', 'Beach for me in July'])
def test_one_profile_is_not_a_group(bot, sentence):
    assert bot.nlu.parse(sentence, 'en').members == []


def test_strategies():
    scores = np.array([[0.9, 0.1], [0.5, 0.5]])      # destination 0: great for one, bad for the other
    assert group.aggregate(scores, 'average').tolist() == [0.5, 0.5]
    assert group.aggregate(scores, 'least misery').tolist() == [0.1, 0.5]
    assert group.aggregate(scores, 'average without misery')[0] < 0.5


def test_the_bot_explains_each_member(bot):
    b = bot.new_conversation()
    answer = b.answer('A week in June, I love the beach, Lea prefers museums and Sam wants to party')
    assert answer.startswith(text.T['group_ok']['en'][0].split('(')[0])
    assert b.trip.adults == 3 and b.trip.strategy == 'least misery'
    first = answer.split('\n')[1]
    assert 'for you' in first and 'for Lea' in first and 'for Sam' in first


def test_one_beach_lover_does_not_decide_the_weather(bot):
    b = bot.new_conversation()
    b.answer('A week in April, I love the beach, Lea prefers museums and Sam wants to party')
    assert not b.trip.wants('beach')         # 1 of 3
    b = bot.new_conversation()
    b.answer('A week in April, I love the beach, my sister loves the beach too and Sam wants museums')
    assert b.trip.wants('beach')             # 2 of 3


def test_later_wishes_go_to_the_right_person(bot):
    b = bot.new_conversation()
    b.answer("une semaine en juin : moi j'adore la plage, Léa préfère les musées et Sam veut faire la fête")
    b.answer('Léa aime aussi la nature')
    b.answer('on adore aussi la gastronomie')
    likes = {m['name']: m['likes'] for m in b.trip.members}
    assert likes == {'me': ['beach', 'food'], 'Léa': ['art', 'nature', 'food'], 'Sam': ['nightlife', 'food']}


def test_least_misery_serves_every_member_better(bot):
    # experiments/group_strategies.py on fewer groups: least misery against the old merged profile
    from escale import evaluation
    table, _ = evaluation.evaluate_groups(bot.rec, evaluation.random_groups(120, 0))
    assert table.at['least misery', 'everyone served'] > table.at['one merged profile', 'everyone served']
    assert table.at['least misery', 'least happy member'] > table.at['one merged profile', 'least happy member']
