"""Reads the Events tab: read_events."""
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.model import Event, Settings


def read_events(sheet: Worksheet, settings: Settings) -> list[Event]:
    """The Events tab as a list of Events, in the order of the sheet.

    Reads the columns Code, Name in form, Room, Day, Start and End (a missing column is an
    error); other columns such as Name in 2026 sheet and Notes are ignored. Start and End
    are two cells; they are joined and parsed with parse_time_range, so an event may pass
    midnight (it stays under its Day) and an End of 06:00 means the end of the convention
    day. Room may be empty (""); the name must be filled in but need not be unique (the
    code is). A completely empty row is skipped; a tab with only a header gives [].
    Raises WorkbookError (naming the row, and the code where possible) for a missing
    column, a row without a code, a row without a name, a code that appears twice, an
    invalid Day, Start or End, or an End that is not after the Start.
    """
    raise NotImplementedError("read_events is not written yet")
