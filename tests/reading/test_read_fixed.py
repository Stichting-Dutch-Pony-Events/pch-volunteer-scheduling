from datetime import time

import openpyxl
import pytest
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.errors import WorkbookError
from scheduler.model import FixedShift, Settings
from scheduler.reading.fixed import read_fixed


# The blocks depend on the days, so the tests pass them explicitly instead of relying on
# the defaults in model.py. Friday 14:00 = block 32, Saturday 10:00 = block 112,
# Saturday 23:00 = block 164, Saturday 02:00 (the night) = block 176, the end of
# Saturday = block 192.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

# Like the Fixed tab of the template.
HEADER = ("Nickname", "Post", "Day", "Start", "End", "Notes")


def _fixed_sheet(rows: list[tuple], header: tuple = HEADER) -> Worksheet:
    """A new in-memory sheet called Fixed: the header in row 1, then one row per shift."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active          # a new workbook always has one sheet
    sheet.title = "Fixed"            # so the error messages can name the tab
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    return sheet


def _fixed_row(nickname: str | None = "Mock Mane", post: str | None = "Tickets",
               day: str | None = "Friday", start: str | time | None = "14:00",
               end: str | time | None = "15:00", notes: str | None = None) -> tuple:
    """One row of the Fixed tab, in the order of HEADER. The defaults are a good shift
    (Mock Mane, Tickets, Friday 14:00-15:00, blocks 32 to 36); a test changes only the cell
    it is about."""
    return (nickname, post, day, start, end, notes)


# --- Reading ------------------------------------------------------------------------------

def test_each_row_gives_a_fixed_shift_in_the_order_of_the_sheet():
    """Every row becomes a FixedShift with its nickname, post and blocks, in sheet order."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_shift_past_midnight_stays_under_its_day():
    """Saturday 23:00-02:00 is block 164 up to block 176, all under Saturday."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_end_at_six_means_the_end_of_the_convention_day():
    """An End of 06:00 means up to the end of the convention day (block 192 for Saturday)."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_start_and_end_may_be_text_or_excel_times():
    """Start and End typed as Excel times (datetime.time) give the same blocks as text."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_tab_with_only_a_header_gives_an_empty_list():
    """A Fixed tab without shifts gives []."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_empty_rows_are_skipped():
    """Completely empty rows between and after the shifts are skipped."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_notes_and_extra_columns_are_ignored():
    """The Notes column and any other extra column are not read."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# --- Errors -------------------------------------------------------------------------------

@pytest.mark.parametrize("column", ["Nickname", "Post", "Day", "Start", "End"])
def test_missing_column_raises_workbook_error(column: str):
    """A Fixed tab without one of the columns it reads raises WorkbookError naming it."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_row_with_values_but_no_nickname_raises_workbook_error():
    """A row with a post or times but no nickname raises WorkbookError naming the row."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_row_without_a_post_raises_workbook_error():
    """A row with a nickname but no post raises WorkbookError naming the row and nickname."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


@pytest.mark.parametrize("column", ["Day", "Start", "End"])
def test_empty_day_start_or_end_raises_workbook_error(column: str):
    """A row with an empty Day, Start or End raises WorkbookError naming row and nickname."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_unknown_day_raises_workbook_error():
    """A Day that is not in the Days setting (e.g. "Fryday") raises WorkbookError."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


@pytest.mark.parametrize("start, end", [("25:00", "15:00"),
                                        ("8 o'clock", "15:00"),
                                        ("14:10", "15:00"),
                                        ("14:00", "15:05")])
def test_invalid_time_raises_workbook_error(start: str, end: str):
    """A Start or End that is not a time on the 15-minute grid raises WorkbookError."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


@pytest.mark.parametrize("start, end", [("14:00", "14:00"),
                                        ("15:00", "14:00")])
def test_end_not_after_start_raises_workbook_error(start: str, end: str):
    """An End equal to or before the Start (an empty or reversed shift) raises WorkbookError."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
