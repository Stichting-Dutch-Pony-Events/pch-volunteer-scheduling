import openpyxl
import pytest
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.errors import WorkbookError
from scheduler.model import LIKE_TO_ATTEND, REALLY_WANT
from scheduler.reading.wishes import read_wishes


# Like the real Wishes tab: the last column holds a formula for the person filling in the
# tab, and is not read.
HEADER = ("Nickname", "Event code", "Level", "Event (lookup)")

# What the template has on every row that is still waiting to be filled in.
LOOKUP_FORMULA = '=IFERROR(VLOOKUP(B2,Events!$A:$B,2,FALSE),"")'


def _wishes_sheet(rows: list[tuple], header: tuple = HEADER) -> Worksheet:
    """A new in-memory sheet called Wishes: the header in row 1, then one row per wish."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active          # a new workbook always has one sheet
    sheet.title = "Wishes"           # so the error messages can name the tab
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    return sheet


def _wish_row(nickname: str | None = "Mock Mane", code: str | None = "OPN",
              level: str | None = "Really", lookup: str | None = None) -> tuple:
    """One row of the Wishes tab, in the order of HEADER. The defaults are a good wish
    (Mock Mane REALLY wants OPN); a test changes only the cell it is about."""
    return (nickname, code, level, lookup)


def test_each_row_gives_a_wish_per_volunteer():
    """Every row becomes {nickname: {event code: level}}, with the level as a number."""
    # Arrange
    rows = []
    rows.append(_wish_row(nickname="Mock Mane", code="OPN", level="Really"))
    rows.append(_wish_row(nickname="Testy Hooves", code="DRW", level="Like"))
    sheet = _wishes_sheet(rows=rows)

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes == {"Mock Mane": {"OPN": REALLY_WANT},
                      "Testy Hooves": {"DRW": LIKE_TO_ATTEND}}


def test_wishes_of_one_volunteer_are_grouped_even_when_the_rows_are_apart():
    """A volunteer's wishes end up under one nickname, whatever rows they are on."""
    # Arrange
    rows = []
    rows.append(_wish_row(nickname="Mock Mane", code="OPN", level="Really"))
    rows.append(_wish_row(nickname="Testy Hooves", code="DRW", level="Like"))
    rows.append(_wish_row(nickname="Mock Mane", code="MUS", level="Like"))
    sheet = _wishes_sheet(rows=rows)

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes == {"Mock Mane": {"OPN": REALLY_WANT,
                                    "MUS": LIKE_TO_ATTEND},
                      "Testy Hooves": {"DRW": LIKE_TO_ATTEND}}


def test_two_volunteers_may_wish_for_the_same_event():
    """The same event code on two rows with different nicknames is fine."""
    # Arrange
    rows = []
    rows.append(_wish_row(nickname="Mock Mane", code="OPN", level="Really"))
    rows.append(_wish_row(nickname="Testy Hooves", code="OPN", level="Like"))
    sheet = _wishes_sheet(rows=rows)

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes == {"Mock Mane": {"OPN": REALLY_WANT}, "Testy Hooves": {"OPN": LIKE_TO_ATTEND}}


@pytest.mark.parametrize("text, expected", [
    ("Really", 2), ("really", 2), ("  REALLY ", 2),
    ("Like", 1), ("like", 1), ("LIKE", 1),
])
def test_level_is_read_ignoring_case_and_spaces(text: str, expected: int):
    """"Really" gives REALLY_WANT (2) and "Like" gives LIKE_TO_ATTEND (1), however typed."""
    # Arrange
    sheet = _wishes_sheet(rows=[_wish_row(level=text)])

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes["Mock Mane"]["OPN"] == expected


def test_lookup_column_and_extra_columns_are_ignored():
    """The Event (lookup) column and any extra column (e.g. Notes) do not end up anywhere."""
    # Arrange
    new_header = HEADER + ("Notes",)
    rows = [_wish_row(lookup=LOOKUP_FORMULA) + ("Opening is really important to Mock Mane",)]
    sheet = _wishes_sheet(rows=rows, header=new_header)

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes == {"Mock Mane": {"OPN": REALLY_WANT}}


