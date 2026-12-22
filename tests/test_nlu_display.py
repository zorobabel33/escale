from escale import evaluation


def test_refused_country_and_max_flight_are_reported(bot):
    # the NLU found them, but found_slots (notebook) and the "what I understood" panel did not show them
    p = bot.nlu.parse("I don't want to go to Spain, max 5h of flight", 'en', today=evaluation.TODAY)
    slots = evaluation.found_slots(p)
    assert slots['refused'] == ['ES'] and slots['max_hours'] == 5.0


def test_the_published_nlu_scores_do_not_move(bot):
    # the test file has no "refused" or "max_hours" key, so the new keys change nothing in the scores
    rows = evaluation.evaluate_nlu(bot.nlu)
    assert round((rows['full_nlu'] == rows['intent']).mean(), 3) == 0.937
    with_details = rows[rows['slots'] > 0]
    assert round((with_details['wrong_slots'].map(len) == 0).mean(), 3) == 0.946
