"""Tests of the tab "Individual schedules": the tab, its header and rows, free cells."""
import openpyxl
import pytest

from scheduler.model import Schedule
from scheduler.writing.sheet_individual_schedules import GREY, create_individual_schedules_sheet
from tests.writing.sheet_individual_schedules_test_tools import (ALL_DAYS, FIRST_ROW,
                                                                 FIRST_VOLUNTEER_COLUMN,
                                                                 fill_colour, make_assignments,
                                                                 make_problem, make_volunteer)


# The tab

def test_sheet_is_called_individual_schedules():
    """The function adds a tab called "Individual schedules" to the workbook."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    assert "Individual schedules" in workbook.sheetnames


def test_existing_individual_schedules_sheet_raises_value_error():
    """A workbook that already has an "Individual schedules" tab is an error."""
    # Arrange
    workbook = openpyxl.Workbook()
    workbook.create_sheet("Individual schedules")
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="Individual schedules"):
        create_individual_schedules_sheet(workbook, problem, schedule)


def test_header_rows_and_day_time_columns_are_frozen():
    """The nickname and group rows and the Day and Time columns stay in view when scrolling."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    assert workbook["Individual schedules"].freeze_panes == "C3"


# Header and rows

def test_header_row_has_day_time_and_the_volunteers_in_alphabetical_order():
    """Row 1 holds Day, Time and one nickname per volunteer, sorted by nickname."""
    # Arrange
    # volunteers given as Mock Mane, Testy Hooves, Dummy Dash.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 3
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS),
                                       make_volunteer("Testy Hooves", ALL_DAYS),
                                       make_volunteer("Dummy Dash", ALL_DAYS)],
                           demand=demand)
    assignments = (make_assignments("Mock Mane", "Tickets", 32, 36)
                   | make_assignments("Testy Hooves", "Tickets", 32, 36)
                   | make_assignments("Dummy Dash", "Tickets", 32, 36))
    schedule = Schedule(assignments=assignments)

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    headers = []
    for column in range(1, sheet.max_column + 1):
        headers.append(sheet.cell(row=1, column=column).value)
    assert headers == ["Day", "Time", "Dummy Dash", "Mock Mane", "Testy Hooves"]


def test_volunteer_without_shifts_still_gets_a_column():
    """A volunteer who works nowhere still has a column, so nobody silently disappears."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 2
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS),
                                       make_volunteer("Testy Hooves", ALL_DAYS),
                                       make_volunteer("Dummy Dash", ALL_DAYS)],
                           demand=demand)
    # No assignments for Dummy Dash.
    assignments = (make_assignments("Mock Mane", "Tickets", 32, 36)
                   | make_assignments("Testy Hooves", "Tickets", 32, 36))
    schedule = Schedule(assignments=assignments)

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    headers = []
    for column in range(1, sheet.max_column + 1):
        headers.append(sheet.cell(row=1, column=column).value)
    assert "Dummy Dash" in headers


def test_each_row_shows_the_day_and_time_of_its_half_hour():
    """From row 3 on, columns A and B hold the day and time of each half-hour row."""
    # Arrange
    # Tickets Friday 14:00-15:00 (blocks 32-35).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

    expected = []
    for time in ["13:30", "14:00", "14:30", "15:00"]:
        expected.append(("Friday", time))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW, sheet.max_row + 1):
        result.append((sheet.cell(row=row, column=1).value,
                       sheet.cell(row=row, column=2).value))
    assert result == expected


def test_night_rows_show_their_convention_day():
    """A half hour after midnight is shown under the convention day before it."""
    # Arrange
    # Saturday night 01:00 = block 172.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(172, 176):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 172, 176))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = (sheet.cell(row=FIRST_ROW + 1, column=1).value,
              sheet.cell(row=FIRST_ROW + 1, column=2).value)
    assert result == ("Saturday", "01:00")


# Free cells

def test_free_cell_is_white_when_the_volunteer_could_work():
    """A free cell during convention hours of an available volunteer has no fill."""
    # Arrange
    # Tickets 14:00-15:00. Mock Mane works, Testy Hooves (column D, alphabetical) is free
    # but available all weekend.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS),
                                       make_volunteer("Testy Hooves", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

    expected = [None, None]  # 14:00 and 14:30: no fill

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Only the rows with demand (14:00, 14:30), not the margin rows 13:30 and 15:00.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 3):
        result.append(fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN + 1)))
    assert result == expected


def test_free_cell_is_grey_when_the_volunteer_is_not_available():
    """A free cell of a volunteer who is not available then is filled grey."""
    # Arrange
    # Tickets Friday 14:00-15:00. Mock Mane works, Testy Hooves (column D, alphabetical) is
    # only there on Saturday morning (blocks 96-105), so not on Friday.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS),
                                       make_volunteer("Testy Hooves", set(range(96, 106)))],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

    expected = [GREY, GREY]  # 14:00 and 14:30

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Only the rows with demand (14:00, 14:30), like the white test.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 3):
        result.append(fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN + 1)))
    assert result == expected


def test_margin_rows_are_grey():
    """The margin rows have no demand, so they are grey even for someone available all weekend."""
    # Arrange
    # Tickets Friday 14:00-15:00, so the margin rows are 13:30 and 15:00. Mock Mane is
    # available all weekend and works the whole demand.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

    expected = [GREY, GREY]  # 13:30 and 15:00

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The first row (13:30) and the last row (15:00) of the tab.
    sheet = workbook["Individual schedules"]
    result = [fill_colour(sheet.cell(row=FIRST_ROW, column=FIRST_VOLUNTEER_COLUMN)),
              fill_colour(sheet.cell(row=sheet.max_row, column=FIRST_VOLUNTEER_COLUMN))]
    assert result == expected