def test_empty_rows_are_skipped():
    """A completely empty row between the wishes is no problem."""
    # Arrange
    rows = []
    rows.append(_wish_row(nickname="Mock Mane", code="OPN", level="Really"))
    rows.append(_wish_row(nickname=None, code=None, level=None))
    rows.append(_wish_row(nickname="Testy Hooves", code="DRW", level="Like"))
    sheet = _wishes_sheet(rows=rows)

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes == {"Mock Mane": {"OPN": REALLY_WANT},
                      "Testy Hooves": {"DRW": LIKE_TO_ATTEND}}


def test_row_with_only_the_lookup_formula_is_skipped():
    """A row that only has the formula in the lookup column (a row waiting to be filled in)
    is skipped, like an empty row."""
    # Arrange
    rows = []
    rows.append(_wish_row(nickname="Mock Mane", code="OPN", level="Really"))
    rows.append(_wish_row(nickname=None, code=None, level=None, lookup=LOOKUP_FORMULA))
    rows.append(_wish_row(nickname="Testy Hooves", code="DRW", level="Like"))
    sheet = _wishes_sheet(rows=rows)

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes == {"Mock Mane": {"OPN": REALLY_WANT},
                      "Testy Hooves": {"DRW": LIKE_TO_ATTEND}}


def test_tab_with_only_a_header_gives_an_empty_dict():
    """A convention without wishes (only the header) gives {}, no error."""
    # Arrange
    sheet = _wishes_sheet(rows=[])

    # Act
    wishes = read_wishes(sheet)

    # Assert
    assert wishes == {}


@pytest.mark.parametrize("column", ["Nickname", "Event code", "Level"])
def test_missing_column_raises_workbook_error(column: str):
    """A missing Nickname, Event code or Level column is an error naming it."""
    # Arrange
    new_headers = []
    for header_text in HEADER:
        if header_text == column:
            new_headers.append(None)
        else:
            new_headers.append(header_text)

    sheet = _wishes_sheet(rows=[_wish_row()], header=tuple(new_headers))

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match=f"Wishes.*{column}"):
        read_wishes(sheet)


def test_row_with_values_but_no_nickname_raises_workbook_error():
    """A row that has an event code and a level but no nickname is an error naming the row."""
    # Arrange
    sheet = _wishes_sheet(rows=[_wish_row(nickname=None)])

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Wishes, row 2.*Nickname"):
        read_wishes(sheet)


def test_row_with_a_nickname_but_no_event_code_raises_workbook_error():
    """A wish without an event code is an error naming the row and the nickname."""
    # Arrange
    sheet = _wishes_sheet(rows=[_wish_row(code=None)])

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Wishes, row 2 \(Mock Mane\).*Event code"):
        read_wishes(sheet)


@pytest.mark.parametrize("level", ["", "Maybe", "Reallyy", "1", "Really, Like"])
def test_invalid_level_raises_workbook_error(level: str):
    """A level that is not Really or Like (also an empty one) is an error naming the level."""
    # Arrange
    sheet = _wishes_sheet(rows=[_wish_row(level=level)])

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match=r"Wishes, row 2 \(Mock Mane\).*Level"):
        read_wishes(sheet)


@pytest.mark.parametrize("second_level", ["Really", "Like"])
def test_same_nickname_and_code_twice_raises_workbook_error(second_level: str):
    """The same wish twice is an error naming the second row, the nickname and the code,
    also when the second row has a different level."""
    # Arrange
    rows = []
    rows.append(_wish_row())
    rows.append(_wish_row(level=second_level))
    sheet = _wishes_sheet(rows)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Wishes, row 3.*Mock Mane.*OPN"):
        read_wishes(sheet)
