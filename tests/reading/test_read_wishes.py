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
    # Idea: two rows, e.g. Mock Mane Really wants OPN, Testy Hooves would Like DRW

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: wishes == {"Mock Mane": {"OPN": 2}, "Testy Hooves": {"DRW": 1}}
    pytest.skip("not written yet")


def test_wishes_of_one_volunteer_are_grouped_even_when_the_rows_are_apart():
    """A volunteer's wishes end up under one nickname, whatever rows they are on."""
    # Arrange
    # Idea: Mock Mane OPN, Testy Hooves DRW, Mock Mane MUS (the third row is not next to
    # the first)

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: wishes["Mock Mane"] == {"OPN": 2, "MUS": 1} (choose the levels), two volunteers
    pytest.skip("not written yet")


def test_two_volunteers_may_wish_for_the_same_event():
    """The same event code on two rows with different nicknames is fine."""
    # Arrange
    # Idea: Mock Mane and Testy Hooves, both OPN

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: both nicknames have OPN
    pytest.skip("not written yet")


@pytest.mark.parametrize("text, expected", [
    ("Really", 2), ("really", 2), ("  REALLY ", 2),
    ("Like", 1), ("like", 1), ("LIKE", 1),
])
def test_level_is_read_ignoring_case_and_spaces(text: str, expected: int):
    """"Really" gives REALLY_WANT (2) and "Like" gives LIKE_TO_ATTEND (1), however typed."""
    # Arrange
    # Idea: one wish with this level text

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: the level is expected (and it equals REALLY_WANT or LIKE_TO_ATTEND, which are
    # already pinned to 2 and 1 in test_model.py)
    pytest.skip("not written yet")


def test_lookup_column_and_extra_columns_are_ignored():
    """The Event (lookup) column and any extra column (e.g. Notes) do not end up anywhere."""
    # Arrange
    # Idea: header + ("Notes",), a wish with the LOOKUP_FORMULA in the lookup column and a
    # note in the extra column

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: the wish is read as usual
    pytest.skip("not written yet")


def test_empty_rows_are_skipped():
    """A completely empty row between the wishes is no problem."""
    # Arrange
    # Idea: wish, a row of Nones, wish

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: both wishes are there
    pytest.skip("not written yet")


def test_row_with_only_the_lookup_formula_is_skipped():
    """A row that only has the formula in the lookup column (a row waiting to be filled in)
    is skipped, like an empty row."""
    # Arrange
    # Idea: wish, then (None, None, None, LOOKUP_FORMULA), then wish

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: both wishes are there, no error
    pytest.skip("not written yet")


def test_tab_with_only_a_header_gives_an_empty_dict():
    """A convention without wishes (only the header) gives {}, no error."""
    # Arrange
    # Idea: _wishes_sheet([])

    # Act
    # Idea: wishes = read_wishes(sheet)

    # Assert
    # Idea: wishes == {}
    pytest.skip("not written yet")


@pytest.mark.parametrize("column", ["Nickname", "Event code", "Level"])
def test_missing_column_raises_workbook_error(column: str):
    """A missing Nickname, Event code or Level column is an error naming it."""
    # Arrange
    # Idea: header with that column set to None (like test_read_events does)

    # Act
    # Idea: pytest.raises(WorkbookError, match=f"Wishes.*{column}")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


def test_row_with_values_but_no_nickname_raises_workbook_error():
    """A row that has an event code and a level but no nickname is an error naming the row."""
    # Arrange
    # Idea: _wish_row(nickname=None)

    # Act
    # Idea: pytest.raises(WorkbookError, match="Wishes, row 2.*nickname")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


def test_row_with_a_nickname_but_no_event_code_raises_workbook_error():
    """A wish without an event code is an error naming the row and the nickname."""
    # Arrange
    # Idea: _wish_row(code=None)

    # Act
    # Idea: pytest.raises(WorkbookError, match=r"Wishes, row 2 \(Mock Mane\).*event code")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


@pytest.mark.parametrize("level", ["", "Maybe", "Reallyy", "1", "Really, Like"])
def test_invalid_level_raises_workbook_error(level: str):
    """A level that is not Really or Like (also an empty one) is an error naming the level."""
    # Arrange
    # Idea: _wish_row(level=level)

    # Act
    # Idea: pytest.raises(WorkbookError, match=r"Wishes, row 2 \(Mock Mane\).*Level")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")


@pytest.mark.parametrize("second_level", ["Really", "Like"])
def test_same_nickname_and_code_twice_raises_workbook_error(second_level: str):
    """The same wish twice is an error naming the second row, the nickname and the code,
    also when the second row has a different level."""
    # Arrange
    # Idea: two rows, Mock Mane OPN Really, then Mock Mane OPN with second_level

    # Act
    # Idea: pytest.raises(WorkbookError, match="Wishes, row 3.*Mock Mane.*OPN")

    # Assert
    # (the match in the Act does the checking)
    pytest.skip("not written yet")
