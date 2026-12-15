"""Reads the Wishes tab: read_wishes."""
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.errors import WorkbookError
from scheduler.model import LIKE_TO_ATTEND, REALLY_WANT
from scheduler.reading.cells import cell_text, find_columns


def read_wishes(sheet: Worksheet) -> dict[str, dict[str, int]]:
    """The Wishes tab as {nickname: {event code: level}}, in the order of the sheet.

    Reads the columns Nickname, Event code and Level (a missing column is an error); other
    columns such as Event (lookup) and Notes are ignored. The level is "Really" or "Like"
    (case and spaces ignored) and is stored as REALLY_WANT or LIKE_TO_ATTEND. A volunteer's
    wishes are grouped under their nickname, also when their rows are not next to each
    other. A completely empty row is skipped (so is a row with only a formula in an ignored
    column); a tab with only a header gives {}. This reader only sees its own tab: whether
    the nickname is on Volunteers and the code on Events is checked in read_problem.
    Raises WorkbookError (naming the row, and the nickname where possible) for a missing
    column, a row without a nickname, a row without an event code, a level that is not
    Really or Like (also an empty one), or the same nickname and code twice (also with a
    different level).
    """
    debug_print(f"read_wishes: reading tab {sheet.title}")
    columns = find_columns(sheet, ["Nickname", "Event code", "Level"])

    wishes = {}
    for row in range(2, sheet.max_row + 1):
        # Read the values
        name = cell_text(sheet.cell(row=row, column=columns["Nickname"]).value)
        code = cell_text(sheet.cell(row=row, column=columns["Event code"]).value)
        level = cell_text(sheet.cell(row=row, column=columns["Level"]).value)

        # A row without a nickname is only fine when it is completely empty.
        if name == "":
            if code != "":
                raise WorkbookError(f"Wishes, row {row}: Event code but no Nickname.")

            if level != "":
                raise WorkbookError(f"Wishes, row {row}: Level but no Nickname.")

            continue

        # A row with a nickname needs an event code.
        if code == "":
            raise WorkbookError(f"Wishes, row {row} ({name}): no Event code.")

        # ... and a level that is Really or Like (an empty level is an error too).
        try:
            level_int = _parse_level(level)
        except ValueError as error:
            raise WorkbookError(f"Wishes, row {row} ({name}): {error}") from None

        # The first wish of this volunteer starts their dictionary.
        if name not in wishes:
            wishes[name] = {}

        # The same volunteer may not wish for the same event twice, whatever the level.
        if code in wishes[name]:
            raise WorkbookError(f"Wishes, row {row} ({name}): the Event code {code} "
                                f"appears more than once for {name}.")

        # Record the wish: this volunteer's event code and its level (1 or 2).
        wishes[name][code] = level_int

    return wishes


def _parse_level(text: str) -> int:
    """The text of a Level cell as a wish level: REALLY_WANT or LIKE_TO_ATTEND.

    "Really" gives REALLY_WANT (2) and "Like" gives LIKE_TO_ATTEND (1); case and spaces
    around the word are ignored. Anything else, also an empty text, raises ValueError
    starting with "Level", naming the text; the reader puts the tab, row and nickname
    in front.
    """
    parsed = text.strip().lower()

    if parsed == "really":
        return REALLY_WANT
    elif parsed == "like":
        return LIKE_TO_ATTEND
    else:
        raise ValueError(f"Level {text!r} is not Really or Like.")
