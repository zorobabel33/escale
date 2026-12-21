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
