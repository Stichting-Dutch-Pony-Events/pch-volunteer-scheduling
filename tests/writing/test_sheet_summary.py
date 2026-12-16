import pytest
from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.model import Post, Problem, Schedule, SearchPoint, Settings, Volunteer, all_blocks
from scheduler.summary import summary_lines
from scheduler.writing.sheet_summary import create_summary_sheet

RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

# Three moments of a search: a first schedule at 1.5 s, a better one at 4 s, the end at 10 s.
PROGRESS = [SearchPoint(seconds=1.5, penalty=300, lowest_possible_penalty=100),
            SearchPoint(seconds=4.0, penalty=250, lowest_possible_penalty=120),
            SearchPoint(seconds=10.0, penalty=250, lowest_possible_penalty=150)]


def _problem_and_schedule(progress: list[SearchPoint]) -> tuple[Problem, Schedule]:
    """Mock Mane works Tickets on Friday 14:00-15:00 (blocks 32-35), with this progress."""
    demand = {}
    assignments = set()
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
        assignments.add(("Mock Mane", "Tickets", block))
    volunteer = Volunteer(name="Mock Mane", skills={"Tickets": 1},
                          available_blocks=all_blocks(RULES))
    problem = Problem(settings=RULES, volunteers=[volunteer], posts=[Post("Tickets")],
                      demand=demand)
    return problem, Schedule(assignments=assignments, progress=progress)


def _summary_sheet(progress: list[SearchPoint]) -> Worksheet:
    """The Summary tab of a new workbook, for the problem above with this progress."""
    problem, schedule = _problem_and_schedule(progress)
    workbook = Workbook()
    create_summary_sheet(workbook, problem, schedule)
    return workbook["Summary"]


def _row_with(sheet: Worksheet, text: str) -> int:
    """The number of the first row whose cell in column A holds text."""
    for row in range(1, sheet.max_row + 1):
        if sheet.cell(row=row, column=1).value == text:
            return row
    raise AssertionError(f"no row with {text!r} in column A")


# --- the summary lines ---

def test_summary_tab_starts_with_a_bold_title():
    """Cell A1 says "Summary", in bold."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    assert sheet["A1"].value == "Summary"
    assert sheet["A1"].font.bold is True


def test_summary_lines_follow_the_title_one_per_row():
    """Below the title, every line of summary_lines in column A, in order."""
    # Arrange
    problem, schedule = _problem_and_schedule(PROGRESS)
    expected = summary_lines(problem, schedule)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    for index, line in enumerate(expected):
        assert sheet.cell(row=2 + index, column=1).value == line


def test_workbook_that_already_has_a_summary_tab_raises_value_error():
    """A second Summary tab is refused (e.g. the function was called twice)."""
    # Arrange
    problem, schedule = _problem_and_schedule(PROGRESS)
    workbook = Workbook()
    create_summary_sheet(workbook, problem, schedule)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="Summary"):
        create_summary_sheet(workbook, problem, schedule)


# --- the search progress table ---

def test_search_progress_has_a_bold_title_and_a_bold_header():
    """A bold "Search progress", then a bold header: Seconds, Penalty, Lowest possible."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    title_row = _row_with(sheet, "Search progress")
    assert sheet.cell(row=title_row, column=1).font.bold is True
    header = []
    for column in range(1, 4):
        cell = sheet.cell(row=title_row + 1, column=column)
        header.append(cell.value)
        assert cell.font.bold is True
    assert header == ["Seconds", "Penalty", "Lowest possible penalty"]


def test_search_progress_has_a_row_per_point_in_order():
    """Under the header, one row per SearchPoint: seconds, penalty, lowest possible penalty."""
    # Arrange
    expected = []
    for point in PROGRESS:
        expected.append([point.seconds, point.penalty, point.lowest_possible_penalty])

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    first_row = _row_with(sheet, "Seconds") + 1
    rows = []
    for row in range(first_row, first_row + len(PROGRESS)):
        values = []
        for column in range(1, 4):
            values.append(sheet.cell(row=row, column=column).value)
        rows.append(values)
    assert rows == expected
    assert sheet.cell(row=first_row + len(PROGRESS), column=1).value is None


# --- the chart ---

def test_summary_tab_has_one_chart_with_two_lines():
    """One chart, with a line for the penalty and one for the lowest possible penalty."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    assert len(sheet._charts) == 1
    assert len(sheet._charts[0].series) == 2


def test_chart_lines_use_the_columns_of_the_progress_table():
    """Both lines take the seconds as x and their own column of the table as y."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    first_row = _row_with(sheet, "Seconds") + 1
    last_row = first_row + len(PROGRESS) - 1
    penalty, lowest = sheet._charts[0].series
    seconds_range = f"'Summary'!$A${first_row}:$A${last_row}"
    assert penalty.xVal.numRef.f == seconds_range
    assert lowest.xVal.numRef.f == seconds_range
    assert penalty.yVal.numRef.f == f"'Summary'!$B${first_row}:$B${last_row}"
    assert lowest.yVal.numRef.f == f"'Summary'!$C${first_row}:$C${last_row}"


def test_chart_lines_are_named_after_their_column():
    """Each line's name is its header cell (Penalty, Lowest possible penalty)."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    header_row = _row_with(sheet, "Seconds")
    penalty, lowest = sheet._charts[0].series
    assert penalty.tx.strRef.f == f"'Summary'!$B${header_row}"
    assert lowest.tx.strRef.f == f"'Summary'!$C${header_row}"


# --- without progress ---

def test_schedule_without_progress_says_so_and_has_no_table_or_chart():
    """A schedule not made by the solver: one line instead of the table, and no chart."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet([])

    # Assert
    title_row = _row_with(sheet, "Search progress")
    assert sheet.cell(row=title_row + 1, column=1).value == "No search progress recorded."
    assert sheet.cell(row=title_row + 2, column=1).value is None
    assert sheet._charts == []
