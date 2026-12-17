"""Tests of the tab "Individual schedules": the shift boxes (text, bold times, borders)."""
import openpyxl

from scheduler.model import Schedule
from scheduler.writing.sheet_individual_schedules import create_individual_schedules_sheet
from tests.writing.sheet_individual_schedules_test_tools import (ALL_DAYS, FIRST_ROW,
                                                                 FIRST_VOLUNTEER_COLUMN, bold_parts,
                                                                 border_sides, make_assignments,
                                                                 make_problem, make_volunteer)


# Boxes

def test_post_is_in_the_top_cell_and_the_times_in_the_bottom_cell():
    """A shift shows its post in its first row and its times in its last row, between empty."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15), so the leading zeros are checked too.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    box_texts = []
    for row in range(4, 8):
        cell_value = sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN).value
        if cell_value is not None:
            box_texts.append(str(cell_value))
        else:
            box_texts.append(None)

    assert box_texts == ["Tickets", None, None, "08:00-10:00"]


def test_one_row_box_has_the_post_and_times_in_one_cell():
    """A shift of one half hour shows post and times together in its only cell."""
    # Arrange
    # Tickets 14:00-14:30 (blocks 32-33).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    box_text = str(sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN).value)

    # Between post and times a non-breaking space (\u00a0): Excel drops a plain one there.
    assert box_text == "Tickets\u00a014:00-14:30"


def test_time_off_the_half_hour_is_bold():
    """A start on :15 or :45 is written in bold; the end on the half hour is not."""
    # Arrange
    # Tickets 14:15-15:00 (blocks 33-35): a box in the rows 14:00 and 14:30.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(33, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 33, 36))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The times are in the bottom cell, the 14:30 row (row FIRST_ROW is the margin row 13:30).
    sheet = workbook["Individual schedules"]
    times_cell = sheet.cell(row=FIRST_ROW + 2, column=FIRST_VOLUNTEER_COLUMN)

    assert str(times_cell.value) == "14:15-15:00"
    assert bold_parts(times_cell) == ["14:15"]


def test_times_on_the_half_hour_are_not_bold():
    """A shift that starts and ends on the half hour has no bold text."""
    # Arrange
    # Tickets 14:00-14:30 (blocks 32-33).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    box_cell = sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN)

    assert bold_parts(box_cell) == []


def test_pushed_box_starts_one_row_lower_with_its_start_in_bold():
    """After a post switch on :45 the next box starts in the row below, its start time bold."""
    # Arrange
    # Tickets 14:00-14:45 (blocks 32-34), then Infobooth 14:45-16:00 (blocks 35-39).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 35):
        demand[("Tickets", block)] = 1
    for block in range(35, 40):
        demand[("Infobooth", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=(make_assignments("Mock Mane", "Tickets", 32, 35)
                                     | make_assignments("Mock Mane", "Infobooth", 35, 40)))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Rows: 13:30 (margin), 14:00 and 14:30 (Tickets), 15:00 and 15:30 (Infobooth, pushed
    # down from the 14:30 row where its first block 14:45 falls).
    sheet = workbook["Individual schedules"]
    post_cell = sheet.cell(row=FIRST_ROW + 3, column=FIRST_VOLUNTEER_COLUMN)
    times_cell = sheet.cell(row=FIRST_ROW + 4, column=FIRST_VOLUNTEER_COLUMN)
    assert str(post_cell.value) == "Infobooth"
    assert str(times_cell.value) == "14:45-16:00"
    assert bold_parts(times_cell) == ["14:45"]


def test_box_has_an_outside_border():
    """The cells of a box have a border on its outside edges and none inside the box."""
    # Arrange
    # Tickets 14:00-15:30 (blocks 32-37): a box of three rows (14:00, 14:30, 15:00).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 38):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 38))

    # The top cell has no bottom border and the bottom cell no top one: inside the box no
    # lines at all, only on its outside edges.
    expected = [set(["top", "left", "right"]),      # 14:00, the top cell
                set(["left", "right"]),             # 14:30, the middle cell
                set(["left", "right", "bottom"])]   # 15:00, the bottom cell

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Row FIRST_ROW is the margin row 13:30, so the box starts one row lower.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 4):
        result.append(border_sides(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_one_row_box_has_a_border_on_all_four_sides():
    """A box of one row has a border at the top, bottom, left and right of its cell."""
    # Arrange
    # Tickets 14:00-14:30 (blocks 32-33): a box of one row (14:00).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 34))

    expected = set(["top", "left", "right", "bottom"])  # all sides, in the order of _border_sides

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = border_sides(sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN))
    assert result == expected


def test_box_pushed_past_the_end_of_its_day_still_gets_its_row():
    """A box pushed into the first row of the next day gets that row, so no shift is hidden."""
    # Arrange
    # Friday night: Tickets 05:00-05:45 (blocks 92-94), then Infobooth 05:45-06:00 (block 95),
    # the last quarter of Friday. Mock Mane works both.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(92, 95):
        demand[("Tickets", block)] = 1
    demand[("Infobooth", 95)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 92, 95)
                        | make_assignments("Mock Mane", "Infobooth", 95, 96))

    # The Tickets box fills the rows 05:00 and 05:30, so the Infobooth box is pushed to the
    # next row: block 96 = Saturday 06:00. Saturday has no demand and the margin stays
    # within Friday, so without the box that row would not be on the tab at all.
    expected = (("Saturday", "06:00"), "Infobooth\u00a005:45-06:00")  # \u00a0: no-break space

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The last row of the tab. The text has bold times (rich text), so compare it as str.
    sheet = workbook["Individual schedules"]
    last_row = sheet.max_row
    result = ((sheet.cell(row=last_row, column=1).value,
               sheet.cell(row=last_row, column=2).value),
              str(sheet.cell(row=last_row, column=FIRST_VOLUNTEER_COLUMN).value))
    assert result == expected


def test_shift_until_the_end_of_the_convention_ends_at_06_00():
    """A shift that runs until the very end of the last day shows "06:00" as its end time."""
    # Arrange
    # Sunday night: Tickets 05:00-06:00 (blocks 284-287), the last hour of the convention.
    # The block after it (288) is outside the convention days.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(284, 288):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 284, 288))

    expected = (("Sunday", "05:30"), "05:00-06:00")

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The last row of the tab (05:30) is the bottom cell of the box: the margin stays within
    # Sunday, so there is no row after it.
    sheet = workbook["Individual schedules"]
    last_row = sheet.max_row
    result = ((sheet.cell(row=last_row, column=1).value,
               sheet.cell(row=last_row, column=2).value),
              str(sheet.cell(row=last_row, column=FIRST_VOLUNTEER_COLUMN).value))
    assert result == expected
