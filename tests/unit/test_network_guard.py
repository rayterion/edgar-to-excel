import httpx
import pytest


def test_offline_tests_cannot_reach_the_network():
    with pytest.raises(RuntimeError, match="offline"):
        httpx.get("https://www.sec.gov/files/company_tickers.json")
