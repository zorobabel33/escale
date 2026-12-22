from escale import evaluation


def test_refused_country_and_max_flight_are_reported(bot):
    # the NLU found them, but found_slots (notebook) and the "what I understood" panel did not show them
    p = bot.nlu.parse("I don't want to go to Spain, max 5h of flight", 'en', today=evaluation.TODAY)
    slots = evaluation.found_slots(p)
    assert slots['refused'] == ['ES'] and slots['max_hours'] == 5.0


def test_the_nlu_scores(bot):
    # the test file has no "refused" or "max_hours" key, so these new keys change nothing in the scores
    rows = evaluation.evaluate_nlu(bot.nlu)
    assert round((rows['full_nlu'] == rows['intent']).mean(), 3) == 0.937
    with_details = rows[rows['slots'] > 0]
    # 0.946 in the report; 0.964 since the "new year" fix (dates.py). That mistake was seen in the test
    # sentences, so the new number is a bit optimistic: the report has to say it
    assert round((with_details['wrong_slots'].map(len) == 0).mean(), 3) == 0.964
