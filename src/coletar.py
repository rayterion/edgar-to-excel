"""Collect company financial data from SEC EDGAR.

This is the only module that touches the network.
"""
import os
import time

import httpx

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
PLACEHOLDER = "your-email@example.com"
PAUSE_SECONDS = 0.2  # at most 5 requests per second; the SEC allows 10


class EdgarError(Exception):
    """Something went wrong while getting data from SEC EDGAR."""


def read_user_agent() -> str:
    """Return the User-Agent from SEC_USER_AGENT (a name and an email)."""
    agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if not agent:
        raise EdgarError("SEC_USER_AGENT is missing. Copy .env.example to .env "
                         "and put your name and email in it, or pass --user-agent.")
    return check_user_agent(agent, "SEC_USER_AGENT in .env")


def check_user_agent(agent: str, source: str) -> str:
    """Return the User-Agent, or explain what is wrong with the one from `source`."""
    agent = agent.strip()
    if not agent:
        raise EdgarError(f"{source} is empty. Give your name and email.")
    if PLACEHOLDER in agent:
        raise EdgarError(f"{source} is still the placeholder. "
                         "Replace it with your name and email.")
    return agent


def make_client(user_agent: str) -> httpx.Client:
    """An HTTP client that identifies us to the SEC on every request."""
    return httpx.Client(headers={"User-Agent": user_agent}, timeout=30)


def get_json(client: httpx.Client, url: str) -> dict:
    """Download one URL as JSON, pausing first to stay polite with the SEC."""
    time.sleep(PAUSE_SECONDS)
    try:
        response = client.get(url)
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        hint = ". The SEC refuses unknown clients: check the User-Agent (.env or --user-agent)" if status == 403 else ""
        raise EdgarError(f"SEC answered {status} for {url}{hint}") from error
    except httpx.HTTPError as error:
        raise EdgarError(f"Could not reach {url}: {error}") from error
    return response.json()


def fetch_cik_table(client: httpx.Client) -> dict[str, int]:
    """Map every ticker (e.g. 'AAPL') to its SEC company number (CIK)."""
    rows = get_json(client, TICKERS_URL).values()
    return {row["ticker"].upper(): int(row["cik_str"]) for row in rows}


def fetch_facts(client: httpx.Client, ticker: str, cik_table: dict[str, int]) -> dict:
    """Download every reported financial fact for one company."""
    cik = cik_table.get(ticker.upper())
    if cik is None:
        raise EdgarError(f"Unknown ticker: {ticker}")
    return get_json(client, FACTS_URL.format(cik=cik))
