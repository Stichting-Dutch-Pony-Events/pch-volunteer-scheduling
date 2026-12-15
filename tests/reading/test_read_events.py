from datetime import time

import openpyxl
import pytest
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.errors import WorkbookError
from scheduler.model import Event, Settings
from scheduler.reading.events import read_events


# The blocks depend on the days, so the tests pass them explicitly instead of relying on
# the defaults in model.py. Friday 15:00 = block 36, Saturday 10:30 = block 114,
# Saturday 22:00 = block 160, Saturday 02:00 (the night) = block 176.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

# Like the real Events tab: Name in 2026 sheet is not read.
HEADER = ("Code", "Name in form", "Name in 2026 sheet", "Room", "Day", "Start", "End")

GOOD_ROWS = [
    ["OPN", "Opening ceremony", None, "Mane Hall", "Friday", "15:00", "16:00"],
    ["DRW", "Drawing workshop", None, "Workshop", "Saturday", "10:30", "11:30"],
    ["MUS", "Music night", None, "Mane Hall", "Saturday", "22:00", "02:00"]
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


def _event_row(code: str | None = "OPN", name: str | None = "Opening ceremony",
               room: str | None = "Mane Hall", day: str | None = "Friday",
               start: str | time | None = "15:00", end: str | time | None = "16:00",
               name_in_2026_sheet: str | None = None) -> tuple:
    """One row of the Events tab, in the order of HEADER. The defaults are a good event
    (Friday 15:00-16:00, blocks 36 to 40); a test changes only the cell it is about."""
    return (code, name, name_in_2026_sheet, room, day, start, end)


def test_each_row_gives_an_event_in_the_order_of_the_sheet():
    """Every row becomes an Event with its code, name, room and blocks, in sheet order."""
    # Arrange
    sheet = _events_sheet(rows=GOOD_ROWS)

    # Act
    events = read_events(sheet=sheet, settings=RULES)

    # Assert
    assert events[0].code == "OPN"
    assert events[1].code == "DRW"
    assert events[2].code == "MUS"

    assert events[0].name == "Opening ceremony"
    assert events[0].room == "Mane Hall"
    assert events[0].first_block == 36
    assert events[0].block_after_last == 40

    assert events[1].name == "Drawing workshop"
    assert events[1].room == "Workshop"
    assert events[1].first_block == 114
    assert events[1].block_after_last == 118

    assert events[2].name == "Music night"
    assert events[2].room == "Mane Hall"
    assert events[2].first_block == 160
    assert events[2].block_after_last == 176


def test_day_start_and_end_become_blocks():
    """Saturday 10:30-11:30 is block 114 up to (not including) block 118."""
    # Arrange
    rows = [GOOD_ROWS[1]]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    assert events[0].first_block == 114
    assert events[0].block_after_last == 118


def test_event_past_midnight_stays_under_its_day():
    """Saturday 22:00-02:00 runs from block 160 to block 176, the night after Saturday."""
    # Arrange
    rows = [GOOD_ROWS[2]]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    assert events[0].first_block == 160
    assert events[0].block_after_last == 176


def test_end_at_six_means_the_end_of_the_convention_day():
    """An event on Saturday from 22:00 to 06:00 ends at the end of Saturday's night."""
    # Arrange
    rows = [_event_row(day="Saturday", start="22:00", end="06:00")]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    assert events[0].first_block == 160
    assert events[0].block_after_last == 192    # Sunday 06:00, not Saturday 06:00 (block 96)


def test_start_and_end_may_be_text_or_excel_times():
    """A time typed as text ("15:00") and a real Excel time (time(15, 0)) give the same blocks."""
    # Arrange
    rows = [_event_row(code="TXT", start="15:00", end="16:00"),
            _event_row(code="XLS", start=time(15, 0), end=time(16, 0))]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    for event in events:
        assert event.first_block == 36
        assert event.block_after_last == 40


def test_empty_room_gives_an_empty_string():
    """An event without a room gets room "" (not given)."""
    # Arrange
    rows = [_event_row(room=None)]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    assert events[0].room == ""


def test_two_events_may_have_the_same_name():
    """Names do not have to be unique (only the codes do): two events with one name are fine."""
    # Arrange
    rows = [_event_row(code="DR1", name="Drawing workshop", day="Friday"),
            _event_row(code="DR2", name="Drawing workshop", day="Saturday")]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    assert len(events) == 2
    assert events[0].name == "Drawing workshop"
    assert events[1].name == "Drawing workshop"


def test_name_in_2026_sheet_and_extra_columns_are_ignored():
    """Name in 2026 sheet and any extra column (e.g. Notes) do not end up anywhere."""
    # Arrange
    header = HEADER + ("Notes",)
    rows = [_event_row(name_in_2026_sheet="OPENING") + ("bring the banner",),
            _event_row(code="DRW", name_in_2026_sheet=None) + (None,)]
    sheet = _events_sheet(rows, header=header)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    # Event is a dataclass, so == compares every field: nothing of the ignored cells is in it.
    assert events[0] == Event(code="OPN", name="Opening ceremony", first_block=36,
                              block_after_last=40, room="Mane Hall")
    assert len(events) == 2


def test_empty_rows_are_skipped():
    """A completely empty row between the events is no problem."""
    # Arrange
    rows = [_event_row(code="OPN"),
            (None, None, None, None, None, None, None),
            _event_row(code="DRW")]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    codes = []
    for event in events:
        codes.append(event.code)

    assert codes == ["OPN", "DRW"]


def test_tab_with_only_a_header_gives_an_empty_list():
    """A convention without events (only the header) gives [], no error."""
    # Arrange
    sheet = _events_sheet([])

    # Act
    events = read_events(sheet, RULES)

    # Assert
    assert events == []


@pytest.mark.parametrize("column", ["Code", "Name in form", "Room", "Day", "Start", "End"])
def test_missing_column_raises_workbook_error(column: str):
    """A missing Code, Name in form, Room, Day, Start or End column is an error naming it."""
    # Arrange
    new_headers = []
    for header_column in HEADER:
        if header_column == column:
            new_headers.append(None)
        else:
            new_headers.append(header_column)

    rows = [_event_row()]
    sheet = _events_sheet(rows, header=tuple(new_headers))

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=f"Events.*{column}"):
        read_events(sheet, RULES)


