from datetime import time

import openpyxl
import pytest
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.errors import WorkbookError
from scheduler.model import Settings
from scheduler.reading.events import read_events


# The blocks depend on the days, so the tests pass them explicitly instead of relying on
# the defaults in model.py. Friday 15:00 = block 36, Saturday 10:30 = block 114,
# Saturday 22:00 = block 160, Saturday 02:00 (the night) = block 176.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

# Like the real Events tab: Name in 2026 sheet is not read.
HEADER = ("Code", "Name in form", "Name in 2026 sheet", "Room", "Day", "Start", "End")

GOOD_ROWS = [
    ["OPN", "Opening Ceremony", None, "Mane Hall", "Saturday", "10:30", "11:30"]
]


def _events_sheet(rows: list[tuple], header: tuple = HEADER) -> Worksheet:
    """A new in-memory sheet called Events: the header in row 1, then one row per event."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active          # a new workbook always has one sheet
    sheet.title = "Events"           # so the error messages can name the tab
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    return sheet


def test_each_row_gives_an_event_in_the_order_of_the_sheet():
    """Every row becomes an Event with its code, name, room and blocks, in sheet order."""
    # Arrange
    # Idea: two events with every column filled in (e.g. OPN on Friday and DRW on Saturday)
    row = ["OPN", "Opening Ceremony"]

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: compare the codes in order, then every field of one event
    pytest.skip("not written yet")


def test_day_start_and_end_become_blocks():
    """Saturday 10:30-11:30 is block 114 up to (not including) block 118."""
    # Arrange
    # Idea: one event, Saturday, "10:30", "11:30"

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: first_block == 114 and block_after_last == 118
    pytest.skip("not written yet")


def test_event_past_midnight_stays_under_its_day():
    """Saturday 22:00-02:00 runs from block 160 to block 176, the night after Saturday."""
    # Arrange
    # Idea: one event, Saturday, "22:00", "02:00"

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: first_block == 160 and block_after_last == 176
    pytest.skip("not written yet")


def test_end_at_six_means_the_end_of_the_convention_day():
    """An event on Saturday from 22:00 to 06:00 ends at the end of Saturday's night."""
    # Arrange
    # Idea: one event, Saturday, "22:00", "06:00"; the end is block 192 (Sunday 06:00), not 96

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: first_block == 160 and block_after_last == 192
    pytest.skip("not written yet")


def test_start_and_end_may_be_text_or_excel_times():
    """A time typed as text ("15:00") and a real Excel time (time(15, 0)) give the same blocks."""
    # Arrange
    # Idea: two events with the same times, one with strings and one with datetime.time
    # (like test_read_demand does)

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: both events have the same first_block and block_after_last
    pytest.skip("not written yet")


def test_empty_room_gives_an_empty_string():
    """An event without a room gets room "" (not given)."""
    # Arrange
    # Idea: one event with None in the Room cell

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: events[0].room == ""
    pytest.skip("not written yet")


def test_two_events_may_have_the_same_name():
    """Names do not have to be unique (only the codes do): two events with one name are fine."""
    # Arrange
    # Idea: two events with different codes, the same name (e.g. a workshop that runs twice)

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: both events are read, with the same name
    pytest.skip("not written yet")


def test_name_in_2026_sheet_and_extra_columns_are_ignored():
    """Name in 2026 sheet and any extra column (e.g. Notes) do not end up anywhere."""
    # Arrange
    # Idea: fill Name in 2026 sheet and an extra Notes column with odd text (header and
    # rows get one more column), and leave Name in 2026 sheet empty in a second event

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: the event is read as usual
    pytest.skip("not written yet")


def test_empty_rows_are_skipped():
    """A completely empty row between the events is no problem."""
    # Arrange
    # Idea: event, a row of Nones, event

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: two events, the codes in order
    pytest.skip("not written yet")


def test_tab_with_only_a_header_gives_an_empty_list():
    """A convention without events (only the header) gives [], no error."""
    # Arrange
    # Idea: _events_sheet([])

    # Act
    # Idea: events = read_events(sheet, RULES)

    # Assert
    # Idea: events == []
    pytest.skip("not written yet")


@pytest.mark.parametrize("column", ["Code", "Name in form", "Room", "Day", "Start", "End"])
def test_missing_column_raises_workbook_error(column: str):
    """A missing Code, Name in form, Room, Day, Start or End column is an error naming it."""
    # Arrange
    # Idea: header with that column set to None (like test_read_teams does)

    # Act
    # Idea: pytest.raises(WorkbookError, match=column)

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


def test_row_with_values_but_no_code_raises_workbook_error():
    """A row that has a day and times but no code is an error naming the row."""
    # Arrange
    # Idea: one row with None as code, the rest filled in

    # Act
    # Idea: pytest.raises(WorkbookError, match="row 2")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


def test_event_without_a_name_raises_workbook_error():
    """A row with a code but no name in the form is an error naming the row and the code."""
    # Arrange
    # Idea: one event with None in the Name in form cell

    # Act
    # Idea: pytest.raises(WorkbookError, match="row 2.*OPN")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


def test_same_code_twice_raises_workbook_error():
    """Two events with the same code is an error naming the code and the second row."""
    # Arrange
    # Idea: two rows with code "OPN"

    # Act
    # Idea: pytest.raises(WorkbookError, match="row 3.*OPN")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


# One reason per case: (day, start, end). Day "Monday" is not one of the three days.
INVALID_DAYS_AND_TIMES = [
    ("Monday", "15:00", "16:00"),      # unknown day
    ("", "15:00", "16:00"),            # no day
    ("Friday", "3 o'clock", "16:00"),  # start is not HH:MM
    ("Friday", "25:00", "16:00"),      # start is not a time of day
    ("Friday", "15:10", "16:00"),      # start is off the 15-minute grid
    ("Friday", "", "16:00"),           # no start
    ("Friday", "15:00", ""),           # no end
    ("Friday", "15:00-16:00", "17:00"),  # a range typed in the Start cell
    ("Friday", "16:00", "15:00"),      # end before start
    ("Friday", "15:00", "15:00"),      # end equal to start
]


@pytest.mark.parametrize("day, start, end", INVALID_DAYS_AND_TIMES)
def test_invalid_day_or_time_raises_workbook_error(day: str, start: str, end: str):
    """An unknown day, an invalid or missing time, or an end not after the start is an error."""
    # Arrange
    # Idea: one event row with this day, start and end

    # Act
    # Idea: pytest.raises(WorkbookError)

    # Assert
    # (the raises in the Act does the checking)
    pytest.skip("not written yet")


def test_error_names_the_tab_the_row_and_the_event_code():
    """A time error starts with the tab, the row and the code: Events, row 3 (DRW)."""
    # Arrange
    # Idea: a good first event and a bad second one (row 3)

    # Act
    # Idea: pytest.raises(WorkbookError, match="Events, row 3 \\(DRW\\)")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")
