import pytest
from openpyxl import Workbook
from openpyxl.chart._chart import ChartBase
from openpyxl.utils.cell import coordinate_from_string
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.model import Post, Problem, Schedule, SearchPoint, Settings, Volunteer, all_blocks
from scheduler.summary import (fair_share_differences, hours_histogram, summary_lines,
                               team_averages)
from scheduler.writing.sheet_summary import create_summary_sheet

# weight_work_stretch: the unavoidable part of the work stretch penalty (minimum number of
# stretches times this weight).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 weight_work_stretch=20, days=("Friday", "Saturday", "Sunday"))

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


def _three_volunteers() -> tuple[Problem, Schedule]:
    """Mock Mane and Testy Hooves in Ticketing, Dummy Dash in no team. Tickets needs 1
    person on Friday blocks 32-43 (a fair share of 4 blocks each); Mock Mane works blocks
    32-35, Dummy Dash 36-43, Testy Hooves nothing. No search progress. Penalty per rule
    (made up, the summary does not check it): fair spread 90, skill score 30, round times 0.
    """
    demand = {}
    assignments = set()
    for block in range(32, 44):
        demand[("Tickets", block)] = 1
    for block in range(32, 36):
        assignments.add(("Mock Mane", "Tickets", block))
    for block in range(36, 44):
        assignments.add(("Dummy Dash", "Tickets", block))
    volunteers = []
    for name, team in [("Mock Mane", "Ticketing"), ("Testy Hooves", "Ticketing"),
                       ("Dummy Dash", "")]:
        volunteers.append(Volunteer(name=name, team=team, skills={"Tickets": 1},
                                    available_blocks=all_blocks(RULES)))
    problem = Problem(settings=RULES, volunteers=volunteers, posts=[Post("Tickets")],
                      team_colours={"Ticketing": "C9DAF8"}, demand=demand)
    penalty_per_rule = {"skill_score": 30, "fair_spread": 90, "round_times": 0}
    return problem, Schedule(assignments=assignments, penalty=120,
                             penalty_per_rule=penalty_per_rule)


def _sheet_of(problem: Problem, schedule: Schedule) -> Worksheet:
    """The Summary tab of a new workbook for this problem and schedule."""
    workbook = Workbook()
    create_summary_sheet(workbook, problem, schedule)
    return workbook["Summary"]


def _table(sheet: Worksheet, title: str, columns: int) -> list[list]:
    """The rows under the header of the section with this title, up to the first empty
    cell in column A: the values of its first columns.
    """
    row = _row_with(sheet, title) + 2
    rows = []
    while sheet.cell(row=row, column=1).value is not None:
        values = []
        for column in range(1, columns + 1):
            values.append(sheet.cell(row=row, column=column).value)
        rows.append(values)
        row = row + 1
    return rows


def _chart_titled(sheet: Worksheet, title: str) -> ChartBase:
    """The one chart on the sheet with this title."""
    found = []
    for chart in sheet._charts:
        if _title_of(chart) == title:
            found.append(chart)
    assert len(found) == 1, f"expected one chart titled {title!r}"
    return found[0]


def _title_of(chart: ChartBase) -> str:
    """The text of a chart's title."""
    return chart.title.tx.rich.p[0].r[0].t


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


# --- the chart of the search progress ---

