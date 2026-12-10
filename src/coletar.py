"""Collect company financial data from SEC EDGAR.

This is the only module that touches the network.
"""
import os

PLACEHOLDER = "your-email@example.com"


class EdgarError(Exception):
    """Something went wrong while getting data from SEC EDGAR."""


def read_user_agent() -> str:
    """Return the User-Agent the SEC asks for (a name and an email)."""
    agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if not agent:
        raise EdgarError("SEC_USER_AGENT is missing. Copy .env.example to .env "
                         "and put your name and email in it.")
    if PLACEHOLDER in agent:
        raise EdgarError("SEC_USER_AGENT in .env is still the placeholder. "
                         "Replace it with your name and email.")
    return agent
