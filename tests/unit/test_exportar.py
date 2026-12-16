import math

import openpyxl
import pandas as pd
import pytest

import exportar


def company_table(liabilities=3_500_000_000.0):
    table = pd.DataFrame(
        {
            "Revenue": [1_400_000_000.0, 1_500_000_000.0],
            "Net income": [-70_000_000.0, 300_000_000.0],
            "Total assets": [5_800_000_000.0, 6_000_000_000.0],
            "Total liabilities": [3_400_000_000.0, liabilities],
            "Liabilities source": ["reported", None if math.isnan(liabilities) else "derived"],
            "Net margin": [-0.05, 0.2],
        },
        index=pd.Index([2023, 2024], name="Fiscal year"),
    )
    return table


def summary(tables):
    rows = [{"Ticker": t, "Fiscal year": 2024, **tb.iloc[-1].to_dict()} for t, tb in tables.items()]
    return pd.DataFrame(rows).set_index("Ticker")


@pytest.fixture
def workbook(tmp_path):
    tables = {"XMPL": company_table(), "NOLB": company_table(liabilities=math.nan)}
    path = tmp_path / "out" / "book.xlsx"
    exportar.write_workbook(tables, summary(tables), path)
    return openpyxl.load_workbook(path)


def headers(sheet):
    return [cell.value for cell in sheet[1]]


def column_of(sheet, header):
    return headers(sheet).index(header) + 1


def test_summary_sheet_comes_first_then_one_sheet_per_company(workbook):
    assert workbook.sheetnames == ["Summary", "XMPL", "NOLB"]


def test_headers_label_the_unit(workbook):
    assert headers(workbook["XMPL"]) == [
        "Fiscal year",
        "Revenue (USD millions)",
        "Net income (USD millions)",
        "Total assets (USD millions)",
        "Total liabilities (USD millions)",
        "Liabilities source",
        "Net margin",
    ]
    assert headers(workbook["Summary"])[:2] == ["Ticker", "Fiscal year"]


def test_money_is_written_in_millions_with_thousands_separator(workbook):
    sheet = workbook["XMPL"]
    cell = sheet.cell(row=3, column=column_of(sheet, "Revenue (USD millions)"))
    assert cell.value == 1500
    assert cell.number_format == "#,##0"


def test_net_margin_is_a_percentage(workbook):
    sheet = workbook["XMPL"]
    cell = sheet.cell(row=2, column=column_of(sheet, "Net margin"))
    assert cell.value == -0.05
    assert cell.number_format == "0.0%"


def test_fiscal_year_shows_without_decimals(workbook):
    sheet = workbook["XMPL"]
    assert sheet["A2"].value == 2023
    assert sheet["A2"].number_format == "0"


def test_header_is_bold_and_frozen(workbook):
    for sheet in workbook.worksheets:
        assert sheet.freeze_panes == "A2"
        assert all(cell.font.bold for cell in sheet[1])


def test_columns_are_wide_enough_for_their_header(workbook):
    sheet = workbook["XMPL"]
    for cell in sheet[1]:
        width = sheet.column_dimensions[cell.column_letter].width
        assert width >= len(cell.value)


def test_missing_value_is_an_empty_cell(workbook):
    sheet = workbook["NOLB"]
    cell = sheet.cell(row=3, column=column_of(sheet, "Total liabilities (USD millions)"))
    assert cell.value is None


def test_derived_liabilities_are_labelled_in_the_cell(workbook):
    sheet = workbook["XMPL"]
    column = column_of(sheet, "Liabilities source")
    assert sheet.cell(row=2, column=column).value == "reported"
    assert sheet.cell(row=3, column=column).value == "derived"


def test_missing_liabilities_have_no_label(workbook):
    sheet = workbook["NOLB"]
    assert sheet.cell(row=3, column=column_of(sheet, "Liabilities source")).value is None


def test_the_label_header_explains_what_derived_means(workbook):
    for sheet in workbook.worksheets:
        note = sheet.cell(row=1, column=column_of(sheet, "Liabilities source")).comment
        assert "not reported by the company" in note.text


def test_input_tables_are_not_changed(tmp_path):
    table = company_table()
    exportar.write_workbook({"XMPL": table}, summary({"XMPL": table}), tmp_path / "a.xlsx")
    assert table.loc[2024, "Revenue"] == 1_500_000_000.0
