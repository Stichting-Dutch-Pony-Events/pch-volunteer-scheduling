import openpyxl
import pytest

from scheduler.model import Problem, Schedule, Settings, all_blocks
from scheduler.writing.sheet_assignments import create_assignments_sheet
from tests.writing.sheet_individual_schedules_test_tools import (
    make_assignments, make_problem, make_volunteer)


# Passed explicitly instead of relying on the defaults in model.py. Friday = blocks 0-95,
# Saturday = 96-191, Sunday = 192-287 (block 0 = Friday 06:00, block 8 = Friday 08:00).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_BLOCKS = all_blocks(RULES)

# Days whose alphabetical order is not the day order (Friday comes before Thursday in the
# alphabet), for the sorting test. Thursday = blocks 0-95, Friday = 96-191.
THURSDAY_RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180,
                          min_break_minutes=30, days=("Thursday", "Friday"))

HEADER = ("Nickname", "Day", "Time", "Post")


def _problem_and_schedule(assignments: set[tuple[str, str, int]],
                          settings: Settings = RULES) -> tuple[Problem, Schedule]:
    """A schedule with these assignments, and a problem whose demand is exactly that work.

    Mock Mane and Testy Hooves are available the whole convention. The tab itself only
    uses the settings (for the day and time of a block); the rest keeps the problem real.
    """
    demand = {}
    for volunteer_name, post, block in assignments:
        if (post, block) not in demand:
            demand[(post, block)] = 0
        demand[(post, block)] = demand[(post, block)] + 1
    volunteers = [make_volunteer("Mock Mane", all_blocks(settings)),
                  make_volunteer("Testy Hooves", all_blocks(settings))]
    problem = make_problem(volunteers=volunteers, demand=demand, settings=settings)
    return problem, Schedule(assignments=assignments)


def _rows_of_the_tab(problem: Problem, schedule: Schedule) -> list[tuple]:
    """Make the Assignments tab in a new workbook and return its rows, the header first."""
    workbook = openpyxl.Workbook()
    create_assignments_sheet(workbook, problem, schedule)
    sheet = workbook["Assignments"]
    return list(sheet.iter_rows(values_only=True))


def test_the_header_row_is_nickname_day_time_post():
    """Row 1 holds the headers Nickname, Day, Time and Post, in that order."""
    # Arrange
    problem, schedule = _problem_and_schedule(make_assignments("Mock Mane", "Tickets", 8, 16))

    # Act
    rows = _rows_of_the_tab(problem, schedule)

    # Assert
    assert rows[0] == HEADER


def test_there_is_one_row_per_assignment():
    """Below the header there is exactly one row for every assignment in the schedule."""
    # Arrange
    # Mock Mane works Tickets 08:00-10:00 (8 blocks), Testy Hooves Infobooth 08:00-09:00
    # (4 blocks): 12 assignments.
    assignments = (make_assignments("Mock Mane", "Tickets", 8, 16)
                   | make_assignments("Testy Hooves", "Infobooth", 8, 12))
    problem, schedule = _problem_and_schedule(assignments)

    # Act
    rows = _rows_of_the_tab(problem, schedule)

    # Assert
    assert len(rows) == 1 + 12   # the header, then one row per assignment


def test_a_row_holds_the_nickname_day_time_and_post_of_the_block():
    """An assignment becomes a row with the nickname, the day, the time and the post."""
    # Arrange
    # One assignment only (block 8 = Friday 08:00), so row 2 does not depend on the order.
    problem, schedule = _problem_and_schedule(make_assignments("Mock Mane", "Tickets", 8, 9))

    # Act
    rows = _rows_of_the_tab(problem, schedule)

    # Assert
    assert rows[1] == ("Mock Mane", "Friday", "08:00", "Tickets")


def test_a_night_block_is_under_its_convention_day():
    """A block at Saturday 01:00 (on the calendar early Sunday) is written as Saturday."""
    # Arrange
    # Block 172 = Saturday (day 1) * 96 + 19 hours after 06:00 * 4 = Saturday 01:00.
    problem, schedule = _problem_and_schedule(make_assignments("Mock Mane", "Tickets", 172, 173))

    # Act
    rows = _rows_of_the_tab(problem, schedule)

    # Assert
    assert rows[1] == ("Mock Mane", "Saturday", "01:00", "Tickets")


def test_the_rows_are_sorted_by_nickname_then_time():
    """Rows go by nickname, then by time: a night block after the day, whatever the post."""
    # Arrange
    # Testy Hooves works first (Friday 10:00) but comes last: the nickname goes first.
    # Mock Mane's Saturday 01:00 (block 172) is the night after Saturday 08:00 (block 104),
    # although "01:00" < "08:00" as text; and the post must not change the order.
    assignments = (make_assignments("Testy Hooves", "Tickets", 16, 17)
                   | make_assignments("Mock Mane", "Tickets", 172, 173)
                   | make_assignments("Mock Mane", "Infobooth", 104, 105)
                   | make_assignments("Mock Mane", "Tickets", 32, 33))
    problem, schedule = _problem_and_schedule(assignments)

    expected = [HEADER,
                ("Mock Mane", "Friday", "14:00", "Tickets"),
                ("Mock Mane", "Saturday", "08:00", "Infobooth"),
                ("Mock Mane", "Saturday", "01:00", "Tickets"),
                ("Testy Hooves", "Friday", "10:00", "Tickets")]

    # Act
    rows = _rows_of_the_tab(problem, schedule)

    # Assert
    assert rows == expected


def test_the_days_are_sorted_in_day_order_not_alphabetically():
    """Thursday comes before Friday, in the order of the Days on Settings."""
    # Arrange
    # Thursday 10:00 = block 16, Friday 10:00 = block 112 (with THURSDAY_RULES).
    assignments = (make_assignments("Mock Mane", "Tickets", 112, 113)
                   | make_assignments("Mock Mane", "Tickets", 16, 17))
    problem, schedule = _problem_and_schedule(assignments, settings=THURSDAY_RULES)

    expected = [HEADER,
                ("Mock Mane", "Thursday", "10:00", "Tickets"),
                ("Mock Mane", "Friday", "10:00", "Tickets")]

    # Act
    rows = _rows_of_the_tab(problem, schedule)

    # Assert
    assert rows == expected


def test_without_assignments_there_is_only_the_header_row():
    """An empty schedule gives a tab with just the header row."""
    # Arrange
    problem, schedule = _problem_and_schedule(set())

    # Act
    rows = _rows_of_the_tab(problem, schedule)

    # Assert
    assert rows == [HEADER]


def test_the_sheet_is_hidden():
    """The Assignments tab is hidden: it is for the program, not for people."""
    # Arrange
    problem, schedule = _problem_and_schedule(make_assignments("Mock Mane", "Tickets", 8, 16))
    workbook = openpyxl.Workbook()

    # Act
    create_assignments_sheet(workbook, problem, schedule)

    # Assert
    assert workbook["Assignments"].sheet_state == "hidden"


def test_a_workbook_that_already_has_the_tab_is_an_error():
    """A workbook that already has an "Assignments" tab is an error, e.g. when called twice."""
    # Arrange
    problem, schedule = _problem_and_schedule(make_assignments("Mock Mane", "Tickets", 8, 16))
    workbook = openpyxl.Workbook()
    workbook.create_sheet("Assignments")

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="Assignments"):
        create_assignments_sheet(workbook, problem, schedule)
