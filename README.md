# SEC EDGAR to Excel

Turn annual SEC filings into a clean, comparable Excel workbook with one command.

| | |
|---|---|
| **Problem** | Collecting company financials from SEC filings by hand is slow and error-prone. |
| **Solution** | A Python script that downloads the data from SEC EDGAR, cleans it and writes it to one spreadsheet. |
| **Result** | Up to five fiscal years per company, plus a side-by-side summary, ready to open in Excel. |

## Contents
- [Sample output](#sample-output)
- [Features](#features)
- [Getting started](#getting-started)
- [Usage](#usage)
- [Methodology](#methodology)
- [Scope and limitations](#scope-and-limitations)
- [Testing](#testing)
- [Project structure](#project-structure)

## Sample output
The `Summary` sheet shows the latest fiscal year of each company:

| Ticker | Fiscal year | Revenue (USD millions) | Net income (USD millions) | Total assets (USD millions) | Total liabilities (USD millions) | Liabilities source | Net margin |
|---|---|---:|---:|---:|---:|---|---:|
| AAPL | 2026 | 478,834 | 132,175 | 404,548 | 292,455 | reported | 27.6% |
| MSFT | 2026 | 331,839 | 133,749 | 758,376 | 315,989 | reported | 40.3% |
| KO | 2025 | 47,941 | 13,107 | 104,816 | 70,541 | derived | 27.3% |

The full workbook is available at [`saida/exemplo.xlsx`](saida/exemplo.xlsx).

## Features
- **One command, many companies:** pass the stock tickers you want to compare.
- **Organized workbook:** a summary sheet and one sheet per company, with bold
  frozen headers and formatted numbers.
- **Traceable figures:** for the latest revenue and net income, the program prints
  the form, filing date, accession number and a link to the filing on sec.gov.
- **Transparent calculations:** the "Liabilities source" column shows whether total
  liabilities were reported by the company or calculated.
- **Considerate of the SEC:** requests identify you and are spaced to stay within
  the SEC's rate limit.

## Getting started

### Requirements
- Python 3.10 or newer
- An internet connection
- Your name and email, which the SEC requires from automated clients

### Installation
```bash
git clone https://github.com/rayterion/edgar-to-excel.git
cd edgar-to-excel
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configuration
Tell the SEC who you are, in one of two ways:

- **Recommended:** copy `.env.example` to `.env` and fill in your name and email.
  Git ignores this file.
- **Alternative:** pass `--user-agent "Your Name you@domain.com"`. `.env` is then
  ignored. Note that the value stays in your shell history.

## Usage
```bash
.venv/bin/python src/main.py AAPL MSFT KO
```

The spreadsheet is written to `saida/exemplo.xlsx`, replacing the previous one.

## Methodology

| Topic | Rule |
|---|---|
| **Source** | The SEC's `companyfacts` data, using annual filings (10-K and 10-K/A) only. |
| **Fiscal year** | Named the way the company names it, judged by what most of its 10-Ks say. For example, Home Depot's year ended February 2025 is 2024. |
| **Restated figures** | When a period appears in several filings, the latest filing wins. |
| **Revenue** | When a filing has both total revenue and a narrower figure (Walmart's does), the total is used. |
| **Total liabilities** | Some companies do not report it. It is then calculated as liabilities and equity, minus equity, minus temporary equity, and marked `derived`. |
| **Net margin** | Net income divided by revenue. |
| **Units** | USD millions. |

The alternatives considered for the main design decisions, and their trade-offs,
are documented in [`docs/paths_and_tradeoffs.ipynb`](docs/paths_and_tradeoffs.ipynb).

## Scope and limitations
- Covers companies that file 10-Ks and report in US GAAP and US dollars.
- Provides annual figures only, not quarterly ones.
- Reports company-wide totals, without breakdowns by business segment.
- A figure that cannot be found in the filings is left blank.
- Check important figures against the original filing before relying on them.

## Testing
Install the development dependencies first:

```bash
pip install -r requirements-dev.txt
```

| Command | What runs | Network |
|---|---|---|
| `.venv/bin/python -m pytest` | Everything that works offline | No |
| `./scripts/test-unit.sh` | Unit tests, one module at a time | No |
| `./scripts/test-integration.sh` | Integration and end-to-end tests, on recorded and live SEC data | Yes |

The live tests read the User-Agent the same way the program does, so
`./scripts/test-integration.sh --user-agent "..."` works too.

`tests/recorded/` holds real SEC responses, cut down to what the program reads.
Refresh them with `.venv/bin/python scripts/record_responses.py`.

## Project structure
```text
edgar-to-excel/
├── src/
│   ├── main.py        # Command line entry point
│   ├── coletar.py     # Collects data from SEC EDGAR (the only network access)
│   ├── limpar.py      # Cleans the data and prepares the tables
│   └── exportar.py    # Writes the Excel workbook
├── tests/             # Unit and integration tests
├── scripts/           # Test runners and response recorder
├── docs/              # Design decisions and trade-offs
└── saida/             # Generated spreadsheet
```