def test_row_with_values_but_no_code_raises_workbook_error():
    """A row that has a day and times but no code is an error naming the row."""
    # Arrange
    rows = [_event_row(code=None)]
    sheet = _events_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Events, row 2.*code"):
        read_events(sheet, RULES)


# One reason per case. A code is at least three characters: capital letters A-Z and
# digits, the first one a letter.
INVALID_CODES = [
    "OP",      # too short
    "opn",     # small letters
    "Opn",     # mixed case
    "1PN",     # starts with a digit
    "O N",     # a space inside
    "OP-",     # a symbol
    "\u00c9PN",  # a capital letter outside A-Z (E with an accent)
]


@pytest.mark.parametrize("code", INVALID_CODES)
def test_code_that_is_not_capitals_and_digits_raises_workbook_error(code: str):
    """A code must be at least 3 capital letters and digits, the first one a letter."""
    # Arrange
    rows = [_event_row(code=code)]
    sheet = _events_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Events, row 2.*code"):
        read_events(sheet, RULES)


@pytest.mark.parametrize("code", ["OP1", "O12", "OPEN", "WS12A"])
def test_code_may_be_longer_and_have_digits_after_the_first_letter(code: str):
    """A code may be longer than three characters and have digits, if it starts with a letter."""
    # Arrange
    rows = [_event_row(code=code)]
    sheet = _events_sheet(rows)

    # Act
    events = read_events(sheet, RULES)

    # Assert
    assert events[0].code == code


def test_event_without_a_name_raises_workbook_error():
    """A row with a code but no name in the form is an error naming the row and the code."""
    # Arrange
    rows = [_event_row(code="OPN", name=None)]
    sheet = _events_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Events, row 2 \(OPN\).*name"):
        read_events(sheet, RULES)


def test_same_code_twice_raises_workbook_error():
    """Two events with the same code is an error naming the code and the second row."""
    # Arrange
    rows = [_event_row(code="OPN", day="Friday"),
            _event_row(code="OPN", day="Saturday")]
    sheet = _events_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Events, row 3.*OPN"):
        read_events(sheet, RULES)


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
    rows = [_event_row(day=day, start=start, end=end)]
    sheet = _events_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Events, row 2"):
        read_events(sheet, RULES)


def test_error_names_the_tab_the_row_and_the_event_code():
    """A time error starts with the tab, the row and the code: Events, row 3 (DRW)."""
    # Arrange
    rows = [_event_row(code="OPN"),
            _event_row(code="DRW", start="16:00", end="15:00")]   # the end is before the start
    sheet = _events_sheet(rows)

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Events, row 3 \(DRW\)"):
        read_events(sheet, RULES)
