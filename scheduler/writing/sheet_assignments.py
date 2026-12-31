"""The hidden tab "Assignments" of the output workbook: schedule.assignments, one row each.

Not meant for people (the other tabs show the same schedule): a plain list the program can
read back in later, to start a new run from an earlier schedule. One row per (volunteer,
post, block): Nickname, Day, Time, Post, sorted by nickname, then time. Day and Time
instead of the block number, so a row keeps its meaning when the Days on Settings change.
The tab is hidden; in Excel it can be shown again with right-click on a tab, Unhide.
"""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.model import Problem, Schedule, day_and_time_of

# The header: row 1 bold, centred, with a thin line below it.
HEADER_FONT = Font(bold=True)
HEADER_ALIGNMENT = Alignment(horizontal="center")
HEADER_BORDER = Border(bottom=Side(style="thin"))


def create_assignments_sheet(workbook: Workbook, problem: Problem, schedule: Schedule) -> None:
    """Add the hidden tab "Assignments": a header, then one row per assignment, sorted by
    nickname, then time (day order, then the time of day)."""
    debug_print("create_assignments_sheet: creating tab Assignments")

    # 1. Guard against duplicate sheets
    if "Assignments" in workbook.sheetnames:
        raise ValueError("The workbook already has an 'Assignments' tab.")
    sheet: Worksheet = workbook.create_sheet("Assignments")

    # 2. Apply the headers
    headers = ["Nickname", "Day", "Time", "Post"]
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGNMENT
        cell.border = HEADER_BORDER

    # 3. Fill in assignments
    for volunteer_name, post, block in sorted(schedule.assignments, key=_sort_key):
        day, time = day_and_time_of(block, problem.settings)

        row = [volunteer_name, day, time, post]
        sheet.append(row)

    # 4. Freeze panes at "A2".
    sheet.freeze_panes = "A2"

    # 5. Hide the sheet
    sheet.sheet_state = "hidden"


def _sort_key(assignment: tuple[str, str, int]) -> tuple[str, int, str]:
    """Sort by nickname, then block (day order, then time), then post."""
    volunteer_name, post, block = assignment
    return (volunteer_name, block, post)
