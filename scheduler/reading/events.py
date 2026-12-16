"""Reads the Events tab: read_events."""
import string

from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.errors import WorkbookError
from scheduler.model import Event, Settings
from scheduler.reading.cells import cell_text, find_columns, parse_time_range

MINIMUM_CODE_LENGTH = 3


def read_events(sheet: Worksheet, settings: Settings) -> list[Event]:
    """The Events tab as a list of Events, in the order of the sheet.

    Reads the columns Code, Name in form, Room, Day, Start and End (a missing column is an
    error); other columns such as Name in 2026 sheet and Notes are ignored. Start and End
    are two cells; they are joined and parsed with parse_time_range, so an event may pass
    midnight (it stays under its Day) and an End of 06:00 means the end of the convention
    day. The code is at least three characters: capital letters A-Z and digits, the first a
    letter (OPN, DR1, OPEN), and unique. Room may be empty (""); the name must be filled in
    but need not be unique. A completely empty row is skipped; a tab with only a header
    gives []. Raises WorkbookError (naming the row, and the code where possible) for a
    missing column, a row without a code, a code that is shorter than three characters, has
    anything but capital letters and digits or does not start with a letter, a row without
    a name, a code that appears twice, an invalid Day, Start or End, or an End that is not
    after the Start.
    """
    debug_print(f"read_events: reading tab {sheet.title}")
    columns = find_columns(sheet, ["Code", "Name in form", "Room", "Day", "Start", "End"])

    events = []
    codes = []
    for row in range(2, sheet.max_row + 1):
        # read the values
        code = cell_text(sheet.cell(row=row, column=columns["Code"]).value)
        name = cell_text(sheet.cell(row=row, column=columns["Name in form"]).value)
        room = cell_text(sheet.cell(row=row, column=columns["Room"]).value)
        day = cell_text(sheet.cell(row=row, column=columns["Day"]).value)
        start = cell_text(sheet.cell(row=row, column=columns["Start"]).value)
        end = cell_text(sheet.cell(row=row, column=columns["End"]).value)

        # A row without a code is only fine when it is completely empty.
        if code == "":
            other_cells = {"Name in form": name,
                           "Room": room,
                           "Day": day,
                           "Start": start,
                           "End": end}

            for column, value in other_cells.items():
                if value != "":
                    raise WorkbookError(f"Events, row {row}: {column} but no code.")

            continue

        # Check code is rule compliant
        try:
            _check_code(code)
        except ValueError as error:
            raise WorkbookError(f"Events, row {row}: {error}") from None

        # Check code is unique
        if code in codes:
            raise WorkbookError(f"Events, row {row}: the code {code!r} appears more than once.")

        # The name in the form must be filled in (it need not be unique)
        if name == "":
            raise WorkbookError(f"Events, row {row} ({code}): no name in form.")

        # Parse timespan
        timespan_str = start + "-" + end
        try:
            first_block, block_after_last = parse_time_range(name="Start/End",
                                                             text=timespan_str,
                                                             day=day,
                                                             settings=settings)
        except ValueError as error:
            raise WorkbookError(f"Events, row {row} ({code}): {error}") from None

        # Record event
        codes.append(code)
        events.append(Event(code=code, name=name, room=room,
                            first_block=first_block, block_after_last=block_after_last))

    return events


def _check_code(code: str) -> None:
    """Checks the code against the rules; a code that breaks one raises ValueError.

    It must be at least MINIMUM_CODE_LENGTH characters long, only capital letters A-Z and
    digits, and it can not start with a digit. The message names the code.
    """
    for character in code:
        if character not in string.ascii_uppercase + string.digits:
            raise ValueError(f"code {code!r} may only contain capital letters and digits.")

    if code[0] in string.digits:
        raise ValueError(f"code {code!r} can not start with a digit.")

    if len(code) < MINIMUM_CODE_LENGTH:
        raise ValueError(f"code {code!r} must be at least {MINIMUM_CODE_LENGTH} "
                         f"characters long.")
