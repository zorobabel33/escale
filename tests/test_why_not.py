import pytest

from escale import text


def talk(bot, *messages):
    b = bot.new_conversation()
    for m in messages:
        answer = b.answer(m)
    return b, answer


@pytest.mark.parametrize('sentence, lang, place', [('why not Rome?', 'en', 'rome'), ('pourquoi pas Lisbonne ?', 'fr', 'lisbon'),
                                                    ('¿por qué no Roma?', 'es', 'rome')])
def test_why_not_is_a_question_not_a_refusal(bot, sentence, lang, place):
    # before: "why not Rome?" put Rome in the refused places ("Okay, I forget Rome")
    p = bot.nlu.parse(sentence, lang)
    assert p.why_not and p.destinations == [place] and p.refused == []


def test_a_real_refusal_stays_a_refusal(bot):
    p = bot.nlu.parse('not Rome, I went last year', 'en')
    assert not p.why_not and p.refused == ['rome']


def test_lower_in_the_ranking_gives_the_two_biggest_gaps(bot):
    b, answer = talk(bot, 'a week of sun in February for two, 1500 euros', 'why not Rome?')
    assert answer.startswith('Rome is number') and 'against' in answer
    assert b.trip.refused == [] and b.trip.zones == []          # the question changes nothing in the trip
    assert b.answer('yes').startswith('**Rome**')               # "yes" shows it


def test_removed_by_a_rule_says_which_rule(bot):
    _, answer = talk(bot, 'un week-end de 3 jours en mai à deux, on aime la culture', 'pourquoi pas New York ?')
    assert answer.startswith("J'ai écarté New York") and text.T['b_short_stay']['fr'][0].split('{')[1].split('}')[1] in answer
    _, answer = talk(bot, 'a week of sun in February for two, 1500 euros', 'cheaper', 'why not Marrakech?')
    assert 'cheaper' in answer and answer.startswith('I left Marrakech out')


def test_a_country_gives_its_best_destination(bot):
    b, answer = talk(bot, 'a week of sun in February for two, 1500 euros', 'and why not Thailand?')
    assert answer.split(' ')[0] in ('Bangkok', 'Chiang', 'Phuket', 'Thailand') and b.trip.zones == []


def test_already_shown(bot):
    _, answer = talk(bot, 'a week of sun in February for two, 1500 euros', 'why not Marrakech?')
    assert answer == text.T['wn_shown']['en'][0].format(city='Marrakech', k=1)
