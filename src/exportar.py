"""Write the cleaned tables to an Excel file with openpyxl."""
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font

MONEY_COLUMNS = ["Revenue", "Net income", "Total assets", "Total liabilities"]
MILLIONS = " (USD millions)"
NUMBER_FORMATS = {"Fiscal year": "0", "Net margin": "0.0%"}


def in_millions(table: pd.DataFrame) -> pd.DataFrame:
    """A copy with money in USD millions and the unit in the column name."""
    shown = table.copy()
    shown[MONEY_COLUMNS] = shown[MONEY_COLUMNS] / 1_000_000
    return shown.rename(columns={name: name + MILLIONS for name in MONEY_COLUMNS})


def style_sheet(sheet) -> None:
    """Bold frozen header, readable numbers, columns wide enough to read."""
    sheet.freeze_panes = "A2"
    for column in sheet.iter_cols():
        header = column[0]
        header.font = Font(bold=True)
        title = str(header.value)
        number_format = "#,##0" if title.endswith(MILLIONS) else NUMBER_FORMATS.get(title, "General")
        for cell in column[1:]:
            cell.number_format = number_format
        sheet.column_dimensions[header.column_letter].width = max(len(title), 10) + 2


def write_workbook(tables: dict[str, pd.DataFrame], summary: pd.DataFrame, path) -> None:
    """One Summary sheet, then one sheet per company."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, table in {"Summary": summary, **tables}.items():
            in_millions(table).to_excel(writer, sheet_name=name)
            style_sheet(writer.sheets[name])
