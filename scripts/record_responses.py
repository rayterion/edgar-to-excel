"""Save real SEC responses, cut down to what the program reads, for offline tests.

Needs the network and a User-Agent (.env or --user-agent). Run it only to
refresh tests/recorded/:

    .venv/bin/python scripts/record_responses.py
"""
import argparse
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "src"))

import coletar  # noqa: E402
import limpar  # noqa: E402
import main  # noqa: E402

RECORDED = PROJECT / "tests" / "recorded"
TICKERS = ["AAPL", "MSFT", "KO", "WMT", "HD", "JNJ", "KR", "CRM"]
OLDEST_END = "2018-01-01"  # older values never reach the five-year table


def tags_read() -> list[str]:
    """Every tag limpar looks at, so the recordings follow the code."""
    metric_tags = [tag for tags, _ in limpar.METRICS.values() for tag in tags]
    return metric_tags + [limpar.BOTH_SIDES_TAG, *limpar.EQUITY_TAGS,
                          limpar.TEMPORARY_EQUITY_TAG, *limpar.TEMPORARY_EQUITY_PART_TAGS]


def trim(facts: dict) -> dict:
    """Keep only the tags and years the program uses; values are untouched."""
    us_gaap = facts["facts"]["us-gaap"]
    kept = {}
    for tag in tags_read():
        entries = us_gaap.get(tag, {}).get("units", {}).get("USD", [])
        entries = [entry for entry in entries if entry["end"] >= OLDEST_END]
        if entries:
            kept[tag] = {"units": {"USD": entries}}
    return {"cik": facts["cik"], "entityName": facts["entityName"], "facts": {"us-gaap": kept}}


def save(name: str, data: dict) -> None:
    path = RECORDED / name
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(f"Saved {path.relative_to(PROJECT)} ({path.stat().st_size // 1024} KB)")


def record(user_agent: str) -> None:
    RECORDED.mkdir(parents=True, exist_ok=True)
    with coletar.make_client(user_agent) as client:
        cik_table = coletar.fetch_cik_table(client)
        save("company_tickers.json", {
            str(row): {"cik_str": cik_table[ticker], "ticker": ticker}
            for row, ticker in enumerate(TICKERS)})
        for ticker in TICKERS:
            save(f"{ticker}.json", trim(coletar.fetch_facts(client, ticker, cik_table)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--user-agent", help="your name and email; .env is then ignored")
    try:
        record(main.resolve_user_agent(parser.parse_args().user_agent))
    except coletar.EdgarError as error:
        sys.exit(f"Error: {error}")
