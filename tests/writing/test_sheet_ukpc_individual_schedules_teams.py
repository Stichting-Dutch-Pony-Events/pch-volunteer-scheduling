"""Tests of create_team_schedules_sheets and team_tab_name: one tab per team."""
import openpyxl
import pytest

from scheduler.model import Post, Problem, Schedule, Settings, Volunteer, all_blocks
from scheduler.writing.sheet_ukpc_individual_schedules import (
    create_team_schedules_sheets, create_ukpc_individual_schedules_sheet, team_tab_name)


# Passed explicitly instead of relying on the defaults in model.py. Friday = blocks 0-95,
# Saturday = 96-191, Sunday = 192-287 (block 0 = Friday 06:00, block 32 = Friday 14:00).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)

# The layout of an overview tab: the volunteers from row 3, their names in column A.
FIRST_ROW = 3


def _volunteer(name: str, team: str = "") -> Volunteer:
    """A volunteer available all weekend who can do Tickets; name and team matter."""
    return Volunteer(name=name, skills={"Tickets": 1}, available_blocks=ALL_DAYS, team=team)


def _problem(volunteers: list[Volunteer], team_colours: dict[str, str]) -> Problem:
    """These volunteers and teams; Tickets needs one person on Friday 14:00-15:00."""
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    return Problem(volunteers=volunteers, posts=[Post("Tickets")], demand=demand,
                   settings=RULES, team_colours=team_colours)


def _works(name: str, post: str, first_block: int, block_after_last: int) -> set[tuple]:
    """The assignments for one volunteer at one post, from first_block up to block_after_last."""
    assignments = set()
    for block in range(first_block, block_after_last):
        assignments.add((name, post, block))
    return assignments


# team_tab_name

def test_tab_name_is_team_and_the_team_name():
    """A team's tab is called "Team " plus the team name."""
    # Arrange
    # (Nothing to arrange.)

    # Act
    result = team_tab_name("Tech")

    # Assert
    assert result == "Team Tech"


def test_long_tab_name_is_cut_to_31_characters():
    """Excel allows at most 31 characters in a tab name, so a longer one is cut."""
    # Arrange
    team = "x" * 40

    # "Team " is 5 characters, so 26 of the team name are left.
    expected = "Team " + "x" * 26

    # Act
    result = team_tab_name(team)

    # Assert
    assert result == expected


def test_characters_excel_forbids_become_a_dash():
    """Each of [ ] : * ? / and backslash in a team name becomes "-" in the tab name."""
    # Arrange
    # One of each forbidden character (the backslash is written twice in Python code).
    team = "a[b]c:d*e?f/g\\h"

    # Act
    result = team_tab_name(team)

    # Assert
    assert result == "Team a-b-c-d-e-f-g-h"


# create_team_schedules_sheets

def test_each_team_with_volunteers_gets_a_tab_in_the_order_of_the_teams_tab():
    """One tab per team, in the order of problem.team_colours."""
    # Arrange
    # Ticketing comes first on the Teams tab, although Tech comes first in the alphabet and
    # Testy Hooves (Tech) comes first in the list of volunteers.
    workbook = openpyxl.Workbook()
    problem = _problem([_volunteer("Testy Hooves", "Tech"), _volunteer("Mock Mane", "Ticketing")],
                       team_colours={"Ticketing": "", "Tech": ""})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_team_schedules_sheets(workbook, problem, schedule)

    # Assert
    # The first tab is openpyxl's own empty "Sheet".
    assert workbook.sheetnames[1:] == ["Team Ticketing", "Team Tech"]


def test_team_tab_lists_only_that_teams_volunteers():
    """A team tab has a row for each volunteer of that team, and no one else."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem = _problem([_volunteer("Mock Mane", "Ticketing"), _volunteer("Testy Hooves", "Tech"),
                        _volunteer("Dummy Dash", "Ticketing")],
                       team_colours={"Ticketing": "", "Tech": ""})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # The two Ticketing volunteers A-Z, and no more rows.
    expected = ["Dummy Dash\n(Ticketing)", "Mock Mane\n(Ticketing)"]

    # Act
    create_team_schedules_sheets(workbook, problem, schedule)

    # Assert
    # Every row from FIRST_ROW down to the last one used. The names are rich text (bold
    # nickname): compare them as plain text (str).
    sheet = workbook["Team Ticketing"]
    result = []
    for row in range(FIRST_ROW, sheet.max_row + 1):
        result.append(str(sheet.cell(row=row, column=1).value))
    assert result == expected


def test_team_without_volunteers_gets_no_tab():
    """A team on the Teams tab that nobody is in gets no tab."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem = _problem([_volunteer("Testy Hooves", "Tech")],
                       team_colours={"Tech": "", "Gopher": ""})
    schedule = Schedule(assignments=set())

    # Act
    create_team_schedules_sheets(workbook, problem, schedule)

    # Assert
    assert workbook.sheetnames[1:] == ["Team Tech"]


def test_volunteers_without_a_team_get_no_tab():
    """Without any teams no team tab is added."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem = _problem([_volunteer("Mock Mane")], team_colours={})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_team_schedules_sheets(workbook, problem, schedule)

    # Assert
    assert workbook.sheetnames == ["Sheet"]


def test_team_tab_has_the_same_columns_as_the_ukpc_individual_schedules():
    """The time row of a team tab equals the time row of the Individual schedules (UKPC)."""
    # Arrange
    # Demand on Friday 14:00-15:00 and Saturday 10:00-11:00; only Testy Hooves (Tech) works,
    # on Saturday. The Tech tab still has both days, like the Individual schedules (UKPC).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in [*range(32, 36), *range(112, 116)]:   # * unpacks both ranges into one list
        demand[("Tickets", block)] = 1
    problem = Problem(volunteers=[_volunteer("Mock Mane", "Ticketing"),
                                  _volunteer("Testy Hooves", "Tech")],
                      posts=[Post("Tickets")], demand=demand, settings=RULES,
                      team_colours={"Ticketing": "", "Tech": ""})
    schedule = Schedule(assignments=(_works("Mock Mane", "Tickets", 32, 36)
                                     | _works("Testy Hooves", "Tickets", 112, 116)))

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)
    create_team_schedules_sheets(workbook, problem, schedule)

    # Assert
    full = workbook["Individual schedules (UKPC)"]
    team = workbook["Team Tech"]
    full_row = []
    team_row = []
    for column in range(1, full.max_column + 1):
        full_row.append(full.cell(row=2, column=column).value)
        team_row.append(team.cell(row=2, column=column).value)
    assert team_row == full_row


def test_existing_team_tab_raises_value_error():
    """A team tab name that is already in the workbook is refused."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem = _problem([_volunteer("Mock Mane", "Ticketing")], team_colours={"Ticketing": ""})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))
    create_team_schedules_sheets(workbook, problem, schedule)

    # Act
    # (Act and Assert are combined: pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="Team Ticketing"):
        create_team_schedules_sheets(workbook, problem, schedule)
