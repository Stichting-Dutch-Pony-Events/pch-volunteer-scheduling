"""Reads the Fixed tab: read_fixed."""
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.model import FixedShift, Settings


def read_fixed(sheet: Worksheet, settings: Settings) -> list[FixedShift]:
    """The Fixed tab as a list of FixedShifts, in the order of the sheet.

    Reads the columns Nickname, Post, Day, Start and End (a missing column is an error);
    other columns such as Notes are ignored. Start and End are two cells; they are joined
    and parsed with parse_time_range, so a shift may pass midnight (it stays under its Day)
    and an End of 06:00 means the end of the convention day. A completely empty row is
    skipped; a tab with only a header gives []. Raises WorkbookError (naming the row, and
    the nickname where possible) for a missing column, a row with values but no nickname, a
    row without a post, an invalid Day, Start or End, or an End that is not after the Start.

    Whether the nickname and post exist is checked by read_problem (other tabs); whether the
    shift can be worked (qualified, available, post open) by the pre-checks.
    """
    raise NotImplementedError("read_fixed is not written yet")
