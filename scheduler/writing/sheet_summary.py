"""The tab "Summary" of the output workbook: the summary lines, then five sections, each a
small table with a chart to the right of it: hours worked, hours per team, fair share per
volunteer, penalty per rule and the search progress.

create_summary_sheet first, then one function per section in the same order, then the
helpers they share.
"""
import math

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, ScatterChart, Series
from openpyxl.chart.data_source import AxDataSource, StrRef
from openpyxl.chart.series import SeriesLabel
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.model import Problem, Schedule
from scheduler.summary import (fair_share_differences, hours_histogram, penalties_by_rule,
                               summary_lines, team_averages)

BOLD = Font(bold=True)

# The tables use columns A-D; how wide they are (Excel's unit, about one character). The
# summary lines above them stay in column A and simply run on to the right.
COLUMN_WIDTHS = {"A": 22, "B": 13, "C": 24, "D": 18}

# The charts: their top left corner (column E stays empty as a margin) and their size in cm.
CHART_COLUMN = "F"
CHART_WIDTH = 18
CHART_HEIGHT = 9

# The fair share chart has a bar per volunteer, so it grows: this much per volunteer, plus
# room for the title and the axis.
CM_PER_VOLUNTEER = 0.5
CM_FOR_TITLE_AND_AXIS = 3

# A row is at least this high (Excel's default row of 15 points is 0.53 cm); used to keep a
# chart from covering the next section.
ROW_HEIGHT_CM = 0.5

# The colours: blue for the main bars and line, orange for the one to compare with (fair
# share, lowest possible penalty). Easy to tell apart, also when printed. LINE_WIDTH is in
# EMU, Excel's unit (12700 = 1 point).
BLUE = "2F5597"
ORANGE = "C55A11"
LINE_WIDTH = 22225

# Number formats: hours to the quarter, averages to one decimal, a difference with its sign.
HOURS_FORMAT = "0.00"
AVERAGE_FORMAT = "0.0"
DIFFERENCE_FORMAT = "+0.00;-0.00;0.00"
PENALTY_FORMAT = "#,##0"
SHARE_FORMAT = "0%"


def create_summary_sheet(workbook: Workbook, problem: Problem, schedule: Schedule) -> None:
    """Add the tab "Summary": a bold title and the summary lines (summary_lines) one per
    row, then five sections, each with a bold title, a bold header row, a table and a chart
    to the right of the table:
    1. "Hours worked": how many volunteers worked how many hours (hours_histogram);
    2. "Hours per team": average hours and fair share per team (team_averages);
    3. "Fair share per volunteer": hours, fair share and the difference per volunteer
       (fair_share_differences), as horizontal bars, the one furthest above on top;
    4. "Penalty per rule": the penalty of each soft rule that was on, its share of the
       total and the part no schedule can avoid (penalties_by_rule), as horizontal bars
       (penalty and unavoidable part side by side), the largest on top. Without soft rules
       one line says so instead, and there is no table or chart;
    5. "Search progress": the penalty and the lowest possible penalty over time. Without
       any progress (a schedule not made by the solver) one line says so instead, and there
       is no table or chart.
    A section starts below the chart of the one before. A workbook that already has a
    "Summary" tab is a ValueError.
    """
    debug_print("create_summary_sheet: creating tab Summary")
    if "Summary" in workbook.sheetnames:
        raise ValueError("The workbook already has a 'Summary' tab.")
    sheet = workbook.create_sheet("Summary")

    # 1. The title and the summary lines, one per row in column A.
    sheet.cell(row=1, column=1, value="Summary").font = BOLD
    row = 2
    for line in summary_lines(problem=problem, schedule=schedule):
        sheet.cell(row=row, column=1, value=line)
        row = row + 1

    # 2. The sections, after an empty row; each returns the row where the next one starts.
    row = _write_hours_worked(sheet, problem, schedule, title_row=row + 1)
    row = _write_hours_per_team(sheet, problem, schedule, title_row=row)
    row = _write_fair_share_per_volunteer(sheet, problem, schedule, title_row=row)
    row = _write_penalty_per_rule(sheet, problem, schedule, title_row=row)
    _write_search_progress(sheet, schedule, title_row=row)

    for letter, width in COLUMN_WIDTHS.items():
        sheet.column_dimensions[letter].width = width


