"""Excel input and output for the simulation."""

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def add_table(book, title, headers, rows, editable=False):
    sheet = book.create_sheet(title)
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    sheet.freeze_panes = "B2"
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.tabColor = "187B77"
    sheet.row_dimensions[1].height = 25
    for column in sheet.columns:
        heading = column[0]
        heading.fill = PatternFill("solid", fgColor="163552")
        heading.font = Font(color="FFFFFF", bold=True)
        width = max(16, len(str(heading.value)) + 5)
        for cell in column[1:]:
            colour = "F0F5F9" if cell.row % 2 == 0 else "FFFFFF"
            if isinstance(cell.value, str):
                width = max(width, len(cell.value) + 4)
            if isinstance(cell.value, float):
                cell.number_format = "0.0000"
                if cell.value != 0 and abs(cell.value) < 0.0001:
                    cell.number_format = "0.00E+00"
            if editable and cell.column == 3:
                cell.font = Font(color="1555B0", bold=True)
                colour = "E3F2FF"
                cell.number_format = "General"
            cell.fill = PatternFill("solid", fgColor=colour)
        sheet.column_dimensions[get_column_letter(heading.column)].width = width


def add_inputs(book, config, editable=False):
    rows = []
    for group, values in config.items():
        if isinstance(values, dict):
            for key, value in values.items():
                rows.append([group, key, value])
        else:
            rows.append(["control", group, values])
    add_table(book, "Inputs", ["Section", "Parameter", "Value"], rows, editable)


def read_inputs(path):
    book = load_workbook(path, read_only=True)
    config = {}
    try:
        for section, key, value in book["Inputs"].iter_rows(
            min_row=2, max_col=3, values_only=True
        ):
            if section is None and key is None and value is None:
                continue
            if not section or not key or value is None or str(value).startswith("="):
                raise ValueError(f"Enter a constant value for {key} in Inputs")
            if section == "control":
                group = config
            else:
                if section not in config:
                    config[section] = {}
                group = config[section]
            if key in group:
                raise ValueError(f"Repeated input: {key}")
            group[key] = value
    finally:
        book.close()
    return config


def save_results(path, config, versions, results, sweep):
    book = Workbook()
    book.remove(book.active)
    brayton, vapour = results
    rows = []
    for key, value in brayton.items():
        if key not in ("cycle", "states"):
            rows.append([key, value, vapour.get(key)])
    add_table(
        book, "Summary", ["Metric", "Reversed Brayton", "Vapour compression"], rows
    )
    for result in results:
        states = result["states"]
        headers = list(states[0].keys())
        rows = []
        for state in states:
            rows.append(list(state.values()))
        add_table(book, result["cycle"], headers, rows)
    add_table(
        book,
        "Pressure sweep",
        ["Pressure ratio", "Electrical COP", "Status", "Reason"],
        sweep,
    )
    add_inputs(book, config)
    add_table(book, "Software", ["Package", "Version"], versions.items())
    book.save(path)
