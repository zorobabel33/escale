"""Which strategy for a group whose members do not want the same thing? 300 simulated groups (2 to 4
members, 1 or 2 tastes each), top 3 ideas, against the old behaviour (all the tastes in one profile).
Run from the root:  venv\Scripts\python experiments\group_strategies.py"""
import os
import sys

import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def no_network(*args, **kwargs):
    raise requests.ConnectionError('no network: the result must not depend on the live forecast')


requests.get = no_network
requests.Session.request = no_network
from escale import evaluation  # noqa: E402
from escale.dialogue import TravelBot  # noqa: E402

pd.set_option('display.width', 200)
rec = TravelBot(internet=False).rec
for seed in (0, 1):
    table, _ = evaluation.evaluate_groups(rec, evaluation.random_groups(300, seed))
    print(f'seed {seed}\n{table.round(3).to_string()}\n')
