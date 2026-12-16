import openpyxl
import pytest

import coletar
import main
from helpers import fake_client

TICKERS = "https://www.sec.gov/files/company_tickers.json"
ROUTES = {
    TICKERS: (200, "company_tickers.json"),
    "https://data.sec.gov/api/xbrl/companyfacts/CIK0000001234.json": (200, "full_company.json"),
    "https://data.sec.gov/api/xbrl/companyfacts/CIK0000005678.json": (200, "no_liabilities.json"),
}


@pytest.fixture
def setup(monkeypatch, tmp_path):
    """Point main at a temporary .env and output file, and at a fake SEC."""
    monkeypatch.setattr(main, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(main, "OUTPUT", tmp_path / "saida" / "exemplo.xlsx")
    monkeypatch.setenv("SEC_USER_AGENT", "Test Agent test@example.org")
    requests = []
    monkeypatch.setattr(coletar, "make_client", lambda agent: fake_client(ROUTES, requests))
    return tmp_path, requests


def without_user_agent(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "")  # remember the original value
    monkeypatch.delenv("SEC_USER_AGENT")


def test_end_to_end_from_fixtures_to_spreadsheet(setup):
    tmp_path, _ = setup
    assert main.main(["XMPL", "nolb"]) == 0

    book = openpyxl.load_workbook(tmp_path / "saida" / "exemplo.xlsx")
    assert book.sheetnames == ["Summary", "XMPL", "NOLB"]

    xmpl = book["XMPL"]
    assert [c.value for c in xmpl["A"][1:]] == [2020, 2021, 2022, 2023, 2024]
    assert [c.value for c in xmpl[6]] == [2024, 1500, 300, 6000, 3500, "reported", 0.2]

    summary = book["Summary"]
    assert [c.value for c in summary[2]][:3] == ["XMPL", 2024, 1500]
    assert summary["F3"].value is None  # NOLB: nothing reported or to derive from


def test_run_prints_where_the_latest_numbers_came_from(setup, capsys):
    main.main(["XMPL"])
    out = capsys.readouterr().out
    assert "Revenue 2024: 1,500,000,000 USD" in out
    assert "Net income 2024: 300,000,000 USD" in out
    assert "10-K filed 2025-02-20, accession 0000001234-25-000001" in out
    assert "https://www.sec.gov/Archives/edgar/data/1234/000000123425000001/" in out


def test_tickers_table_is_downloaded_once(setup):
    _, requests = setup
    main.main(["XMPL", "NOLB"])
    assert [str(r.url) for r in requests].count(TICKERS) == 1


def test_no_tickers_prints_usage(setup, capsys):
    assert main.main([]) == 2
    assert "Usage" in capsys.readouterr().err


def test_missing_user_agent_stops_before_any_request(setup, monkeypatch, capsys):
    _, requests = setup
    without_user_agent(monkeypatch)
    assert main.main(["XMPL"]) == 1
    assert "SEC_USER_AGENT is missing" in capsys.readouterr().err
    assert requests == []


def test_placeholder_in_env_file_stops_with_clear_message(setup, monkeypatch, capsys):
    tmp_path, requests = setup
    without_user_agent(monkeypatch)
    (tmp_path / ".env").write_text('SEC_USER_AGENT="edgar-to-excel your-email@example.com"\n')
    assert main.main(["XMPL"]) == 1
    assert "placeholder" in capsys.readouterr().err
    assert requests == []


def test_unknown_ticker_exits_with_error_and_no_file(setup, capsys):
    tmp_path, _ = setup
    assert main.main(["XMPL", "NOPE"]) == 1
    assert "Unknown ticker: NOPE" in capsys.readouterr().err
    assert not (tmp_path / "saida" / "exemplo.xlsx").exists()


def test_http_error_exits_with_error(setup, monkeypatch, capsys):
    broken = {TICKERS: (500, None)}
    monkeypatch.setattr(coletar, "make_client", lambda agent: fake_client(broken))
    assert main.main(["XMPL"]) == 1
    assert "SEC answered 500" in capsys.readouterr().err


FLAG_AGENT = "Flag Person flag@company.com"


@pytest.fixture
def agents(setup, monkeypatch):
    """The User-Agent each client was built with."""
    built = []

    def make_client(agent):
        built.append(agent)
        return fake_client(ROUTES)

    monkeypatch.setattr(coletar, "make_client", make_client)
    return built


@pytest.mark.parametrize("args", [
    ["--user-agent", FLAG_AGENT, "XMPL", "NOLB"],
    ["XMPL", "NOLB", "--user-agent", FLAG_AGENT],
    ["XMPL", f"--user-agent={FLAG_AGENT}", "NOLB"],
])
def test_flag_is_used_wherever_it_appears(setup, agents, args):
    tmp_path, _ = setup  # the environment holds a different agent
    assert main.main(args) == 0
    assert agents == [FLAG_AGENT]
    book = openpyxl.load_workbook(tmp_path / "saida" / "exemplo.xlsx")
    assert book.sheetnames == ["Summary", "XMPL", "NOLB"]


def test_without_the_flag_the_environment_agent_is_used(agents):
    assert main.main(["XMPL"]) == 0
    assert agents == ["Test Agent test@example.org"]


def test_bad_flag_stops_before_any_request(agents, capsys):
    assert main.main(["XMPL", "--user-agent", ""]) == 1
    assert "--user-agent is empty" in capsys.readouterr().err
    assert agents == []


def test_flag_without_a_value_is_a_usage_error(setup, capsys):
    with pytest.raises(SystemExit) as stopped:
        main.main(["XMPL", "--user-agent"])
    assert stopped.value.code == 2
    assert "--user-agent" in capsys.readouterr().err


def test_flag_alone_without_tickers_prints_usage(agents, capsys):
    assert main.main(["--user-agent", FLAG_AGENT]) == 2
    assert "Usage" in capsys.readouterr().err
    assert agents == []
