"""Layout helpers shared by the output tabs (column widths, later maybe more).

column_width is a plain function without openpyxl; fit_column_width uses it on a sheet.
Neither needs a file: the tests build a sheet in memory.
"""
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet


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
