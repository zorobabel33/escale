import pytest

from escale import text

# the two conversations of the notebook where "cheaper" went wrong before the fix
CONVERSATIONS = [
    (['Hola, quiero ir a la playa en agosto con los niños', '1000 euros por persona'], 'más barato', 'es'),
    (['Salut', 'on part à 4 avec 2 enfants pendant les vacances de noël, on veut de la neige'], 'moins cher', 'fr'),
    (['A week of sun in February for two, 1500 euros', 'we love history and coffee shops'], 'too expensive', 'en'),
]


def shown(b):
    """The two ideas written in the chat, and the cheapest total among them."""
    ids = [r['id'] for r in b.ideas[:2]]
    return ids, min(b.rec.costs(x, b.trip)['total'] for x in ids)


@pytest.mark.parametrize('messages, critique, lang', CONVERSATIONS)
def test_cheaper_never_shows_a_more_expensive_trip(bot, messages, critique, lang):
    b = bot.new_conversation()
    for m in messages:
        b.answer(m)
    ids_before, cheapest_before = shown(b)
    answer = b.answer(critique)
    ids_after, cheapest_after = shown(b)

    relaxed = text.T['no_result'][lang][0]
    nothing_cheaper = text.T['no_cheaper'][lang][0]
    assert relaxed not in answer, 'the bot must not remove all the limits after "cheaper"'
    if nothing_cheaper in answer:
        # nothing cheaper exists: the bot says it and keeps the same ideas
        assert ids_after == ids_before
    else:
        assert cheapest_after < cheapest_before


def test_cheaper_ideas_exist_when_there_are_some(bot):
    # "museums and art in October": Madrid and Naples are cheaper than Barcelona and as good for art
    b = bot.new_conversation()
    b.answer('museums and art in October for two')
    _, cheapest_before = shown(b)
    answer = b.answer('too expensive')
    assert text.T['no_cheaper']['en'][0] not in answer
    ids_after, _ = shown(b)
    assert all(b.rec.costs(x, b.trip)['total'] < cheapest_before for x in ids_after)
    assert all(max(b.d.at[x, t] for t in b.trip.likes) >= 4 for x in ids_after)


@pytest.mark.parametrize('messages, critique, lang', CONVERSATIONS)
def test_cheaper_ideas_still_fit_the_wishes(bot, messages, critique, lang):
    # before: "sun in February" then "too expensive" could give a city at 8 degrees or a place good for no taste
    b = bot.new_conversation()
    for m in messages:
        b.answer(m)
    answer = b.answer(critique)
    if text.T['no_cheaper'][lang][0] not in answer:      # new ideas (when nothing is cheaper, the old ones stay)
        for row in b.ideas[:2]:
            assert b.still_fits(row)


def test_a_later_critique_does_not_say_nothing_cheaper(bot):
    # before: "less touristy" after "too expensive" repeated "nothing cheaper" and showed a dearer trip
    b = bot.new_conversation()
    b.answer('history and food in May, we are 2')
    b.answer('too expensive')
    answer = b.answer('less touristy')
    assert text.T['no_cheaper']['en'][0] not in answer
    assert all(max(b.d.at[r['id'], t] for t in b.trip.likes) >= 4 for r in b.ideas[:2])
