"""Download annual financials from SEC EDGAR into an Excel file.

Usage: .venv/bin/python src/main.py AAPL MSFT KO [--user-agent "Name name@domain.com"]

The SEC asks for your name and email. Put them in .env (see .env.example) or
pass --user-agent. When the flag is given, .env is ignored.
"""
import argparse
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


def resolve_user_agent(flag: str | None) -> str:
    """The --user-agent value if it was given; otherwise SEC_USER_AGENT."""
    if flag is not None:
        return coletar.check_user_agent(flag, "--user-agent")
    load_dotenv(ENV_FILE)
    return coletar.read_user_agent()


def parse_args(args: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="main.py", allow_abbrev=False,
                                     description="SEC annual financials to Excel.")
    parser.add_argument("tickers", nargs="*", help="e.g. AAPL MSFT KO")
    parser.add_argument("--user-agent", help="your name and email; .env is then ignored")
    return parser.parse_intermixed_args(args)


def main(args: list[str]) -> int:
    options = parse_args(args)
    tickers = list(dict.fromkeys(ticker.upper() for ticker in options.tickers))  # no repeats
    if not tickers:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        user_agent = resolve_user_agent(options.user_agent)
        with coletar.make_client(user_agent) as client:
            run(tickers, client, OUTPUT)
    except coletar.EdgarError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Saved {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
