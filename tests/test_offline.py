import pytest

from escale import text


@pytest.mark.parametrize('messages, lang', [
    (['Hola, quiero ir a la playa en agosto con los niños', 'el primero', 'háblame de la ciudad'], 'es'),
    (['une semaine à Lisbonne en mai à deux', "raconte-moi l'histoire de la ville"], 'fr'),
])
def test_offline_story_says_the_guide_is_in_english(bot, messages, lang):
    # bot of the tests: internet=False. Before, the answer switched to English without a word
    b = bot.new_conversation()
    for m in messages:
        answer = b.answer(m)
    assert answer.startswith(text.T['guide_in_english'][lang][0])


def test_offline_story_in_english_has_no_note(bot):
    b = bot.new_conversation()
    b.answer('a week in Lisbon in May for two')
    assert b.answer('tell me about the city').startswith('Lisbon')
