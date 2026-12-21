import os
import sys

import pytest
import requests

# the tests import the package from the root of the project
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


def no_network(*args, **kwargs):
    raise requests.ConnectionError('no network in the tests')


@pytest.fixture(scope='session', autouse=True)
def block_network():
    # the results must not depend on the live forecast or on Wikipedia
    patch = pytest.MonkeyPatch()
    patch.setattr(requests, 'get', no_network)
    patch.setattr(requests.Session, 'request', no_network)
    yield
    patch.undo()


@pytest.fixture(scope='session')
def bot(block_network):
    from escale.dialogue import TravelBot
    return TravelBot(internet=False)
