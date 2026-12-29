"""Reads the Fixed tab: read_fixed."""
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.errors import WorkbookError
from scheduler.model import FixedShift, Settings
from scheduler.reading.cells import cell_text, find_columns, parse_time_range


def read_fixed(sheet: Worksheet, settings: Settings) -> list[FixedShift]:
    """The Fixed tab as a list of FixedShifts, in the order of the sheet.

    Reads the columns Nickname, Post, Day, Start and End (a missing column is an error);
    other columns such as Notes are ignored. Start and End are two cells; they are joined
    and parsed with parse_time_range, so a shift may pass midnight (it stays under its Day)
    and an End of 06:00 means the end of the convention day. A completely empty row is
    skipped; a tab with only a header gives []. Raises WorkbookError (naming the row, and
    the nickname where possible) for a missing column, a row with values but no nickname, a
    row without a post, day, start or end, an invalid Day, Start or End, or an End that is
    not after the Start.

    Whether the nickname and post exist is checked by read_problem (other tabs); whether the
    shift can be worked (qualified, available, post open) by the pre-checks.
    """
    debug_print(f"read_fixed: reading tab {sheet.title}")
    columns = find_columns(sheet, ["Nickname", "Post", "Day", "Start", "End"])

    fixed_shifts = []
    for row in range(2, sheet.max_row + 1):
        # read values
        nickname = cell_text(sheet.cell(row=row, column=columns["Nickname"]).value)
        post = cell_text(sheet.cell(row=row, column=columns["Post"]).value)
        day = cell_text(sheet.cell(row=row, column=columns["Day"]).value)
        start = cell_text(sheet.cell(row=row, column=columns["Start"]).value)
        end = cell_text(sheet.cell(row=row, column=columns["End"]).value)

        # A row without a name is only fine when it is completely empty.
        other_cells = {"Post": post,
                       "Day": day,
                       "Start": start,
                       "End": end}

        if nickname == "":
            for column, value in other_cells.items():
                if value != "":
                    raise WorkbookError(f"Fixed, row {row}: {column} but no nickname.")

            continue

        # check all other cells contain values.
        for column, value in other_cells.items():
            if value == "":
                raise WorkbookError(f"Fixed, row {row} ({nickname}): no {column.lower()}.")

        # Parse timespan
        timespan_str = start + "-" + end
        try:
            first_block, block_after_last = parse_time_range(name="Start/End",
                                                             text=timespan_str,
                                                             day=day,
                                                             settings=settings)
        except ValueError as error:
            raise WorkbookError(f"Fixed, row {row} ({nickname}): {error}") from None

        # Record the fixed shift
        fixed_shifts.append(FixedShift(volunteer_name=nickname, post=post,
                                       first_block=first_block, block_after_last=block_after_last))

    return fixed_shifts