def _write_hours_worked(sheet: Worksheet, problem: Problem, schedule: Schedule,
                        title_row: int) -> int:
    """Section 1: per whole hour, how many volunteers worked that long, as columns."""
    rows = []
    for hours, volunteers in hours_histogram(problem, schedule):
        rows.append([hours, volunteers])
    header_row = _write_table(sheet, title_row, "Hours worked", ["Hours", "Volunteers"],
                              rows, number_formats={})

    chart = _bar_chart("Hours worked", "Hours worked", "Volunteers", CHART_HEIGHT)
    chart.legend = None   # one kind of bar: the title says what it is
    # Whole volunteers on the axis (Excel would also show 0.5, 1.5, ...), at most about ten
    # steps.
    highest = max(volunteers for hours, volunteers in rows)
    chart.y_axis.majorUnit = max(1, math.ceil(highest / 10))
    chart.series.append(_bar_series(sheet, header_row, len(rows), value_column=2, colour=BLUE))
    sheet.add_chart(chart, f"{CHART_COLUMN}{header_row}")
    return _next_title_row(header_row, len(rows), CHART_HEIGHT)


def _write_hours_per_team(sheet: Worksheet, problem: Problem, schedule: Schedule,
                          title_row: int) -> int:
    """Section 2: per team the average hours worked next to the average fair share."""
    rows = []
    for team, volunteers, hours, share in team_averages(problem, schedule):
        rows.append([team, volunteers, hours, share])
    header = ["Team", "Volunteers", "Average hours", "Average fair share"]
    header_row = _write_table(sheet, title_row, "Hours per team", header, rows,
                              number_formats={3: AVERAGE_FORMAT, 4: AVERAGE_FORMAT})
    if not rows:
        return header_row + 2

    chart = _bar_chart("Hours per team", "Team", "Hours", CHART_HEIGHT)
    chart.legend.position = "t"
    chart.legend.overlay = False   # above the bars, not on top of them
    for column, colour in [(3, BLUE), (4, ORANGE)]:
        chart.series.append(_bar_series(sheet, header_row, len(rows), column, colour))
    sheet.add_chart(chart, f"{CHART_COLUMN}{header_row}")
    return _next_title_row(header_row, len(rows), CHART_HEIGHT)


def _write_fair_share_per_volunteer(sheet: Worksheet, problem: Problem, schedule: Schedule,
                                    title_row: int) -> int:
    """Section 3: per volunteer the hours above (+) or below (-) their fair share, as
    horizontal bars, the one furthest above on top.
    """
    rows = []
    for name, hours, share in fair_share_differences(problem, schedule):
        rows.append([name, hours, share, hours - share])
    header = ["Volunteer", "Hours worked", "Fair share", "Difference"]
    header_row = _write_table(sheet, title_row, "Fair share per volunteer", header, rows,
                              number_formats={2: HOURS_FORMAT, 3: HOURS_FORMAT,
                                              4: DIFFERENCE_FORMAT})
    if not rows:
        return header_row + 2

    height = max(CHART_HEIGHT, CM_PER_VOLUNTEER * len(rows) + CM_FOR_TITLE_AND_AXIS)
    chart = _bar_chart("Fair share per volunteer", "Volunteer",
                       "Hours above (+) or below (-) the fair share", height)
    chart.type = "bar"   # horizontal bars: the names are easier to read
    chart.legend = None
    # Excel draws the first category at the bottom; turned around, the table's first row
    # (furthest above) is on top. The names go on the far left, clear of the bars below 0.
    chart.x_axis.scaling.orientation = "maxMin"
    chart.x_axis.tickLblPos = "low"
    chart.y_axis.number_format = "+0.0;-0.0;0"
    chart.series.append(_bar_series(sheet, header_row, len(rows), value_column=4,
                                    colour=BLUE))
    sheet.add_chart(chart, f"{CHART_COLUMN}{header_row}")
    return _next_title_row(header_row, len(rows), height)


