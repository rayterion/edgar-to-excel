"""Download annual financials from SEC EDGAR into an Excel file.

Usage: .venv/bin/python src/main.py AAPL MSFT KO
"""
import sys
from pathlib import Path

from dotenv import load_dotenv

import coletar
import exportar
import limpar

PROJECT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT / ".env"
OUTPUT = PROJECT / "saida" / "exemplo.xlsx"


def describe_source(facts: dict, metric: str) -> str:
    """One line to check a number by hand on sec.gov."""
    source = limpar.latest_source(facts, metric)
    if source is None:
        return f"  {metric}: not reported"
    folder = source["accn"].replace("-", "")
    return (f"  {metric} {source['year']}: {source['value']:,} USD "
            f"({source['form']} filed {source['filed']}, accession {source['accn']})\n"
            f"    https://www.sec.gov/Archives/edgar/data/{facts['cik']}/{folder}/")


def run(tickers: list[str], client, output: Path) -> None:
    """Collect, clean and export every ticker into one workbook."""
    cik_table = coletar.fetch_cik_table(client)
    tables = {}
    for ticker in tickers:
        facts = coletar.fetch_facts(client, ticker, cik_table)
        tables[ticker] = limpar.annual_table(facts)
        print(f"{ticker} - {facts.get('entityName', '')}")
        print(describe_source(facts, "Revenue"))
        print(describe_source(facts, "Net income"))
    exportar.write_workbook(tables, limpar.summary_table(tables), output)


def main(args: list[str]) -> int:
    tickers = list(dict.fromkeys(ticker.upper() for ticker in args))  # no repeats
    if not tickers:
        print(__doc__, file=sys.stderr)
        return 2
    load_dotenv(ENV_FILE)
    try:
        user_agent = coletar.read_user_agent()
        with coletar.make_client(user_agent) as client:
            run(tickers, client, OUTPUT)
    except coletar.EdgarError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Saved {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
