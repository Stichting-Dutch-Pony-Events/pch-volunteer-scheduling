from pathlib import Path

import openpyxl
import pytest

from scheduler.model import Post, Problem, Schedule, Settings, Volunteer
from scheduler.reading.workbook import read_problem
from scheduler.solving.solver import solve
from scheduler.writing.output import write_output


TEST_WORKBOOK = Path(__file__).parent.parent / "data" / "test_input.xlsx"

RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


def _small_problem_and_schedule() -> tuple[Problem, Schedule]:
    """Tickets needs 1 person on Friday 14:00-15:00 (blocks 32-35), and Mock Mane does it."""
    demand = {}
    assignments = set()
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
        assignments.add(("Mock Mane", "Tickets", block))
    volunteer = Volunteer(name="Mock Mane", skills={"Tickets": 1},
                          available_blocks=set(range(32, 36)))
    problem = Problem(volunteers=[volunteer], posts=[Post("Tickets")], demand=demand,
                      settings=RULES)
    return problem, Schedule(assignments=assignments)


def _problem_with_a_team_and_schedule() -> tuple[Problem, Schedule]:
    """As _small_problem_and_schedule, but Mock Mane is in team Ticketing."""
    problem, schedule = _small_problem_and_schedule()
    problem.volunteers[0].team = "Ticketing"
    problem.team_colours = {"Ticketing": ""}
    return problem, schedule


def test_writes_a_file_at_the_given_path(tmp_path):
    """After writing, the output file exists."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"

    # Act
    write_output(problem, schedule, path)

    # Assert
    assert path.exists()


def test_file_has_the_summary_and_the_schedule_tabs_in_order(tmp_path: Path):
    """By default the Summary first, the post and individual schedules, the hidden Assignments
    last; no "Sheet"."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"

    # Act
    # (No ukpc argument: this test also pins the default, without the UKPC style tabs.)
    write_output(problem, schedule, path)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert workbook.sheetnames == ["Summary", "Post schedule", "Individual schedules",
                                   "Assignments"]


def test_file_opens_on_the_summary(tmp_path: Path):
    """The tab Excel shows when the file is opened is the Summary."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"

    # Act
    write_output(problem, schedule, path)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert workbook.active.title == "Summary"


def test_written_file_contains_the_schedule(tmp_path: Path):
    """The header and the nicknames can be read back from the saved file."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"

    # The header, then the demand (14:00-15:00) with half an hour of empty margin rows
    # before and after it.
    expected_result = [("Day", "Time", "Tickets")]
    for time in ["13:30", "13:45"]:
        expected_result.append(("Friday", time, None))
    for time in ["14:00", "14:15", "14:30", "14:45"]:
        expected_result.append(("Friday", time, "Mock Mane"))
    for time in ["15:00", "15:15"]:
        expected_result.append(("Friday", time, None))

    # Act
    write_output(problem, schedule, path)

    # Assert
    sheet = openpyxl.load_workbook(path)["Post schedule"]
    result = []
    for row in range(1, 10):
        result.append((sheet.cell(row=row, column=1).value,
                       sheet.cell(row=row, column=2).value,
                       sheet.cell(row=row, column=3).value))
    assert result == expected_result


def test_team_tabs_come_after_the_ukpc_individual_schedules(tmp_path: Path):
    """With ukpc and teams, the team tabs follow the Individual schedules (UKPC)."""
    # Arrange
    problem, schedule = _problem_with_a_team_and_schedule()
    path = tmp_path / "output.xlsx"

    expected = ["Summary", "Post schedule", "Individual schedules (UKPC)", "Team Ticketing",
                "Assignments"]

    # Act
    write_output(problem, schedule, path, ukpc=True)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert workbook.sheetnames == expected


def test_existing_file_is_overwritten(tmp_path: Path):
    """An existing file at the path is replaced by the new output."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"
    old_workbook = openpyxl.Workbook()
    old_workbook.active.title = "Old"
    old_workbook.save(path)

    # Act
    write_output(problem, schedule, path)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert workbook.sheetnames == ["Summary", "Post schedule", "Individual schedules",
                                   "Assignments"]


def test_without_ukpc_there_are_no_team_tabs(tmp_path: Path):
    """Without ukpc, a problem with teams still gets no "Team ..." tabs."""
    # Arrange
    problem, schedule = _problem_with_a_team_and_schedule()
    path = tmp_path / "output.xlsx"

    # Act
    write_output(problem, schedule, path, ukpc=False)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert "Team Ticketing" not in workbook.sheetnames


def test_with_ukpc_the_ukpc_tabs_replace_the_individual_schedules(tmp_path: Path):
    """With ukpc the "Individual schedules (UKPC)" tab comes instead of the default one."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"

    # Act
    write_output(problem, schedule, path, ukpc=True)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert "Individual schedules" not in workbook.sheetnames
    assert "Individual schedules (UKPC)" in workbook.sheetnames


@pytest.mark.parametrize("ukpc", [False, True])
def test_the_output_has_a_hidden_assignments_tab(tmp_path: Path, ukpc: bool):
    """With and without ukpc, the output has an Assignments tab that is hidden."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"

    # Act
    write_output(problem, schedule, path, ukpc=ukpc)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert workbook["Assignments"].sheet_state == "hidden"


def test_with_the_assignments_tab_the_file_still_opens_on_the_summary(tmp_path: Path):
    """The hidden Assignments tab does not change the tab Excel opens on: the Summary."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / "output.xlsx"

    # Act
    write_output(problem, schedule, path)

    # Assert
    workbook = openpyxl.load_workbook(path)
    assert workbook.active.title == "Summary"
    assert workbook.active.sheet_state == "visible"


@pytest.mark.parametrize("file_name", ["output.ods", "output.xls", "output"])
def test_path_that_is_not_xlsx_raises_value_error(tmp_path, file_name):
    """Only .xlsx is written for now; any other extension is an error mentioning .xlsx."""
    # Arrange
    problem, schedule = _small_problem_and_schedule()
    path = tmp_path / file_name

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match=r"\.xlsx"):
        write_output(problem, schedule, path)


def test_test_workbook_goes_all_the_way_to_an_output_file(tmp_path):
    """Read the test workbook, solve it and write it: every person needed fills one cell."""
    # Arrange
    problem = read_problem(TEST_WORKBOOK)
    schedule = solve(problem)
    path = tmp_path / "output.xlsx"

    # Demand is met exactly, so the number of filled-in name cells is the total demand.
    expected_result = 0
    for needed in problem.demand.values():
        expected_result = expected_result + needed

    # Act
    write_output(problem, schedule, path)

    # Assert
    sheet = openpyxl.load_workbook(path)["Post schedule"]
    result = 0
    for row in range(2, sheet.max_row + 1):          # row 1 is the header
        for column in range(3, sheet.max_column + 1):  # columns A and B are Day and Time
            if sheet.cell(row=row, column=column).value is not None:
                result = result + 1
    assert result == expected_result
