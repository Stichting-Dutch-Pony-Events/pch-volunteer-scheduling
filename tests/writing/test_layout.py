"""Tests of the layout helpers shared by the output tabs (no workbook needed)."""
import openpyxl
import pytest
from openpyxl.cell.cell import Cell
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Border, Side
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.writing.layout import add_day_lines, column_width, fit_column_width


# Column widths for column_width (it has no defaults; concrete numbers here, not the
# constants of a sheet).
MIN_WIDTH = 12
MAX_WIDTH = 25
PADDING = 2


# column_width: the width of a column from the texts in it. Every call passes
# minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING (12, 25, 2) explicitly.

def test_column_is_as_wide_as_its_longest_text_plus_padding():
    """The longest text "Event setup - Panel" (19 characters) gives a width of 21."""
    # Arrange
    texts = ["Mock Mane", "Event setup - Panel", "08:00-10:00"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 21


def test_column_is_never_narrower_than_the_minimum():
    """Only a short text ("Pip") still gives the minimum width of 12."""
    # Arrange
    texts = ["Pip"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 12


def test_column_is_never_wider_than_the_maximum():
    """A text of 40 characters gives the maximum width of 25."""
    # Arrange
    texts = ["Event setup - Workshop room and balcony"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 25


def test_column_without_any_text_gets_the_minimum():
    """No texts at all (an empty list) give the minimum width of 12."""
    # Arrange
    texts = []

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 12


# column_width with other values than the usual 12, 25 and 2: each test changes one of them
# and passes the other two as usual (MIN_WIDTH, MAX_WIDTH, PADDING). These catch a
# column_width that ignores its parameters and uses the sheet's constants itself.

def test_column_width_uses_the_given_padding():
    """With padding 4 the longest text "Event setup - Panel" (19) gives a width of 23."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=4)

    # Assert
    assert width == 23


def test_column_width_uses_the_given_minimum():
    """With minimum 15 a short text ("Pip") gives a width of 15."""
    # Arrange
    texts = ["Pip"]

    # Act
    width = column_width(texts=texts, minimum=15, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 15


def test_column_width_uses_the_given_maximum():
    """With maximum 20 the text "Event setup - Panel" (19 + 2 = 21) gives a width of 20."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=20, padding=PADDING)

    # Assert
    assert width == 20


# column_width with invalid widths: a ValueError, so a mistake in a sheet's constants shows
# up at once instead of as a strange column.

@pytest.mark.parametrize("minimum, maximum, padding, match", [
    (-1, 25, 2, r"minimum \(-1\)"),    # negative minimum
    (12, -1, 2, r"maximum \(-1\)"),    # negative maximum
    (12, 25, -1, r"padding \(-1\)"),   # negative padding
])
def test_column_width_with_a_negative_width_raises_value_error(minimum: int, maximum: int,
                                                               padding: int, match: str):
    """A negative minimum, maximum or padding raises ValueError."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(ValueError, match=match):
        column_width(texts=texts, minimum=minimum, maximum=maximum, padding=padding)


def test_column_width_with_a_maximum_below_the_minimum_raises_value_error():
    """A maximum of 10 with a minimum of 12 raises ValueError."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(ValueError, match="maximum.*minimum"):
        column_width(texts=texts, minimum=12, maximum=10, padding=PADDING)


def test_column_width_with_padding_above_the_maximum_gives_the_maximum():
    """Padding 30 with a maximum of 25 is no error: the width is the maximum, 25."""
    # Arrange
    texts = ["Pip"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=30)

    # Assert
    assert width == 25


# fit_column_width: sets a column's width on a sheet from the texts in it (via column_width).
# Each test builds a small sheet in memory with openpyxl.Workbook() and reads the result with
# sheet.column_dimensions["A"].width. Every call passes MIN_WIDTH, MAX_WIDTH, PADDING.

@pytest.mark.parametrize("texts", [
    ["Event setup - Panel", "Pip", "Mock Mane"],    # longest text in the header (row 1)
    ["Pip", "Mock Mane", "Event setup - Panel"],    # longest text in the last row (row 3)
], ids=["longest_in_the_header", "longest_in_the_last_row"])
def test_fitted_column_counts_every_row_including_the_header(texts: list[str]):
    """The longest text may be in the header or further down: both count."""
    # Arrange
    # One text per row in column A, from row 1 on. The longest, "Event setup - Panel" (19
    # characters), gives 19 + 2 = 21 wherever it is: a fit that skips the header or the last
    # row would give 11 (Mock Mane, 9 + 2), so the minimum of 12.
    sheet = openpyxl.Workbook().active
    for row, text in enumerate(texts, start=1):    # row 1 gets texts[0], row 2 texts[1], ...
        sheet.cell(row=row, column=1, value=text)

    # Act
    fit_column_width(sheet, column=1, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    width = sheet.column_dimensions["A"].width
    assert width == 21


@pytest.mark.parametrize("empty", ["", None], ids=["empty_string", "none"])
def test_fitted_column_does_not_count_empty_cells_as_text(empty: str | None):
    """A column with only empty cells gets just the padding: an empty cell is no text."""
    # Arrange
    # Column B holds only an empty cell, between two columns with long texts (they must not
    # count). minimum=0 here, so only the padding is left (0 + 2 = 2). A fit that counted an
    # empty cell (None) as the text "None" would give 4 + 2 = 6; with the usual minimum of
    # 12 both would give 12, so the test could not tell them apart.
    sheet = openpyxl.Workbook().active
    texts = ["Event setup - Panel", empty, "Mock Mane"]
    for column, text in enumerate(texts, start=1):    # column 1 (A) gets texts[0], ...
        sheet.cell(row=1, column=column, value=text)

    # Act
    fit_column_width(sheet, column=2, minimum=0, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    width = sheet.column_dimensions["B"].width
    assert width == 2


def test_fitted_column_counts_rich_text_as_its_plain_text():
    """A rich text with a bold part counts as its plain text, e.g. a one-row box."""
    # Arrange
    # "Infobooth 14:00-14:30" (21 characters) in two pieces, the end time bold, like a one-row
    # box: 21 + 2 = 23. A CellRichText is a list of its pieces, so a fit that used len() on
    # the cell value itself would count 2 pieces (2 + 2 = 4, so the minimum of 12).
    sheet = openpyxl.Workbook().active
    rich_text = CellRichText("Infobooth 14:00-", TextBlock(InlineFont(b=True), "14:30"))
    sheet.cell(row=1, column=1, value=rich_text)

    # Act
    fit_column_width(sheet, column=1, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    width = sheet.column_dimensions["A"].width
    assert width == 23


def test_fitting_one_column_leaves_the_next_column_alone():
    """Only the given column gets a width; the column next to it keeps the default."""
    # Arrange
    # Long texts in both A and B; only A is fitted. B's width is read before the fit (openpyxl
    # gives a default for a column that was never set), so the test doesn't depend on what
    # that default is. A fit of every column would make B 22 + 2 = 24.
    sheet = openpyxl.Workbook().active
    sheet.cell(row=1, column=1, value="Event setup - Panel")
    sheet.cell(row=1, column=2, value="Event setup - Workshop")
    width_before = sheet.column_dimensions["B"].width

    # Act
    fit_column_width(sheet, column=1, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    width_after = sheet.column_dimensions["B"].width
    assert width_after == width_before


# add_day_lines: a medium line above the first row of each new day. Each test builds a small
# sheet in memory: row 1 a header, from row 2 on the day in column A and a time in column B
# (Friday in rows 2-3, Saturday in rows 4-5, unless the test says otherwise), and calls
# add_day_lines(sheet, first_row=2). Read with cell.border.top.style ("medium", "thin", or
# None for no line) via _top_style.

def _top_style(cell: Cell) -> str | None:
    """The style of the cell's top line ("medium", "thin", ...), or None when it has none.

    openpyxl gives a cell without a top line either None or a Side with style None.
    """
    if cell.border.top is None:
        return None
    return cell.border.top.style


def _days_sheet(days: list[str]) -> Worksheet:
    """A sheet with a header in row 1 and, from row 2 on, one row per day in this list.

    Column A holds the day, column B a time (the times don't matter, they only fill the
    width), column C is left empty so the line must also reach a column without text.
    """
    sheet = openpyxl.Workbook().active
    sheet.append(["Day", "Time", "Tickets"])
    for day in days:
        sheet.append([day, "14:00"])
    sheet.cell(row=1, column=3, value="Tickets")
    return sheet


def test_first_row_of_a_new_day_gets_a_medium_line_in_every_column():
    """The first Saturday row gets a medium line on top, in columns A, B and C."""
    # Arrange
    sheet = _days_sheet(["Friday", "Friday", "Saturday", "Saturday"])

    expected = []
    for _ in range(1, 4):         # columns A-C
        expected.append("medium")

    # Act
    add_day_lines(sheet, first_row=2)

    # Assert
    # Row 4 is the first Saturday row.
    result = []
    for column in range(1, 4):
        result.append(_top_style(sheet.cell(row=4, column=column)))
    assert result == expected


def test_other_rows_of_a_day_get_no_line():
    """The second row of a day (Friday row 3, Saturday row 5) gets no line on top."""
    # Arrange
    sheet = _days_sheet(["Friday", "Friday", "Saturday", "Saturday"])

    expected = [None, None]       # row 3, row 5

    # Act
    add_day_lines(sheet, first_row=2)

    # Assert
    result = []
    for row in [3, 5]:
        result.append(_top_style(sheet.cell(row=row, column=1)))
    assert result == expected


def test_first_day_gets_no_line():
    """The first row below the header (the first day) gets no line: the header separates it."""
    # Arrange
    # The header in row 1 says "Day", which differs from "Friday": a function that also
    # compared first_row with the header row would draw a line here.
    sheet = _days_sheet(["Friday", "Friday", "Saturday", "Saturday"])

    # Act
    add_day_lines(sheet, first_row=2)

    # Assert
    top_style = _top_style(sheet.cell(row=2, column=1))
    assert top_style is None


def test_day_line_keeps_the_other_borders_of_a_cell():
    """A cell with thin left, right and bottom lines keeps them under the day line."""
    # Arrange
    # Like the bottom cell of a box on the Individual schedules tab, in the first Saturday row.
    sheet = _days_sheet(["Friday", "Friday", "Saturday", "Saturday"])
    thin = Side(style="thin")
    sheet["C4"].border = Border(left=thin, right=thin, bottom=thin)

    expected = {"top": "medium", "left": "thin", "right": "thin", "bottom": "thin"}

    # Act
    add_day_lines(sheet, first_row=2)

    # Assert
    border = sheet["C4"].border
    result = {"top": border.top.style, "left": border.left.style,
              "right": border.right.style, "bottom": border.bottom.style}
    assert result == expected


def test_day_line_replaces_a_thin_top_line():
    """A cell that already had a thin line on top gets the medium day line instead."""
    # Arrange
    # Like the top cell of a box that starts in the first row of a day.
    sheet = _days_sheet(["Friday", "Friday", "Saturday", "Saturday"])
    sheet["C4"].border = Border(top=Side(style="thin"))

    # Act
    add_day_lines(sheet, first_row=2)

    # Assert
    top_style = _top_style(sheet["C4"])
    assert top_style == "medium"
