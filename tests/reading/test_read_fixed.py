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
    rows = [_fixed_row(),
            _fixed_row(nickname="Testy Hooves", post="Infobooth", day="Saturday",
                       start="10:00", end="12:00")]
    sheet = _fixed_sheet(rows)

    # Act
    fixed_shifts = read_fixed(sheet, RULES)

    # Assert
    assert fixed_shifts == [FixedShift(volunteer_name="Mock Mane", post="Tickets",
                                       first_block=32, block_after_last=36),
                            FixedShift(volunteer_name="Testy Hooves", post="Infobooth",
                                       first_block=112, block_after_last=120)]


def test_shift_past_midnight_stays_under_its_day():
    """Saturday 23:00-02:00 is block 164 up to block 176, all under Saturday."""
    # Arrange
    rows = [_fixed_row(day="Saturday", start="23:00", end="02:00")]
    sheet = _fixed_sheet(rows)

    # Act
    fixed_shifts = read_fixed(sheet, RULES)

    # Assert
    assert fixed_shifts[0].first_block == 164
    assert fixed_shifts[0].block_after_last == 176


def test_end_at_six_means_the_end_of_the_convention_day():
    """An End of 06:00 means up to the end of the convention day (block 192 for Saturday)."""
    # Arrange
    rows = [_fixed_row(day="Saturday", start="23:00", end="06:00")]
    sheet = _fixed_sheet(rows)

    # Act
    fixed_shifts = read_fixed(sheet, RULES)

    # Assert
    assert fixed_shifts[0].first_block == 164
    assert fixed_shifts[0].block_after_last == 192   # Sunday 06:00, not Saturday 06:00 (96)


def test_start_and_end_may_be_text_or_excel_times():
    """Start and End typed as Excel times (datetime.time) give the same blocks as text."""
    # Arrange
    rows = [_fixed_row(nickname="Mock Mane", start="14:00", end="15:00"),
            _fixed_row(nickname="Testy Hooves", start=time(14, 0), end=time(15, 0))]
    sheet = _fixed_sheet(rows)

    # Act
    fixed_shifts = read_fixed(sheet, RULES)

    # Assert
    for fixed_shift in fixed_shifts:
        assert fixed_shift.first_block == 32
        assert fixed_shift.block_after_last == 36


def test_tab_with_only_a_header_gives_an_empty_list():
    """A Fixed tab without shifts gives []."""
    # Arrange
    sheet = _fixed_sheet([])

    # Act
    fixed_shifts = read_fixed(sheet, RULES)

    # Assert
    assert fixed_shifts == []


def test_empty_rows_are_skipped():
    """Completely empty rows between and after the shifts are skipped."""
    # Arrange
    rows = [_fixed_row(nickname="Mock Mane"),
            (None, None, None, None, None, None),
            _fixed_row(nickname="Testy Hooves"),
            (None, None, None, None, None, None)]
    sheet = _fixed_sheet(rows)

    # Act
    fixed_shifts = read_fixed(sheet, RULES)

    # Assert
    names = []
    for fixed_shift in fixed_shifts:
        names.append(fixed_shift.volunteer_name)

    assert names == ["Mock Mane", "Testy Hooves"]


def test_notes_and_extra_columns_are_ignored():
    """The Notes column and any other extra column are not read."""
    # Arrange
    header = HEADER + ("Agreed by",)
    rows = [_fixed_row(notes="Asked for this shift") + ("the volunteer manager",)]
    sheet = _fixed_sheet(rows, header=header)

    # Act
    fixed_shifts = read_fixed(sheet, RULES)

    # Assert
    # FixedShift is a dataclass, so == compares every field: nothing of the ignored cells
    # is in it.
    assert fixed_shifts == [FixedShift(volunteer_name="Mock Mane", post="Tickets",
                                       first_block=32, block_after_last=36)]


# --- Errors -------------------------------------------------------------------------------

@pytest.mark.parametrize("column", ["Nickname", "Post", "Day", "Start", "End"])
def test_missing_column_raises_workbook_error(column: str):
    """A Fixed tab without one of the columns it reads raises WorkbookError naming it."""
    # Arrange
    new_header = []
    for header_column in HEADER:
        if header_column == column:
            new_header.append(None)
        else:
            new_header.append(header_column)

    sheet = _fixed_sheet([_fixed_row()], header=tuple(new_header))

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=f"Fixed.*{column}"):
        read_fixed(sheet, RULES)


def test_row_with_values_but_no_nickname_raises_workbook_error():
    """A row with a post or times but no nickname raises WorkbookError naming the row."""
    # Arrange
    rows = [_fixed_row(),
            _fixed_row(nickname=None)]
    sheet = _fixed_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Fixed, row 3.*nickname"):
        read_fixed(sheet, RULES)


def test_row_without_a_post_raises_workbook_error():
    """A row with a nickname but no post raises WorkbookError naming the row and nickname."""
    # Arrange
    rows = [_fixed_row(),
            _fixed_row(nickname="Testy Hooves", post=None)]
    sheet = _fixed_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Fixed, row 3 \(Testy Hooves\).*post"):
        read_fixed(sheet, RULES)


@pytest.mark.parametrize("column", ["Day", "Start", "End"])
def test_empty_day_start_or_end_raises_workbook_error(column: str):
    """A row with an empty Day, Start or End raises WorkbookError naming row and nickname."""
    # Arrange
    if column == "Day":
        bad_row = _fixed_row(nickname="Testy Hooves", day=None)
    elif column == "Start":
        bad_row = _fixed_row(nickname="Testy Hooves", start=None)
    else:
        bad_row = _fixed_row(nickname="Testy Hooves", end=None)

    sheet = _fixed_sheet([_fixed_row(), bad_row])

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Fixed, row 3 \(Testy Hooves\)"):
        read_fixed(sheet, RULES)


def test_unknown_day_raises_workbook_error():
    """A Day that is not in the Days setting (e.g. "Fryday") raises WorkbookError."""
    # Arrange
    rows = [_fixed_row(day="Fryday")]
    sheet = _fixed_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Fixed, row 2 \(Mock Mane\).*Fryday"):
        read_fixed(sheet, RULES)


@pytest.mark.parametrize("start, end", [("25:00", "15:00"),
                                        ("8 o'clock", "15:00"),
                                        ("14:10", "15:00"),
                                        ("14:00", "15:05")])
def test_invalid_time_raises_workbook_error(start: str, end: str):
    """A Start or End that is not a time on the 15-minute grid raises WorkbookError."""
    # Arrange
    rows = [_fixed_row(start=start, end=end)]
    sheet = _fixed_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Fixed, row 2 \(Mock Mane\)"):
        read_fixed(sheet, RULES)


@pytest.mark.parametrize("start, end", [("14:00", "14:00"),
                                        ("15:00", "14:00")])
def test_end_not_after_start_raises_workbook_error(start: str, end: str):
    """An End equal to or before the Start (an empty or reversed shift) raises WorkbookError."""
    # Arrange
    rows = [_fixed_row(start=start, end=end)]
    sheet = _fixed_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Fixed, row 2 \(Mock Mane\)"):
        read_fixed(sheet, RULES)
