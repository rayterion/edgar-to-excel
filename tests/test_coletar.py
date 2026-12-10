import pytest

import coletar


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