def _write_penalty_per_rule(sheet: Worksheet, problem: Problem, schedule: Schedule,
                            title_row: int) -> int:
    """Section 4: the penalty of each soft rule that was on and its unavoidable part, as
    horizontal bars, the largest on top; or one line when no soft rule was on.
    """
    penalties = penalties_by_rule(problem, schedule)
    if not penalties:
        sheet.cell(row=title_row, column=1, value="Penalty per rule").font = BOLD
        sheet.cell(row=title_row + 1, column=1, value="No soft rules were switched on.")
        return title_row + 3

    total = 0
    for label, penalty, unavoidable in penalties:
        total = total + penalty
    rows = []
    for label, penalty, unavoidable in penalties:
        # The share of the total; empty when the total is 0 (nothing to divide).
        share = penalty / total if total > 0 else None
        rows.append([label, penalty, share, unavoidable])
    header = ["Rule", "Penalty", "Share", "Unavoidable"]
    header_row = _write_table(sheet, title_row, "Penalty per rule", header, rows,
                              number_formats={2: PENALTY_FORMAT, 3: SHARE_FORMAT,
                                              4: PENALTY_FORMAT})

    chart = _bar_chart("Penalty per rule", "Rule", "Penalty", CHART_HEIGHT)
    chart.type = "bar"   # horizontal bars: the rule names are easier to read
    chart.legend.position = "t"
    chart.legend.overlay = False   # above the bars, not on top of them
    # The table's first row (the largest penalty) on top, as in the fair share chart.
    chart.x_axis.scaling.orientation = "maxMin"
    for column, colour in [(2, BLUE), (4, ORANGE)]:   # Penalty, Unavoidable
        chart.series.append(_bar_series(sheet, header_row, len(rows), column, colour))
    sheet.add_chart(chart, f"{CHART_COLUMN}{header_row}")
    return _next_title_row(header_row, len(rows), CHART_HEIGHT)


def _write_search_progress(sheet: Worksheet, schedule: Schedule, title_row: int) -> None:
    """Section 5: the penalty and the lowest possible penalty (y) against the seconds (x),
    one row per SearchPoint, or one line when there is no progress.
    """
    if not schedule.progress:
        sheet.cell(row=title_row, column=1, value="Search progress").font = BOLD
        sheet.cell(row=title_row + 1, column=1, value="No search progress recorded.")
        return

    rows = []
    for point in schedule.progress:
        rows.append([point.seconds, point.penalty, point.lowest_possible_penalty])
    header = ["Seconds", "Penalty", "Lowest possible penalty"]
    # Seconds with one decimal; penalties with a thousands separator.
    header_row = _write_table(sheet, title_row, "Search progress", header, rows,
                              number_formats={1: "0.0", 2: PENALTY_FORMAT, 3: PENALTY_FORMAT})

    first_row = header_row + 1
    last_row = header_row + len(rows)
    chart = ScatterChart()
    _style_chart(chart, "Penalty while searching", "Seconds", "Penalty", CHART_HEIGHT)
    chart.legend.position = "t"
    # Whole seconds along the bottom, and only horizontal grid lines.
    chart.x_axis.number_format = "0"
    chart.x_axis.majorGridlines = None

    seconds = Reference(sheet, min_col=1, min_row=first_row, max_row=last_row)
    for column, colour in [(2, BLUE), (3, ORANGE)]:   # Penalty, Lowest possible penalty
        values = Reference(sheet, min_col=column, min_row=first_row, max_row=last_row)
        series = Series(values, seconds, title_from_data=False)
        # The line's name is its header cell, so the legend says what it is.
        series.tx = _header_cell_reference(sheet, header_row, column)
        # A plain line in its own colour; no dots (a long search has hundreds of points).
        series.marker.symbol = "none"
        series.graphicalProperties.line.solidFill = colour
        series.graphicalProperties.line.width = LINE_WIDTH
        series.smooth = False
        chart.series.append(series)
    sheet.add_chart(chart, f"{CHART_COLUMN}{header_row}")


