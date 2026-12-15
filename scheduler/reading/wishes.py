"""Reads the Wishes tab: read_wishes."""
from openpyxl.worksheet.worksheet import Worksheet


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
    raise NotImplementedError("read_wishes is not written yet")
