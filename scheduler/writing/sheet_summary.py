"""The tab "Summary" of the output workbook: the summary lines and the search progress.

create_summary_sheet first, then the helpers it uses.
"""
from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.chart.series import SeriesLabel, StrRef
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.model import Problem, Schedule
from scheduler.summary import summary_lines

BOLD = Font(bold=True)

# The search progress table: its columns, and how wide they are (Excel's unit, about one
# character). The summary lines above it stay in column A and simply run on to the right.
PROGRESS_HEADER = ["Seconds", "Penalty", "Lowest possible penalty"]
PROGRESS_COLUMN_WIDTHS = {"A": 10, "B": 10, "C": 24}

# The chart: where its top left corner goes (to the right of the table) and its size in cm.
CHART_COLUMN = "E"
CHART_WIDTH = 18
CHART_HEIGHT = 9

# The colours of the two lines (Penalty, Lowest possible penalty): blue and orange, easy to
# tell apart, also when printed. LINE_WIDTH is in EMU, Excel's unit (12700 = 1 point).
LINE_COLOURS = {2: "2F5597", 3: "C55A11"}
LINE_WIDTH = 22225


def create_summary_sheet(workbook: Workbook, problem: Problem, schedule: Schedule) -> None:
    """Add the tab "Summary": a bold title, the summary lines (summary_lines) one per row,
    then the search progress: a bold "Search progress", a header row (Seconds, Penalty,
    Lowest possible penalty) and one row per SearchPoint, with a chart of both penalties
    over time to the right of the table. Without any progress (a schedule not made by the
    solver) one line says so instead, and there is no table or chart. A workbook that
    already has a "Summary" tab is a ValueError.
    """
    debug_print("create_summary_sheet: creating tab Summary")
    if "Summary" in workbook.sheetnames:
        raise ValueError("The workbook already has a 'Summary' tab.")
    sheet = workbook.create_sheet("Summary")

    # 1. The title and the summary lines, one per row in column A.
    sheet.append(["Summary"])
    sheet["A1"].font = BOLD
    for line in summary_lines(problem=problem, schedule=schedule):
        sheet.append([line])

    # 2. An empty row, then the search progress.
    sheet.append([])
    sheet.append(["Search progress"])
    title_row = sheet.max_row   # read once, right after appending (see sheet_post_schedule.py)
    sheet.cell(row=title_row, column=1).font = BOLD

    if not schedule.progress:
        sheet.append(["No search progress recorded."])
        return

    _write_progress_table(sheet, schedule, header_row=title_row + 1)
    _add_progress_chart(sheet, header_row=title_row + 1, points=len(schedule.progress))


def _write_progress_table(sheet: Worksheet, schedule: Schedule, header_row: int) -> None:
    """The bold header in header_row, then one row per SearchPoint below it."""
    sheet.append(PROGRESS_HEADER)
    for column in range(1, len(PROGRESS_HEADER) + 1):
        sheet.cell(row=header_row, column=column).font = BOLD

    for point in schedule.progress:
        sheet.append([point.seconds, point.penalty, point.lowest_possible_penalty])
        # Seconds with one decimal; penalties with a thousands separator.
        row = sheet.max_row
        sheet.cell(row=row, column=1).number_format = "0.0"
        sheet.cell(row=row, column=2).number_format = "#,##0"
        sheet.cell(row=row, column=3).number_format = "#,##0"

    for letter, width in PROGRESS_COLUMN_WIDTHS.items():
        sheet.column_dimensions[letter].width = width


def _add_progress_chart(sheet: Worksheet, header_row: int, points: int) -> None:
    """A chart of the penalty and the lowest possible penalty (y) against the seconds (x),
    from the table that starts at header_row, next to the table.
    """
    first_row = header_row + 1
    last_row = header_row + points

    chart = ScatterChart()
    chart.title = "Penalty while searching"
    chart.x_axis.title = "Seconds"
    chart.y_axis.title = "Penalty"
    chart.width = CHART_WIDTH
    chart.height = CHART_HEIGHT
    # Newer Excel versions hide the axes of an openpyxl chart unless told otherwise.
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    # The titles next to the plot and the legend at the top (under the title; at the bottom
    # it runs into the title of the seconds), instead of on top of the lines.
    chart.title.overlay = False
    chart.x_axis.title.overlay = False
    chart.y_axis.title.overlay = False
    chart.legend.position = "t"
    # Whole seconds along the bottom, and only horizontal grid lines.
    chart.x_axis.number_format = "0"
    chart.x_axis.majorGridlines = None

    seconds = Reference(sheet, min_col=1, min_row=first_row, max_row=last_row)
    for column in [2, 3]:   # Penalty, Lowest possible penalty
        values = Reference(sheet, min_col=column, min_row=first_row, max_row=last_row)
        series = Series(values, seconds, title_from_data=False)
        # The line's name is its header cell, so the legend says what it is.
        series.tx = _header_cell_reference(sheet, header_row, column)
        # A plain line in its own colour; no dots (a long search has hundreds of points).
        series.marker.symbol = "none"
        series.graphicalProperties.line.solidFill = LINE_COLOURS[column]
        series.graphicalProperties.line.width = LINE_WIDTH
        series.smooth = False
        chart.series.append(series)

    sheet.add_chart(chart, f"{CHART_COLUMN}{header_row}")


def _header_cell_reference(sheet: Worksheet, header_row: int, column: int) -> SeriesLabel:
    """A series name that points at a header cell, e.g. 'Summary'!$B$12."""
    letter = get_column_letter(column)
    return SeriesLabel(strRef=StrRef(f"'{sheet.title}'!${letter}${header_row}"))