# --- helpers shared by the sections ---

def _write_table(sheet: Worksheet, title_row: int, title: str, header: list[str],
                 rows: list[list], number_formats: dict[int, str]) -> int:
    """A bold title in title_row, a bold header below it, then the rows. number_formats
    gives the number format of a column ({column number: format}). Returns the header row.
    """
    sheet.cell(row=title_row, column=1, value=title).font = BOLD
    header_row = title_row + 1
    for column, text in enumerate(header, start=1):
        sheet.cell(row=header_row, column=column, value=text).font = BOLD

    for row_number, values in enumerate(rows, start=header_row + 1):
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row=row_number, column=column, value=value)
            if column in number_formats:
                cell.number_format = number_formats[column]
    return header_row


def _next_title_row(header_row: int, row_count: int, chart_height: float) -> int:
    """Where the next section starts: one empty row below the table or below the chart
    (which starts at the header row), whichever ends lower.
    """
    table_end = header_row + row_count
    chart_end = header_row + math.ceil(chart_height / ROW_HEIGHT_CM)
    return max(table_end, chart_end) + 2


def _bar_chart(title: str, category_title: str, value_title: str, height: float) -> BarChart:
    """An empty bar chart (columns; set type to "bar" for horizontal bars) with its titles."""
    chart = BarChart()
    _style_chart(chart, title, category_title, value_title, height)
    chart.gapWidth = 50   # bars wider than the default, with less space between them
    return chart


def _style_chart(chart: BarChart | ScatterChart, title: str, x_title: str, y_title: str,
                 height: float) -> None:
    """The titles, the size and the settings every chart on this tab shares."""
    chart.title = title
    chart.x_axis.title = x_title
    chart.y_axis.title = y_title
    chart.width = CHART_WIDTH
    chart.height = height
    # Newer Excel versions hide the axes of an openpyxl chart unless told otherwise.
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    # The titles next to the plot, instead of on top of the bars or lines.
    chart.title.overlay = False
    chart.x_axis.title.overlay = False
    chart.y_axis.title.overlay = False


def _bar_series(sheet: Worksheet, header_row: int, row_count: int, value_column: int,
                colour: str) -> Series:
    """Bars for the values in value_column of the table under header_row, with column A
    as the categories and the header cell as the name.
    """
    first_row = header_row + 1
    last_row = header_row + row_count
    values = Reference(sheet, min_col=value_column, min_row=first_row, max_row=last_row)
    series = Series(values, title_from_data=False)
    series.tx = _header_cell_reference(sheet, header_row, value_column)
    # The categories are text (hours ranges, teams, names), so a string reference.
    series.cat = AxDataSource(strRef=StrRef(f"'{sheet.title}'!$A${first_row}:$A${last_row}"))
    series.graphicalProperties.solidFill = colour
    series.graphicalProperties.line.solidFill = colour
    # openpyxl's default draws bars below 0 white; they keep their colour.
    series.invertIfNegative = False
    return series


def _header_cell_reference(sheet: Worksheet, header_row: int, column: int) -> SeriesLabel:
    """A series name that points at a header cell, e.g. 'Summary'!$B$12."""
    letter = get_column_letter(column)
    return SeriesLabel(strRef=StrRef(f"'{sheet.title}'!${letter}${header_row}"))
