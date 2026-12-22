import pytest

from escale import text


def start(key, lang):
    """The fixed beginning of a sentence of the bot, before the first {value}."""
    return text.T[key][lang][0].split('{')[0]


def talk(bot, *messages):
    b = bot.new_conversation()
    for m in messages:
        answer = b.answer(m)
    return b, answer


@pytest.mark.parametrize('message, lang', [
    ('a week at the beach in February for two, 1500 euros', 'en'),
    ('une semaine de plage en février à deux, 1500 euros', 'fr'),
    ('una semana de playa en febrero para dos, 1500 euros', 'es'),
])
def test_beach_in_february_gets_a_warning(bot, message, lang):
    # the first idea is about 21 degrees: the bot must say it is too cool, and when it would be better
    b, answer = talk(bot, message)
    assert start('weak_beach', lang) in answer
    assert start('better_month', lang) in answer or start('better_idea', lang) in answer


@pytest.mark.parametrize('messages', [
    ['a week at the beach in July for two, 2000 euros'],
    ['on part à 4 avec 2 enfants pendant les vacances de noël, on veut de la neige'],
    ['A week of sun in February for two, 1500 euros', 'we love history and coffee shops'],
])
def test_no_warning_when_the_season_is_right(bot, messages):
    b, answer = talk(bot, *messages)
    first = b.ideas[0]
    assert b.rec.good_season(first['id'], int(first['month']), b.trip)
    assert b.season_warning() == ''


def test_warm_warning_never_contradicts_the_degrees_shown(bot):
    # 21.6 degrees is shown as 22: "not very warm: 22°" would sound wrong, so the warning needs a real gap
    b, answer = talk(bot, 'something warm in January, we are two')
    w = b.rec.weather(b.ideas[0]['id'], int(b.ideas[0]['month']))
    if start('weak_warm', 'en') in answer:
        assert round(w['tmax']) < 22


def test_evaluation_rule_is_unchanged(bot):
    # good_weather of the evaluation now calls Recommender.good_season: the published numbers must not move
    from escale import evaluation
    table = evaluation.evaluate_recommender(bot.rec, evaluation.random_users(400, 0))[0]
    assert round(table.at['our model', 'all'], 3) == 0.648
    assert round(table.at['most popular', 'all'], 3) == 0.312
    assert round(table.at['random', 'all'], 3) == 0.190
