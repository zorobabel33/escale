from escale import text


def test_terminal_names_the_other_ideas(bot):
    # in the terminal there is no board on the right: "click on the one you like" made no sense
    b = bot.new_conversation()
    b.screen = False
    answer = b.answer('A week of sun in February for two, 1500 euros')
    assert text.T['more_on_board']['en'][0] not in answer
    others = [b.short_city(r['id']) for r in b.ideas[2:5]]
    assert 'Other ideas: ' in answer and all(name in answer for name in others)


def test_website_still_points_to_the_board(bot):
    b = bot.new_conversation()
    assert text.T['more_on_board']['en'][0] in b.answer('A week of sun in February for two, 1500 euros')
