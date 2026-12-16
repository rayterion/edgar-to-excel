# SEC EDGAR to Excel

**Problem:** collecting company financials from SEC filings by hand is slow and error-prone.

**Solution:** a Python script that downloads and cleans the data into one spreadsheet.

**Result:** coming soon.

## How to run
1. `python3 -m venv .venv` and activate it
2. `pip install -r requirements.txt`
3. Tell the SEC who you are (name and email), in one of two ways:
   - copy `.env.example` to `.env` and fill it in, or
   - pass `--user-agent "Your Name you@domain.com"`. `.env` is then ignored.
     The value stays in your shell history.
4. `.venv/bin/python src/main.py AAPL MSFT KO`

The spreadsheet is written to `saida/exemplo.xlsx`.

## Tests
`pip install -r requirements-dev.txt`, then:

| Command | What runs | Network |
|---|---|---|
| `.venv/bin/python -m pytest` | Everything that works offline | No |
| `./scripts/test-unit.sh` | Unit tests, one module at a time | No |
| `./scripts/test-integration.sh` | Integration and end-to-end tests, on recorded and live SEC data | Yes |

The live tests read the User-Agent the same way the program does, so
`./scripts/test-integration.sh --user-agent "..."` works too.

`tests/recorded/` holds real SEC responses, cut down to what the program reads.
Refresh them with `.venv/bin/python scripts/record_responses.py`.

## Notes on the numbers
- **Total liabilities:** some companies do not report it. It is then calculated as
  liabilities and equity, minus equity, minus temporary equity, and the
  "Liabilities source" column says `derived`.
- **Fiscal year:** named the way the company names it, judged by what most of
  its 10-Ks say (Home Depot's year ended February 2025 is 2024).
- **Revenue:** the latest filing wins. When it has both total revenue and a
  narrower figure (Walmart does), the total is used.
