import pytest

import coletar
from real_data import COMPANIES, recorded


@pytest.fixture(scope="session")
def live_facts(user_agent):
    """Today's data from sec.gov, downloaded once per test run."""
    with coletar.make_client(user_agent) as client:
        cik_table = coletar.fetch_cik_table(client)
        return {ticker: coletar.fetch_facts(client, ticker, cik_table) for ticker in COMPANIES}


@pytest.fixture(params=["recorded", pytest.param("live", marks=pytest.mark.network)])
def facts_of(request):
    """facts_of("AAPL"). Every test using this runs on recorded and on live data."""
    if request.param == "recorded":
        return recorded
    return request.getfixturevalue("live_facts").__getitem__
