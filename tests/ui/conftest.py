import pytest

from tests.support.app import open_harness


@pytest.fixture
def harness(home):
    made = open_harness()
    yield made
    made.close()
