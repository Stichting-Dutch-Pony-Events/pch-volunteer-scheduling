"""Layout helpers shared by the output tabs: column widths and the lines between days.

column_width is a plain function without openpyxl; fit_column_width uses it on a sheet, and
add_day_lines draws on a sheet. None of them needs a file: the tests build a sheet in memory.
"""
from openpyxl.styles import Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

# The line above the first row of each day (except the first day), across the whole width.
DAY_LINE = Side(style="medium")


def column_width(texts: list[str], minimum: int, maximum: int, padding: int) -> float:
    """The width of a column that holds these texts.

    The length of the longest text plus padding, but never less than minimum and never
    more than maximum. No texts at all gives the minimum. No defaults: each sheet passes
    its own widths (e.g. the Individual schedules tab: MIN_COLUMN_WIDTH,
    MAX_COLUMN_WIDTH, COLUMN_PADDING).
    """
    if minimum < 0:
        raise ValueError(f"minimum ({minimum}) may not be negative.")
    if maximum < 0:
        raise ValueError(f"maximum ({maximum}) may not be negative.")
    if padding < 0:
        raise ValueError(f"padding ({padding}) may not be negative.")

    if maximum < minimum:
        raise ValueError(f"maximum ({maximum}) is smaller than minimum ({minimum})")

    longest = max((len(text) for text in texts), default=0)

    return min(max(longest + padding, minimum), maximum)


def fit_column_width(sheet: Worksheet, column: int, minimum: int, maximum: int,
                     padding: int) -> None:
    """Set the width of this column (a number, A = 1) to fit the texts in it (column_width).

    Every row of the column counts, the header too; empty cells are skipped and a rich text
    (bold parts) counts as its plain text. No defaults: each sheet passes its own widths.
    """
    texts = []
    for row in range(1, sheet.max_row + 1):
        text = sheet.cell(row=row, column=column).value
        if text is not None:
            texts.append(str(text))

    width = column_width(texts, minimum, maximum, padding)

    letter = get_column_letter(column)
    sheet.column_dimensions[letter].width = width


def add_day_lines(sheet: Worksheet, first_row: int) -> None:
    """Draw a DAY_LINE above the first row of each new day, in every column of the sheet.

    The day is the text in column A, from first_row (the first row below the header) down:
    where it differs from the row above, a new day starts. The first day gets no line (the
    header already separates it). A cell keeps its other borders (left, right, bottom); a
    top border it already had is replaced by the day line. Call it after everything else
    that sets borders, or those would overwrite the day lines.
    """
    # The first day gets no line, so start comparing from the row after first_row.
    current_day = sheet.cell(row=first_row, column=1).value

    for row in range(first_row + 1, sheet.max_row + 1):
        day = sheet.cell(row=row, column=1).value
        if day != current_day:
            # A new day: a line on top of every cell of this row, keeping the cell's other
            # sides (e.g. the left and right lines of a box on the Individual schedules tab).
            for column in range(1, sheet.max_column + 1):
                cell = sheet.cell(row=row, column=column)
                old = cell.border
                cell.border = Border(top=DAY_LINE, left=old.left, right=old.right,
                                     bottom=old.bottom)

            current_day = day
