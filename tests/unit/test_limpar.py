import math

import limpar
from helpers import load_fixture


def test_balance_sheet_value_comes_from_annual_reports_only():
    facts = load_fixture("assets_10k_and_10q.json")
    assets = limpar.annual_values(facts, ["Assets"], over_a_year=False)
    assert assets["val"].to_dict() == {2022: 900, 2023: 1000}


def test_annual_values_keep_the_filing_they_came_from():
    facts = load_fixture("assets_10k_and_10q.json")
    latest = limpar.annual_values(facts, ["Assets"], over_a_year=False).loc[2023]
    assert latest["accn"] == "0000001234-24-000001"
    assert latest["form"] == "10-K"
    assert latest["filed"] == "2024-02-20"


def test_unknown_tag_gives_empty_result():
    facts = load_fixture("assets_10k_and_10q.json")
    assert limpar.annual_values(facts, ["Liabilities"], over_a_year=False).empty


def test_comparisons_are_not_labelled_with_the_filings_year():
    # Both values sit in the FY2023 filing; the first is last year's comparison.
    facts = load_fixture("fy_is_the_filing_year.json")
    assets = limpar.annual_values(facts, ["Assets"], over_a_year=False)
    assert assets["val"].to_dict() == {2022: 900, 2023: 1000}


def test_same_period_in_several_filings_keeps_the_latest_filed():
    # 900 (Feb 2023), amended to 910 (May 2023), restated to 925 (Feb 2024).
    facts = load_fixture("restated_value.json")
    assets = limpar.annual_values(facts, ["Assets"], over_a_year=False)
    assert len(assets) == 1
    assert assets.loc[2022, "val"] == 925
    assert assets.loc[2022, "filed"] == "2024-02-20"


def test_quarter_reported_inside_a_10k_is_ignored():
    # The 10-K for 2023 carries the full year (120) and the fourth quarter (35).
    facts = load_fixture("quarter_inside_10k.json")
    income = limpar.annual_values(facts, ["NetIncomeLoss"], over_a_year=True)
    assert income.loc[2023, "val"] == 120


def test_53_week_fiscal_year_still_counts_as_a_year():
    facts = load_fixture("quarter_inside_10k.json")
    income = limpar.annual_values(facts, ["NetIncomeLoss"], over_a_year=True)
    assert income.loc[2022, "val"] == 100


def test_revenue_combines_the_different_tags_by_period():
    facts = load_fixture("revenue_tags.json")
    revenue = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True)
    assert revenue["val"].to_dict() == {2017: 500, 2018: 600, 2019: 777, 2020: 800}


def test_revenue_records_which_tag_was_used():
    facts = load_fixture("revenue_tags.json")
    revenue = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True)
    assert revenue.loc[2017, "tag"] == "SalesRevenueNet"
    assert revenue.loc[2020, "tag"] == "RevenueFromContractWithCustomerExcludingAssessedTax"


def test_total_revenues_wins_over_a_narrower_tag_in_the_same_filing():
    # 2019 appears as Revenues (777, the total) and as RevenueFromContract...
    # (700, only the sales from customer contracts), both in the same filing.
    facts = load_fixture("revenue_tags.json")
    revenue = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True)
    assert revenue.loc[2019, "val"] == 777
    assert revenue.loc[2019, "tag"] == "Revenues"


def test_a_newer_filing_still_beats_the_tag_order():
    # Restated later under the narrower tag: the latest filing wins first.
    def entry(val, filed):
        return {"start": "2019-01-01", "end": "2019-12-31", "val": val,
                "filed": filed, "form": "10-K", "accn": filed}

    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [entry(700, "2020-02-20")]}},
        "RevenueFromContractWithCustomerExcludingAssessedTax":
            {"units": {"USD": [entry(720, "2021-02-20")]}},
    }}}
    revenue = limpar.annual_values(facts, limpar.REVENUE_TAGS, over_a_year=True)
    assert revenue.loc[2019, "val"] == 720


EXPECTED_COLUMNS = ["Revenue", "Net income", "Total assets", "Total liabilities",
                    "Liabilities source", "Net margin"]


def test_annual_table_has_one_column_per_metric_plus_net_margin():
    table = limpar.annual_table(load_fixture("full_company.json"))
    assert list(table.columns) == EXPECTED_COLUMNS
    assert table.index.name == "Fiscal year"


def test_annual_table_keeps_the_last_five_fiscal_years():
    table = limpar.annual_table(load_fixture("full_company.json"))
    assert list(table.index) == [2020, 2021, 2022, 2023, 2024]


def test_annual_table_values_for_one_year():
    row = limpar.annual_table(load_fixture("full_company.json")).loc[2024]
    assert row["Revenue"] == 1_500_000_000  # not the Q4 or the 10-Q value
    assert row["Net income"] == 300_000_000
    assert row["Total assets"] == 6_000_000_000
    assert row["Total liabilities"] == 3_500_000_000


def test_net_margin_is_net_income_over_revenue():
    table = limpar.annual_table(load_fixture("full_company.json"))
    assert table.loc[2024, "Net margin"] == 0.2
    assert table.loc[2023, "Net margin"] == -0.05  # a loss gives a negative margin


def test_missing_liabilities_stay_empty_not_zero():
    table = limpar.annual_table(load_fixture("no_liabilities.json"))
    assert math.isnan(table.loc[2024, "Total liabilities"])
    assert table.loc[2024, "Total assets"] == 9_000_000_000


def test_net_margin_is_empty_when_revenue_is_missing():
    facts = load_fixture("assets_10k_and_10q.json")  # only Assets
    table = limpar.annual_table(facts)
    assert table["Net margin"].isna().all()
    assert table["Revenue"].isna().all()


def test_summary_has_the_latest_year_of_each_company():
    tables = {
        "XMPL": limpar.annual_table(load_fixture("full_company.json")),
        "NOLB": limpar.annual_table(load_fixture("no_liabilities.json")),
    }
    summary = limpar.summary_table(tables)
    assert list(summary.index) == ["XMPL", "NOLB"]
    assert summary.index.name == "Ticker"
    assert list(summary.columns) == ["Fiscal year"] + EXPECTED_COLUMNS
    assert summary.loc["XMPL", "Fiscal year"] == 2024
    assert summary.loc["XMPL", "Revenue"] == 1_500_000_000
    assert math.isnan(summary.loc["NOLB", "Total liabilities"])


def test_latest_source_names_the_filing_behind_a_number():
    source = limpar.latest_source(load_fixture("full_company.json"), "Revenue")
    assert source == {
        "year": 2024,
        "value": 1_500_000_000,
        "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
        "form": "10-K",
        "filed": "2025-02-20",
        "accn": "0000001234-25-000001",
    }


def test_latest_source_is_none_when_the_metric_is_missing():
    assert limpar.latest_source(load_fixture("assets_10k_and_10q.json"), "Revenue") is None


def test_summary_skips_a_company_without_annual_data():
    tables = {
        "XMPL": limpar.annual_table(load_fixture("full_company.json")),
        "EMPT": limpar.annual_table({"cik": 1, "facts": {}}),
    }
    assert list(limpar.summary_table(tables).index) == ["XMPL"]
