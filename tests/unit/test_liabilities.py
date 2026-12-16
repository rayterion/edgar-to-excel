"""Decision 6: work out total liabilities when a company does not report them.

derived = liabilities and equity - equity - temporary equity
"""
import math

import pytest

import limpar

BOTH_SIDES = "LiabilitiesAndStockholdersEquity"
PARENT_EQUITY = "StockholdersEquity"
ALL_EQUITY = "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"


def balance(val, end="2024-12-31", filed="2025-03-01", form="10-K"):
    return {"end": end, "val": val, "filed": filed, "form": form, "accn": "demo"}


def make_facts(**tags):
    return {"cik": 1, "facts": {"us-gaap": {
        tag: {"units": {"USD": entries if isinstance(entries, list) else [entries]}}
        for tag, entries in tags.items()
    }}}


def year_2024(**tags):
    tags.setdefault("Assets", balance(tags.get(BOTH_SIDES, balance(0))["val"]))
    return limpar.annual_table(make_facts(**tags)).loc[2024]


def test_derived_from_both_sides_minus_equity():
    row = year_2024(**{BOTH_SIDES: balance(9000), PARENT_EQUITY: balance(5000)})
    assert row["Total liabilities"] == 4000
    assert row["Liabilities source"] == "derived"


def test_a_reported_value_is_never_replaced():
    row = year_2024(**{"Liabilities": balance(3900), BOTH_SIDES: balance(9000),
                       PARENT_EQUITY: balance(5000)})
    assert row["Total liabilities"] == 3900
    assert row["Liabilities source"] == "reported"


def test_noncontrolling_interest_is_not_counted_as_a_liability():
    row = year_2024(**{BOTH_SIDES: balance(9000), PARENT_EQUITY: balance(5000),
                       ALL_EQUITY: balance(5600)})
    assert row["Total liabilities"] == 3400


def test_whole_equity_wins_even_if_parent_equity_was_filed_later():
    row = year_2024(**{BOTH_SIDES: balance(9000),
                       ALL_EQUITY: balance(5600, filed="2025-03-01"),
                       PARENT_EQUITY: balance(5000, filed="2026-03-01")})
    assert row["Total liabilities"] == 3400


@pytest.mark.parametrize("tag", [
    "RedeemableNoncontrollingInterestEquityCarryingAmount",
    "TemporaryEquityCarryingAmountAttributableToParent",
    "TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests",
])
def test_temporary_equity_is_not_counted_as_a_liability(tag):
    row = year_2024(**{BOTH_SIDES: balance(9000), ALL_EQUITY: balance(5600), tag: balance(300)})
    assert row["Total liabilities"] == 3100


def test_both_parts_of_temporary_equity_are_subtracted():
    row = year_2024(**{
        BOTH_SIDES: balance(9000), PARENT_EQUITY: balance(5000),
        "RedeemableNoncontrollingInterestEquityCarryingAmount": balance(300),
        "TemporaryEquityCarryingAmountAttributableToParent": balance(100),
    })
    assert row["Total liabilities"] == 3600


def test_total_temporary_equity_is_not_added_to_its_parts():
    row = year_2024(**{
        BOTH_SIDES: balance(9000), PARENT_EQUITY: balance(5000),
        "TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests":
            balance(400),
        "RedeemableNoncontrollingInterestEquityCarryingAmount": balance(300),
    })
    assert row["Total liabilities"] == 3600


def test_negative_equity_makes_liabilities_larger_than_assets():
    row = year_2024(**{BOTH_SIDES: balance(9000), PARENT_EQUITY: balance(-500)})
    assert row["Total liabilities"] == 9500


@pytest.mark.parametrize("only", [BOTH_SIDES, PARENT_EQUITY])
def test_one_side_alone_leaves_the_cell_empty(only):
    row = year_2024(**{"Assets": balance(9000), only: balance(5000)})
    assert math.isnan(row["Total liabilities"])
    assert not isinstance(row["Liabilities source"], str)


def test_values_from_different_dates_are_not_mixed():
    row = year_2024(**{BOTH_SIDES: balance(9000, end="2024-12-31"),
                       PARENT_EQUITY: balance(5000, end="2024-06-30")})
    assert math.isnan(row["Total liabilities"])


def test_quarterly_reports_are_ignored():
    row = year_2024(**{BOTH_SIDES: balance(9000, form="10-Q"),
                       PARENT_EQUITY: balance(5000, form="10-Q"),
                       "Assets": balance(9000)})
    assert math.isnan(row["Total liabilities"])


def test_each_year_is_decided_on_its_own():
    facts = make_facts(**{
        "Liabilities": balance(3000, end="2023-12-31", filed="2024-03-01"),
        BOTH_SIDES: [balance(8000, end="2023-12-31", filed="2024-03-01"), balance(9000)],
        PARENT_EQUITY: [balance(4000, end="2023-12-31", filed="2024-03-01"), balance(5000)],
        "Assets": [balance(8000, end="2023-12-31", filed="2024-03-01"), balance(9000)],
    })
    table = limpar.annual_table(facts)
    assert table["Total liabilities"].to_dict() == {2023: 3000, 2024: 4000}
    assert table["Liabilities source"].to_dict() == {2023: "reported", 2024: "derived"}


def test_summary_carries_the_label():
    facts = make_facts(**{BOTH_SIDES: balance(9000), PARENT_EQUITY: balance(5000),
                          "Assets": balance(9000)})
    summary = limpar.summary_table({"XMPL": limpar.annual_table(facts)})
    assert summary.loc["XMPL", "Liabilities source"] == "derived"
