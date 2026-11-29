"""The tab "Full overview" of the output workbook: one row per volunteer, one column per 15 min.

Inspired by the "Full Overview" sheet of UK PonyCon 2026: every volunteer's whole weekend
on one row, the days side by side, each shift a coloured run of cells with the post and
its times. create_full_overview_sheet first, then the plain helpers it uses (tested
without writing a file), then the private helpers that write cells.
"""
from openpyxl import Workbook

from scheduler.model import Problem, Schedule, Settings, Volunteer

# The layout of the tab: row 1 = the day above every whole hour, row 2 = "Name" and the
# times, one row per volunteer from row 3; column A = the names, the first day's quarter
# hours from column B, one separator column between two days.
TAB_NAME = "Full overview"
FIRST_ROW = 3
NAME_COLUMN = 1
FIRST_BLOCK_COLUMN = 2

# A free cell when the volunteer can't work then (the same grey as Individual schedules).
GREY = "D9D9D9"
# Borrowed from UKPC: the black day separator and header band, the dark red hour lines.
BLACK = "000000"
HOUR_LINE = "660000"


def create_full_overview_sheet(workbook: Workbook, problem: Problem,
                               schedule: Schedule) -> None:
    """Add the tab "Full overview" to the workbook: one row per volunteer, a column per block.

    Row 1 has the day name above every whole hour (white on black), row 2 "Name" in A2 and
    the time of every column. Column A has one volunteer per row from row 3, A-Z: the
    nickname in bold and the team on a second line, in the team's colour. Then per day
    (overview_days) one column per block, with a thick line before every whole hour and
    a black separator column between two days. Each shift (split at the day boundary,
    split_at_day_boundaries) is a run of cells in its post's colour with an outside border
    and shift_text centred across it (no merged cells). A free cell is white when
    block_is_white, grey otherwise. Panes frozen at B3. A workbook that already has the
    tab is a ValueError.
    """
    raise NotImplementedError("create_full_overview_sheet is not written yet")


def overview_days(problem: Problem) -> list[tuple[str, list[int]]]:
    """Per day with demand, in day order: its name and the blocks that get a column.

    The blocks run from the whole hour at or before the day's first demand up to the end of
    the hour of its last demand (gaps in the demand included), so every day starts on a
    whole hour. A day without demand is left out.
    """
    raise NotImplementedError("overview_days is not written yet")


def shift_text(post: str, first_block: int, block_after_last: int, settings: Settings) -> str:
    """The text of a shift: the post, then the times on a second line ("Tickets\\n14:00-16:00").

    A shift that runs to the very end of the convention ends at "06:00" (end_time_of).
    """
    raise NotImplementedError("shift_text is not written yet")


def block_is_white(volunteer: Volunteer, block: int, problem: Problem) -> bool:
    """Whether a free cell of this volunteer at this block is white (else grey).

    White when the volunteer is available at the block and some post (any post) has demand
    then; grey otherwise.
    """
    raise NotImplementedError("block_is_white is not written yet")


def split_at_day_boundaries(first_block: int, block_after_last: int) -> list[tuple[int, int]]:
    """A shift as (first_block, block_after_last) pieces, one per convention day, in order.

    A shift within one day stays one piece; a shift across 06:00 becomes two pieces.
    """
    raise NotImplementedError("split_at_day_boundaries is not written yet")
