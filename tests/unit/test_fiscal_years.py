"""Decision 2: a year is named the way the company names it in its 10-Ks."""
import limpar


def year_end(end, fy, val=100, filed=None, form="10-K"):
    """One year-end value. `fy` is what the filing says it is about."""
    filed = filed or f"{end[:4]}-12-31"
    return {"end": end, "val": val, "fy": fy, "filed": filed, "form": form, "accn": f"{form}-{filed}"}


def make_facts(*entries, **other_tags):
    tags = {"Assets": list(entries), **other_tags}
    return {"cik": 1, "facts": {"us-gaap": {
        tag: {"units": {"USD": rows}} for tag, rows in tags.items()}}}


def years(facts):
    """{fiscal year: the date that year ended}"""
    values = limpar.annual_values(facts, ["Assets"], over_a_year=False)
    return {year: str(end.date()) for year, end in values["end"].items()}


def test_company_that_names_the_year_by_its_end():
    facts = make_facts(year_end("2024-01-31", 2024), year_end("2025-01-31", 2025))
    assert years(facts) == {2024: "2024-01-31", 2025: "2025-01-31"}


def test_company_that_names_the_year_by_its_start():
    facts = make_facts(year_end("2024-01-28", 2023), year_end("2025-02-02", 2024))
    assert years(facts) == {2023: "2024-01-28", 2024: "2025-02-02"}


def test_one_mistyped_filing_neither_renames_nor_drops_a_year():
    facts = make_facts(year_end("2023-01-31", 2023), year_end("2024-01-31", 2024),
                       year_end("2025-01-31", 2025), year_end("2026-01-31", 2025))
    assert list(years(facts)) == [2023, 2024, 2025, 2026]


def test_year_without_its_own_10k_follows_the_same_naming():
    comparison = {**year_end("2023-01-29", 2023), "accn": "10-K-2024-12-31", "filed": "2024-12-31"}
    facts = make_facts(comparison, year_end("2024-01-28", 2023, filed="2024-12-31"))
    assert list(years(facts)) == [2022, 2023]


def test_year_ending_in_early_january_belongs_to_the_year_before():
    # Without this, the years ending Jan 1 and Dec 31, 2023 would both be "2023".
    facts = make_facts(year_end("2023-01-01", 2022), year_end("2023-12-31", 2023))
    assert years(facts) == {2022: "2023-01-01", 2023: "2023-12-31"}


def test_without_fy_the_end_date_decides():
    facts = make_facts(year_end("2024-09-28", None))
    assert list(years(facts)) == [2024]


def test_impossible_fy_is_ignored():
    facts = make_facts(year_end("2024-12-31", 2030))
    assert list(years(facts)) == [2024]


def test_when_filings_are_evenly_split_the_newest_wins():
    facts = make_facts(year_end("2024-01-31", 2024), year_end("2025-01-31", 2024))
    assert list(years(facts)) == [2023, 2024]


def test_amendments_do_not_vote_again():
    facts = make_facts(
        year_end("2024-01-31", 2024, filed="2024-03-01"),
        year_end("2024-01-31", 2023, filed="2024-05-01", form="10-K/A"),
        year_end("2024-01-31", 2023, filed="2024-06-01", form="10-K/A"),
    )
    assert list(years(facts)) == [2024]


def test_quarterly_reports_do_not_vote():
    quarters = [year_end(f"2024-{month}-30", 2023, form="10-Q", filed=f"2024-{month}-30")
                for month in ("04", "06", "09")]
    facts = make_facts(year_end("2024-01-31", 2024), *quarters)
    assert list(years(facts)) == [2024]


def test_every_metric_and_derived_liabilities_use_the_same_naming():
    def rows(val, **extra):
        return [{**year_end("2024-01-28", 2023, val=val), **extra}]

    facts = make_facts(
        *rows(9000),
        NetIncomeLoss=rows(100, start="2023-01-30"),
        Revenues=rows(1000, start="2023-01-30"),
        LiabilitiesAndStockholdersEquity=rows(9000),
        StockholdersEquity=rows(5000),
    )
    table = limpar.annual_table(facts)
    assert list(table.index) == [2023]
    assert table.loc[2023, ["Revenue", "Net income", "Total liabilities"]].tolist() == [
        1000, 100, 4000]
