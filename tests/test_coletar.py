import httpx
import pytest

import coletar
from conftest import fake_client


def test_user_agent_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Jane Doe jane@company.com")
    assert coletar.read_user_agent() == "Jane Doe jane@company.com"


def test_missing_user_agent_stops_with_clear_message(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(coletar.EdgarError, match="SEC_USER_AGENT"):
        coletar.read_user_agent()


def test_blank_user_agent_is_treated_as_missing(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "   ")
    with pytest.raises(coletar.EdgarError, match="SEC_USER_AGENT"):
        coletar.read_user_agent()


def test_placeholder_user_agent_is_rejected(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "edgar-to-excel your-email@example.com")
    with pytest.raises(coletar.EdgarError, match="placeholder"):
        coletar.read_user_agent()


TICKERS = "https://www.sec.gov/files/company_tickers.json"
XMPL_FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK0000001234.json"


def test_ticker_table_maps_tickers_to_cik_numbers():
    client = fake_client({TICKERS: (200, "company_tickers.json")})
    table = coletar.fetch_cik_table(client)
    assert table["AAPL"] == 320193
    assert table["XMPL"] == 1234


def test_facts_url_pads_the_cik_to_ten_digits():
    seen = []
    client = fake_client({XMPL_FACTS: (200, "company_tickers.json")}, seen)
    coletar.fetch_facts(client, "XMPL", {"XMPL": 1234})
    assert str(seen[0].url) == XMPL_FACTS


def test_ticker_lookup_ignores_case():
    client = fake_client({XMPL_FACTS: (200, "company_tickers.json")})
    assert coletar.fetch_facts(client, "xmpl", {"XMPL": 1234}) is not None


def test_unknown_ticker_raises_clear_error():
    client = fake_client({})
    with pytest.raises(coletar.EdgarError, match="Unknown ticker: NOPE"):
        coletar.fetch_facts(client, "NOPE", {"AAPL": 320193})


def test_unknown_ticker_does_not_make_a_request():
    seen = []
    with pytest.raises(coletar.EdgarError):
        coletar.fetch_facts(fake_client({}, seen), "NOPE", {})
    assert seen == []


def test_http_error_becomes_edgar_error_with_status():
    client = fake_client({TICKERS: (503, None)})
    with pytest.raises(coletar.EdgarError, match="503"):
        coletar.fetch_cik_table(client)


def test_forbidden_response_hints_at_the_user_agent():
    client = fake_client({TICKERS: (403, None)})
    with pytest.raises(coletar.EdgarError, match="User-Agent"):
        coletar.fetch_cik_table(client)


def test_network_failure_becomes_edgar_error():
    def fail(request):
        raise httpx.ConnectError("no route to host")
    client = httpx.Client(transport=httpx.MockTransport(fail))
    with pytest.raises(coletar.EdgarError, match="no route to host"):
        coletar.fetch_cik_table(client)


def test_client_sends_the_user_agent_header():
    with coletar.make_client("Jane Doe jane@company.com") as client:
        assert client.headers["User-Agent"] == "Jane Doe jane@company.com"


def test_requests_pause_between_calls(monkeypatch):
    pauses = []
    monkeypatch.setattr(coletar.time, "sleep", pauses.append)
    monkeypatch.setattr(coletar, "PAUSE_SECONDS", 0.2)
    client = fake_client({TICKERS: (200, "company_tickers.json")})
    coletar.fetch_cik_table(client)
    coletar.fetch_cik_table(client)
    assert pauses == [0.2, 0.2]