def test_search_progress_chart_has_two_lines():
    """A chart "Penalty while searching": the penalty and the lowest possible penalty."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    assert len(_chart_titled(sheet, "Penalty while searching").series) == 2


def test_chart_lines_use_the_columns_of_the_progress_table():
    """Both lines take the seconds as x and their own column of the table as y."""
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    first_row = _row_with(sheet, "Seconds") + 1
    last_row = first_row + len(PROGRESS) - 1
    penalty, lowest = _chart_titled(sheet, "Penalty while searching").series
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
    penalty, lowest = _chart_titled(sheet, "Penalty while searching").series
    assert penalty.tx.strRef.f == f"'Summary'!$B${header_row}"
    assert lowest.tx.strRef.f == f"'Summary'!$C${header_row}"


# --- without progress ---

def test_schedule_without_progress_says_so_and_has_no_table_or_chart():
    """A schedule not made by the solver: one line instead of the table, and no progress
    chart.
    """
    # Arrange
    # (Nothing to arrange beyond the helper.)

    # Act
    sheet = _summary_sheet([])

    # Assert
    title_row = _row_with(sheet, "Search progress")
    assert sheet.cell(row=title_row + 1, column=1).value == "No search progress recorded."
    assert sheet.cell(row=title_row + 2, column=1).value is None
    titles = []
    for chart in sheet._charts:
        titles.append(_title_of(chart))
    assert "Penalty while searching" not in titles


# --- the order of the sections ---

def test_sections_follow_the_summary_lines_in_a_fixed_order():
    """Hours worked, Hours per team, Fair share per volunteer, Penalty per rule, then Search
    progress.
    """
    # Arrange
    problem, schedule = _problem_and_schedule(PROGRESS)
    lines = summary_lines(problem, schedule)

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    rows = []
    for title in ["Hours worked", "Hours per team", "Fair share per volunteer",
                  "Penalty per rule", "Search progress"]:
        rows.append(_row_with(sheet, title))
    assert rows == sorted(rows)
    assert rows[0] > 1 + len(lines)


@pytest.mark.parametrize("title, next_title", [("Hours worked", "Hours per team"),
                                               ("Hours per team", "Fair share per volunteer"),
                                               ("Fair share per volunteer", "Penalty per rule"),
                                               ("Penalty per rule", "Search progress")])
def test_a_section_starts_below_the_chart_of_the_section_before(title: str, next_title: str):
    """The next section's title is below the bottom of this section's chart (a row is at
    least 0.5 cm high), so a chart never covers a table.
    """
    # Arrange
    problem, schedule = _three_volunteers()

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    chart = _chart_titled(sheet, title)
    # Until the file is saved, the chart's anchor is its top left cell, e.g. "F12".
    letter, chart_top_row = coordinate_from_string(chart.anchor)
    rows_covered = chart.height / 0.5
    assert _row_with(sheet, next_title) > chart_top_row + rows_covered


# --- the hours worked ---

def test_hours_worked_has_a_bold_title_a_bold_header_and_the_histogram():
    """A bold "Hours worked", a bold header (Hours, Volunteers), then hours_histogram."""
    # Arrange
    problem, schedule = _three_volunteers()
    expected = []
    for hours, volunteers in hours_histogram(problem, schedule):
        expected.append([hours, volunteers])

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    title_row = _row_with(sheet, "Hours worked")
    assert sheet.cell(row=title_row, column=1).font.bold is True
    for column, text in [(1, "Hours"), (2, "Volunteers")]:
        assert sheet.cell(row=title_row + 1, column=column).value == text
        assert sheet.cell(row=title_row + 1, column=column).font.bold is True
    assert _table(sheet, "Hours worked", 2) == expected


def test_hours_worked_chart_shows_the_volunteers_per_range():
    """A bar chart "Hours worked": the ranges as categories, the counts as bars."""
    # Arrange
    problem, schedule = _three_volunteers()

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    first_row = _row_with(sheet, "Hours worked") + 2
    last_row = first_row + len(hours_histogram(problem, schedule)) - 1
    (series,) = _chart_titled(sheet, "Hours worked").series
    assert series.cat.strRef.f == f"'Summary'!$A${first_row}:$A${last_row}"
    assert series.val.numRef.f == f"'Summary'!$B${first_row}:$B${last_row}"


# --- the hours per team ---

def test_hours_per_team_has_a_header_and_the_team_averages():
    """A bold header (Team, Volunteers, Average hours, Average fair share), then
    team_averages.
    """
    # Arrange
    problem, schedule = _three_volunteers()
    expected = []
    for team, volunteers, hours, share in team_averages(problem, schedule):
        expected.append([team, volunteers, hours, share])

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    header_row = _row_with(sheet, "Hours per team") + 1
    header = []
    for column in range(1, 5):
        header.append(sheet.cell(row=header_row, column=column).value)
        assert sheet.cell(row=header_row, column=column).font.bold is True
    assert header == ["Team", "Volunteers", "Average hours", "Average fair share"]
    assert _table(sheet, "Hours per team", 4) == expected


def test_hours_per_team_chart_shows_the_average_hours_and_fair_share_per_team():
    """A bar chart "Hours per team" with two bars per team: average hours and fair share."""
    # Arrange
    problem, schedule = _three_volunteers()

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    header_row = _row_with(sheet, "Hours per team") + 1
    first_row = header_row + 1
    last_row = first_row + len(team_averages(problem, schedule)) - 1
    hours, share = _chart_titled(sheet, "Hours per team").series
    for series, letter in [(hours, "C"), (share, "D")]:
        assert series.cat.strRef.f == f"'Summary'!$A${first_row}:$A${last_row}"
        assert series.val.numRef.f == f"'Summary'!${letter}${first_row}:${letter}${last_row}"
        assert series.tx.strRef.f == f"'Summary'!${letter}${header_row}"


# --- the fair share per volunteer ---

def test_fair_share_per_volunteer_has_a_header_and_a_row_per_volunteer_with_the_difference():
    """A bold header (Volunteer, Hours worked, Fair share, Difference), then
    fair_share_differences with the difference (hours worked minus fair share).
    """
    # Arrange
    problem, schedule = _three_volunteers()
    expected = []
    for name, hours, share in fair_share_differences(problem, schedule):
        expected.append([name, hours, share, hours - share])

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    header_row = _row_with(sheet, "Fair share per volunteer") + 1
    header = []
    for column in range(1, 5):
        header.append(sheet.cell(row=header_row, column=column).value)
        assert sheet.cell(row=header_row, column=column).font.bold is True
    assert header == ["Volunteer", "Hours worked", "Fair share", "Difference"]
    assert _table(sheet, "Fair share per volunteer", 4) == expected


def test_fair_share_chart_shows_the_difference_per_volunteer_furthest_above_on_top():
    """A horizontal bar chart of the differences, the first volunteer of the table on top."""
    # Arrange
    problem, schedule = _three_volunteers()

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    first_row = _row_with(sheet, "Fair share per volunteer") + 2
    last_row = first_row + len(problem.volunteers) - 1
    chart = _chart_titled(sheet, "Fair share per volunteer")
    (series,) = chart.series
    assert chart.type == "bar"
    assert series.cat.strRef.f == f"'Summary'!$A${first_row}:$A${last_row}"
    assert series.val.numRef.f == f"'Summary'!$D${first_row}:$D${last_row}"
    # Excel draws the first category at the bottom unless the axis is turned around.
    assert chart.x_axis.scaling.orientation == "maxMin"


def test_fair_share_chart_grows_with_the_number_of_volunteers():
    """With 30 volunteers the chart is taller than with 3, so every name stays readable."""
    # Arrange
    problem, schedule = _three_volunteers()
    many = []
    for number in range(1, 31):
        many.append(Volunteer(name=f"Volunteer {number:02}", skills={"Tickets": 1},
                              available_blocks=all_blocks(RULES)))
    many_problem = Problem(settings=RULES, volunteers=many, posts=[Post("Tickets")],
                           demand=problem.demand)

    # Act
    few_sheet = _sheet_of(problem, schedule)
    many_sheet = _sheet_of(many_problem, Schedule(assignments=set()))

    # Assert
    few_height = _chart_titled(few_sheet, "Fair share per volunteer").height
    many_height = _chart_titled(many_sheet, "Fair share per volunteer").height
    assert many_height > few_height


# --- the penalty per rule ---

def test_penalty_per_rule_has_a_header_and_a_row_per_rule_largest_first():
    """A bold header (Rule, Penalty, Share, Unavoidable), then each rule that was on with
    its readable name, its penalty, its share of the total and the part no schedule can
    avoid, the largest penalty first.
    """
    # Arrange
    problem, schedule = _three_volunteers()

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    header_row = _row_with(sheet, "Penalty per rule") + 1
    header = []
    for column in range(1, 5):
        header.append(sheet.cell(row=header_row, column=column).value)
        assert sheet.cell(row=header_row, column=column).font.bold is True
    assert header == ["Rule", "Penalty", "Share", "Unavoidable"]
    assert _table(sheet, "Penalty per rule", 4) == [
        ["work above fair share", 90, 0.75, 0],
        ["skill score", 30, 0.25, 0],
        ["start or end off the half hour", 0, 0.0, 0]]


def test_penalty_per_rule_gives_the_unavoidable_part_of_the_work_stretches():
    """The work stretches have an unavoidable part: Tickets needs 12 blocks of work, so at
    least 1 stretch (of at most 12 blocks) x 20.
    """
    # Arrange
    problem, schedule = _three_volunteers()
    schedule = Schedule(assignments=schedule.assignments, penalty=80,
                        penalty_per_rule={"fewer_stretches": 60, "skill_score": 20})

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    assert _table(sheet, "Penalty per rule", 4) == [["number of work stretches", 60, 0.75, 20],
                                                    ["skill score", 20, 0.25, 0]]


def test_penalty_per_rule_share_is_shown_as_a_percentage():
    """The Share column has a percentage format, so 0.75 reads as 75%."""
    # Arrange
    problem, schedule = _three_volunteers()

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    first_row = _row_with(sheet, "Penalty per rule") + 2
    assert sheet.cell(row=first_row, column=3).number_format == "0%"


def test_penalty_per_rule_share_is_empty_when_every_rule_costs_nothing():
    """With a total of 0 there is nothing to divide: the Share cells stay empty."""
    # Arrange
    problem, schedule = _problem_and_schedule([])
    schedule = Schedule(assignments=schedule.assignments, penalty=0,
                        penalty_per_rule={"skill_score": 0, "event_wishes": 0})

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    assert _table(sheet, "Penalty per rule", 3) == [["skill score", 0, None],
                                                    ["work during wished events", 0, None]]


def test_penalty_per_rule_chart_shows_the_penalty_per_rule_largest_on_top():
    """A horizontal bar chart with two bars per rule, the penalty and the unavoidable part,
    the first rule of the table on top.
    """
    # Arrange
    problem, schedule = _three_volunteers()

    # Act
    sheet = _sheet_of(problem, schedule)

    # Assert
    header_row = _row_with(sheet, "Penalty per rule") + 1
    first_row = header_row + 1
    last_row = first_row + 2   # three rules
    chart = _chart_titled(sheet, "Penalty per rule")
    penalty, unavoidable = chart.series
    assert chart.type == "bar"
    for series, letter in [(penalty, "B"), (unavoidable, "D")]:
        assert series.cat.strRef.f == f"'Summary'!$A${first_row}:$A${last_row}"
        assert series.val.numRef.f == f"'Summary'!${letter}${first_row}:${letter}${last_row}"
        assert series.tx.strRef.f == f"'Summary'!${letter}${header_row}"
    assert chart.x_axis.scaling.orientation == "maxMin"


def test_schedule_without_soft_rules_says_so_and_has_no_penalty_chart():
    """Only hard rules (or a schedule made by hand): one line instead of the table, and no
    penalty chart.
    """
    # Arrange
    # (Nothing to arrange beyond the helper: its schedule has no penalty per rule.)

    # Act
    sheet = _summary_sheet(PROGRESS)

    # Assert
    title_row = _row_with(sheet, "Penalty per rule")
    assert sheet.cell(row=title_row + 1, column=1).value == "No soft rules were switched on."
    assert sheet.cell(row=title_row + 2, column=1).value is None
    titles = []
    for chart in sheet._charts:
        titles.append(_title_of(chart))
    assert "Penalty per rule" not in titles
