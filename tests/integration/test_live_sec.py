"""End to end against the real sec.gov."""
import importlib.util

import openpyxl
import pandas as pd
import pytest

import limpar
import main
from real_data import COMPANIES

pytestmark = pytest.mark.network


def test_program_writes_a_workbook_from_live_data(request, user_agent, monkeypatch, tmp_path):
    output = tmp_path / "live.xlsx"
    monkeypatch.setattr(main, "OUTPUT", output)
    flag = request.config.getoption("--user-agent")
    extra = ["--user-agent", flag] if flag else []

    assert main.main(["AAPL", "MSFT", "KO", *extra]) == 0

    book = openpyxl.load_workbook(output)
    assert book.sheetnames == ["Summary", "AAPL", "MSFT", "KO"]
    for ticker in book.sheetnames[1:]:
        assert book[ticker].max_row == 6  # header and five years


@pytest.fixture(scope="module")
def recorder():
    """scripts/record_responses.py, loaded as a module."""
    script = main.PROJECT / "scripts" / "record_responses.py"
    spec = importlib.util.spec_from_file_location("record_responses", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("ticker", COMPANIES)
def test_trimming_for_the_recordings_does_not_change_the_results(recorder, live_facts, ticker):
    full = live_facts[ticker]
    pd.testing.assert_frame_equal(limpar.annual_table(recorder.trim(full)),
                                  limpar.annual_table(full))
